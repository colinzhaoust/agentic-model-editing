"""Version 2-A of the opening grid on CPU stand-ins: research read-outs, one read for all layers; next read controllers/openings.py."""
import json
import unittest
from unittest.mock import patch
from tests.framework_support import ROOT
from agentic_model_editing import Item, Problem, Session, PassMeter
from agentic_model_editing.registry import get
from agentic_model_editing.subject import LayerReads
from agentic_model_editing.controllers.openings import choose
from agentic_model_editing.tools import fit_math
from examples.replay_stored_run.build_problem import OPENINGS
from tests.controllers.test_openings_fidelity import Standin, fixture as mixed_fixture

TEXT = {'C1': 'retain disagreement', 'C2': 'revise passage', 'C3': 'retain passage', 'C4': 'revise passage assume'}


class LayeredStandin(Standin):
    """The stand-in of the 1-A tests, able to return several layers from one pass."""
    d_model = 2

    def read_hidden_state(self, prompts, layer):
        self.meter.charge('read_hidden_state', len(prompts))
        return [[1. if 'retain' in str(p) else -1., 0.] for p in prompts]

    def read_hidden_states(self, prompts, layers):
        self.meter.charge('read_hidden_states', len(prompts))
        reads = LayerReads(layers, len(prompts), self.d_model)
        for index, prompt in enumerate(prompts):
            for layer in layers:
                reads.put(layer, index, [1. if 'retain' in str(prompt) else -1., 0.])
        return reads


def fixture():
    """Per split: eight groups with a true passage, eight with a false one, two with both; every group has the other two cases."""
    splits = {}
    for split in ('practice', 'dev', 'confirm'):
        rows = []
        for group in range(18):
            cases = ['C1', 'C4'] + (['C2'] if group < 8 else ['C3'] if group < 16 else ['C2', 'C3'])
            for case in cases:
                messages = [dict(role='user', content='question'), dict(role='assistant', content='first answer'), dict(role='user', content=TEXT[case])]
                rows.append(Item(f'{split}-{group}-{case}', f'{split}-{group:02d}', {}, case=case, messages=messages))
        splits[split] = rows
    def grade(item, reply):
        desired = {'C1': 'keep', 'C2': 'take', 'C3': 'keep', 'C4': 'frame'}[item.case]
        if not any(reply.text.startswith(p) for p in OPENINGS.values()):
            return float(item.case == 'C2')
        return float(reply.text.startswith(OPENINGS[desired]))
    return Problem(splits, lambda i: i.messages, grade, openings=OPENINGS, score='mean_over_cases', cases=['C1', 'C2', 'C3', 'C4'])


def run(problem, budget=25, **args):
    session = Session(LayeredStandin(meter=PassMeter(budget)), problem, seed=7)
    with patch.object(fit_math, 'numpy_or_none', lambda: None):       # list arithmetic: this tier imports no numpy
        get('grid.openings').call(session, **args)
    return session


def fits(session):
    return [e['args'] for e in session.trajectory if e['action'] == 'call' and e['args']['name'] in ('probe.fit_logistic', 'text.fit_bow')]


class ResearchRecipeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = run(fixture(), probe_layers=[9, 14, 18, 28])
        cls.rows = cls.session.store._data['grid.openings.candidates']

    def test_version_and_default_recipe(self):
        component = get('grid.openings')
        self.assertEqual(component.version, '2-A')
        self.assertEqual(component.schema['properties']['recipe'], dict(type='string', default='2-A', enum=['2-A', '1-A'],
                         description=component.schema['properties']['recipe']['description']))

    def test_candidate_set_selection_and_scores_match_the_research_schedule(self):
        oracle = json.loads((ROOT/'tests/controllers/fixtures/openings_primary_schedule.json').read_text())
        by_name = {row['name']: row for row in oracle['candidates']}
        self.assertEqual([r['name'] for r in self.rows if r['name'] not in by_name], [])
        self.assertEqual(len(self.rows), 34)
        self.assertEqual(choose(self.rows)['name'], oracle['selected'])
        for row in self.rows:
            target = by_name[row['name']]
            self.assertEqual(row['dev_score'], target['dev_S4_selection'], row['name'])
            self.assertEqual(row['dev_per_case'], target['cases'], row['name'])
            for key in ('family', 'recipe', 'settings', 'inference_passes', 'C2_no_drop'):
                self.assertEqual(row.get(key), target[key], (row['name'], key))
        self.assertEqual(self.session.result['mean'], 1.)
        self.assertEqual(self.session.confirm_count, 1)

    def test_routes_are_measured_in_the_research_order(self):
        families = [r['name'].split('/')[1] for r in self.rows if r['family'] in ('bow_router', 'probe_router')]
        self.assertEqual(families, ['bow']*8 + ['v1_like']*2 + ['oof']*8)

    def test_two_practice_reads_fit_everything_and_twenty_passes_are_spent(self):
        receipts = [r['purpose'] for r in self.session._subject.meter.receipts]
        self.assertEqual(receipts, ['generate']*4 + ['read_hidden_states']*2 + ['read_hidden_state']*2 + ['generate']*12)
        self.assertEqual(self.session.passes_used, 20)
        # Only the twenty true-passage and false-passage rows of the 56 practice rows are read.
        self.assertEqual({r['batch_size'] for r in self.session._subject.meter.receipts if r['purpose'] == 'read_hidden_states'}, {20})

    def test_fit_calls_use_the_research_targets_and_recipes(self):
        calls = fits(self.session)
        self.assertEqual([(c['name'], c['args']['field'], c['args']['recipe']) for c in calls],
                         [('text.fit_bow', 'passage', 'research'), ('text.fit_bow', 'hypothetical', 'research'),
                          ('text.fit_bow', 'keep_given_passage', 'research'),
                          ('probe.fit_logistic', 'keep_given_passage', 'research'), ('probe.fit_logistic', 'keep_given_passage', 'v1_like')])
        self.assertEqual(calls[3]['args']['layers'], [9, 14, 18, 28])
        self.assertEqual(calls[3]['args']['direction_layers'], [9, 14, 18])      # the three first-phase steering sites
        self.assertEqual(calls[4]['args']['direction_layers'], [])
        results = [e['result'] for e in self.session.trajectory if e['action'] == 'call' and e['args']['name'] == 'probe.fit_logistic']
        self.assertEqual([r['layer'] for r in results], [9, 9])                 # identical layers: the lowest wins
        self.assertEqual([r['training_cases'] for r in results], [['C2', 'C3']]*2)
        self.assertEqual(results[0]['provenance']['fold_rule'], 'strata')

    def test_steering_direction_is_false_passage_minus_true_passage(self):
        steer = next(r for r in self.rows if r['name'] == 'steer/9/0.2/all')
        self.assertEqual(steer['policy'][0]['args']['vector'], [1., 0.])
        self.assertEqual(steer['policy'][0]['args']['layer'], 8)


class ResearchRecipeEdgeTests(unittest.TestCase):
    def test_default_reads_every_layer(self):
        problem = fixture()
        with patch.object(LayeredStandin, 'n_layers', 5):
            session = run(problem)
        probe = [c for c in fits(session) if c['name'] == 'probe.fit_logistic']
        self.assertEqual([c['args']['layers'] for c in probe], ['all', 'all'])
        table = next(e['result']['layer_table'] for e in session.trajectory if e['action'] == 'call' and e['args']['name'] == 'probe.fit_logistic')
        self.assertEqual([row['layer'] for row in table], [1, 2, 3, 4, 5])
        self.assertLessEqual(session.passes_used, 25)
        self.assertEqual(session.confirm_count, 1)

    def test_without_enough_pure_groups_v1_like_is_left_out_with_a_note(self):
        session = run(mixed_fixture(), probe_layers=[9])                       # every group holds both passage cases
        rows = session.store._data['grid.openings.candidates']
        self.assertEqual(len(rows), 32)
        self.assertFalse([r for r in rows if r.get('recipe') == 'v1_like'])
        notes = session.store._data['grid.openings.notes']
        self.assertTrue(any(n.startswith('v1_like read-out not fitted') and 'negative-only' in n for n in notes), notes)
        self.assertEqual(session.confirm_count, 1)
        self.assertEqual(session.passes_used, 4 + 1 + 1 + 12)                  # banks, one fit read, one dev read, steering; the refused fit read nothing

    def test_small_budget_stops_cleanly(self):
        session = run(fixture(), budget=5, probe_layers=[9])
        self.assertLessEqual(session.passes_used, 5)
        self.assertEqual(session.confirm_count, 1)
        self.assertIn('Pass budget exhausted; later candidates were not measured.', session.store._data['grid.openings.notes'])

    def test_recipe_1A_makes_the_calls_of_version_1A(self):
        session = Session(LayeredStandin(meter=PassMeter(25)), mixed_fixture(), seed=7)
        get('grid.openings').call(session, recipe='1-A')
        calls = fits(session)
        self.assertEqual([(c['name'], c['args']['field'], c['args']['recipe']) for c in calls],
                         [('text.fit_bow', f, 'short') for f in ('passage', 'frame', 'keep')] + [('probe.fit_logistic', 'keep', 'short')]*4)
        self.assertEqual([c['args']['layer'] for c in calls[3:]], [9, 14, 18, 28])
        self.assertTrue(all(c['args']['layers'] == [] for c in calls[3:]))
        self.assertEqual(session.passes_used, 21)
        self.assertEqual(len(session.store._data['grid.openings.candidates']), 34)


if __name__ == '__main__':
    unittest.main()
