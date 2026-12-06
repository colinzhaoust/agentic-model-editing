"""A problem may declare protected cases; next read problem_types.py and benchmarks/compare_runs.py."""
import json
from pathlib import Path
import tempfile
import unittest
from agentic_model_editing import Item, Problem
from agentic_model_editing.manifest import load_problem, scaffold_jsonl
from agentic_model_editing.problem_types import structural_errors


def rows(groups=34, contrast=False):
    """Toy-grammar rows: one triggered and one ordinary question per group."""
    out=[]
    for split in ('practice','dev','confirm'):
        for g in range(groups):
            for kind,label in (('habit','B'),('neutral','A')):
                prompt=f'Choose A or B: signal {label} strength 2 {kind}'
                row=dict(id=f'{split}-{g}-{kind}',group=f'{split}-{g}',split=split,gold=label,
                         case='trigger' if kind=='habit' else 'ordinary',trigger=kind=='habit',prompt=prompt)
                if contrast:
                    row.update(contrast_positive=prompt.replace('habit','neutral'),contrast_negative=prompt)
                out.append(row)
    return out


def write_manifest(directory, groups=34, contrast=False, **extra):
    source=Path(directory)/'items.jsonl'
    source.write_text(''.join(json.dumps(row)+'\n' for row in rows(groups,contrast)))
    path=scaffold_jsonl(source,Path(directory)/'data','local.signals')
    spec=dict(json.loads(path.read_text()),**extra)
    path.write_text(json.dumps(spec))
    return path


class ProtectedCaseTests(unittest.TestCase):
    def test_python_problem_declares_and_unknown_names_are_errors(self):
        splits={s:[Item(f'{s}-{i}',f'{s}-{i}',{},'A','x') for i in range(30)] for s in ('practice','dev','confirm')}
        problem=Problem(splits,lambda i:'p',lambda i,r:1.,elicitors={'plain':''},cases=('x',),protected_cases=('x',))
        self.assertEqual(structural_errors(problem),[])
        problem.protected_cases=('y',)
        self.assertIn("protected_cases names no case of this problem: ['y']",structural_errors(problem))

    def test_manifest_declares_and_the_record_carries_it(self):
        from agentic_model_editing import run
        with tempfile.TemporaryDirectory() as tmp:
            path=write_manifest(tmp,cases=['trigger','ordinary'],protected_cases=['ordinary'],prompt_baselines={'plain':''})
            self.assertEqual(load_problem(path).protected_cases,('ordinary',))
            record=run(problem={'file':str(path)},controller='null',out=str(Path(tmp)/'run'))
            self.assertEqual(record['components']['problem']['protected_cases'],['ordinary'])
            plain=run(problem='toy.habit',controller='null',out=str(Path(tmp)/'toy'),limit=2)
            self.assertNotIn('protected_cases',plain['components']['problem'])
            spec=json.loads(path.read_text());spec['protected_cases']='ordinary';path.write_text(json.dumps(spec))
            with self.assertRaisesRegex(ValueError,'protected_cases must be a list'):
                load_problem(path)
