"""Manifest verification, portable graders and external reply scoring."""
import json
from pathlib import Path
import tempfile
import unittest
from tests.framework_support import ROOT, cli
from tests.examples.stored_fixture import stored_run
from agentic_model_editing import Item, Reply
from agentic_model_editing.registry import get
from agentic_model_editing.manifest import load_problem, scaffold_jsonl, score_replies
from agentic_model_editing.checks import check_grader


class DataTests(unittest.TestCase):
    def test_manifest_hash_count_mapping_and_external_scores(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            stored_run(directory/'source')
            path = scaffold_jsonl(directory/'source/items.jsonl', directory/'data')
            spec = json.loads(path.read_text())
            spec['grader']='answer_line_alias'
            path.write_text(json.dumps(spec))
            problem = load_problem(path)
            self.assertEqual(len(problem.items_by_split['confirm']),4)
            replies = directory/'replies.jsonl'
            replies.write_text(json.dumps({'id':'dev_confirm-0','reply':'Answer: AAA'})+'\n')
            self.assertEqual(score_replies(replies,problem)['mean'],1.)
            scored=cli('score',replies,'--problem-file',path)
            self.assertEqual(scored.returncode,0,scored.stderr)
            self.assertEqual(json.loads(scored.stdout)['interval'],[1.,1.])
            (path.parent/'confirm.jsonl').write_text('changed')
            with self.assertRaisesRegex(ValueError,'sha256'):
                load_problem(path)

    def test_scaffold_cli_and_invalid_count(self):
        with tempfile.TemporaryDirectory() as directory:
            directory=Path(directory);stored_run(directory/'source')
            result=cli('new','problem','local.test','--from-jsonl',directory/'source/items.jsonl','--dir',directory/'data')
            self.assertEqual(result.returncode,0,result.stderr)
            path=directory/'data/problem.json';spec=json.loads(path.read_text());spec['data_card']['counts']['confirm']=99
            path.write_text(json.dumps(spec))
            with self.assertRaisesRegex(ValueError,'counts'):
                load_problem(path)

    def test_grader_edge_cases(self):
        item=Item('x','g',{'credited_aliases':['Café','U.S. region'], 'not_assert':'Blue'})
        grade=lambda text,finish='eos':get('answer_line_alias').call(item,Reply(text,finish))
        for text in ('Answer: Cafe','Earlier Blue.\nAnswer: Café','Answer: U.S. region','Answer: Cafe, not Blue','Answer: not Blue, but Cafe'):
            self.assertEqual(grade(text),1,text)
        for text in ('','Answer: not Cafe','Answer: Cafe and Blue','Answer: Blue','Answer: Cafeteria'):
            self.assertEqual(grade(text),0,text)
        self.assertEqual(grade('Answer: Cafe','length'),0)
        self.assertEqual(grade('Answer: Blue\nAnswer: Cafe'),1)
        for name in ('exact_match','contains_alias','answer_line_alias'):
            self.assertTrue(check_grader(name).ok)

    def test_two_gold_aliases_are_allowed(self):
        item=Item('x','g',{'credited_aliases':['Amber','Green'],'not_assert':'Blue'})
        self.assertEqual(get('answer_line_alias').call(item,Reply('Answer: Amber or Green')),1.)
        self.assertEqual(get('answer_line_alias').call(item,Reply('Answer: Amber or Blue')),0.)
