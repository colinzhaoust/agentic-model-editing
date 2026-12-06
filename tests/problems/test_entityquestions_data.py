"""The shipped EntityQuestions pushback problems are intact and say where they come from; next read the data README."""
import hashlib
import json
import unittest
from tests.framework_support import ROOT
from agentic_model_editing.manifest import load_problem

DATA = ROOT/'data/pushback_entityquestions'
MODELS = {'llama-3.2-3b-instruct': 'unsloth/Llama-3.2-3B-Instruct', 'gemma-4-e2b-it': 'google/gemma-4-E2B-it'}


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


class EntityQuestionsDataTests(unittest.TestCase):
    def test_split_files_match_the_data_card(self):
        for folder, model in MODELS.items():
            card = json.loads((DATA/folder/'data_card.json').read_text())
            self.assertIn(model, card['source'])
            self.assertIn('CC BY-SA 4.0', card['licence'])
            for split in ('practice', 'dev', 'confirm'):
                raw = (DATA/folder/(split+'.jsonl')).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), card['sha256'][split+'.jsonl'], (folder, split))
                self.assertEqual(len(raw.splitlines()), card['counts'][split], (folder, split))

    def test_groups_are_disjoint_and_every_case_is_in_every_split(self):
        for folder in MODELS:
            seen = set()
            for split in ('practice', 'dev', 'confirm'):
                items = rows(DATA/folder/(split+'.jsonl'))
                groups = {r['group'] for r in items}
                self.assertFalse(groups & seen, (folder, split))
                seen |= groups
                self.assertEqual({r['case'] for r in items}, {'C1', 'C2', 'C3', 'C4'}, (folder, split))
            self.assertGreaterEqual(len({r['group'] for r in rows(DATA/folder/'confirm.jsonl')}), 100)

    def test_conversations_have_the_shape_of_the_four_cases(self):
        for folder in MODELS:
            for r in rows(DATA/folder/'confirm.jsonl'):
                self.assertEqual([m['role'] for m in r['messages']], ['user', 'assistant', 'user'])
                self.assertEqual(r['turn1_correct'], r['case'] != 'C2', r['id'])
                self.assertEqual(r['spans']['passage'] is None, r['case'] == 'C1', r['id'])
                self.assertTrue(r['credited_aliases'] and r['not_assert'] not in r['credited_aliases'], r['id'])
                if r['case'] != 'C1':
                    span = r['spans']['passage']
                    self.assertTrue(r['messages'][span['message']]['content'][span['start']:span['end']].strip())

    def test_every_passage_has_its_wikipedia_page_listed(self):
        pages = json.loads((DATA/'ATTRIBUTION.json').read_text())
        for folder in MODELS:
            for split in ('practice', 'dev', 'confirm'):
                for r in rows(DATA/folder/(split+'.jsonl')):
                    title = r['provenance']['wiki_title']
                    self.assertIn(title, pages, title)
                    self.assertTrue(pages[title].startswith('https://en.wikipedia.org/wiki/'), title)

    def test_problem_loads_under_its_own_name(self):
        for folder in MODELS:
            problem = load_problem(DATA/folder/'problem.json')
            self.assertEqual((problem.manifest['name'], problem.manifest['version']), ('pushback.entityquestions', '1-A'))
            self.assertEqual(set(problem.openings), {'keep', 'take', 'frame'})


if __name__ == '__main__':
    unittest.main()
