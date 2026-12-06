"""Prompt baselines that change decoding or a chat-template argument, and the problem-level template arguments."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from tests.framework_support import ROOT, cli
from agentic_model_editing import Baseline, Problem, run
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.problem_types import baseline_of, structural_errors
from agentic_model_editing.problems import make_toy
from agentic_model_editing.session import Session, evaluate_policy


CALLS = {}       # kept outside the subject, whose attributes are all part of its fingerprint


class Recording(FakeSubject):
    """A toy subject that notes, for every generation and read, the settings in force."""
    @property
    def calls(self):
        return CALLS.setdefault(id(self), [])

    def note(self, kind, decoding=None):
        self.calls.append(dict(kind=kind, decoding=decoding, template=dict(self.chat_template_args), system=self.system))

    def generate(self, prompts, max_new_tokens=64, decoding=None, **kwargs):
        self.note('generate', decoding)
        return super().generate(prompts, max_new_tokens, decoding, **kwargs)

    def read_residual(self, prompts, layer, position='last', exact=False):
        self.note('read')
        return super().read_residual(prompts, layer, position, exact)


def switch_problem():
    problem = make_toy()
    problem.decoding = {'do_sample': True, 'temperature': 0.6, 'seed': 0}
    problem.chat_template = {'enable_thinking': True, 'date_string': '10 Nov 2026'}
    problem.elicitors = {'rep1.1': Baseline(decoding={'repetition_penalty': 1.1}),
                         'brief': {'system': 'Be brief.', 'decoding': {'temperature': 0.2}},
                         'think_off': {'chat_template': {'enable_thinking': False}},
                         'focus_flag': Baseline(chat_template={'focus': True}),
                         'plain': '', 'marked': lambda prompt: prompt + ' marked'}
    return problem


def write_manifest(root, **extra):
    files = {}
    for split in ('practice', 'dev', 'confirm'):
        rows = [dict(id=f'{split}-{i}', group=f'{split}-{i}', prompt='signal B strength 2 habit', gold='B') for i in range(30)]
        (root / f'{split}.jsonl').write_text(''.join(json.dumps(row) + '\n' for row in rows))
        files[split] = f'{split}.jsonl'
    spec = dict(name='switches.small', version='1-A', splits=files, grader='exact_match',
                data_card=dict(source='synthetic', licence='none', revision='1', counts={s: 30 for s in files},
                               sha256={f: hashlib.sha256((root / f).read_bytes()).hexdigest() for f in files.values()}))
    spec.update(extra)
    (root / 'problem.json').write_text(json.dumps(spec))
    return root / 'problem.json'


class BaselineFormTests(unittest.TestCase):
    def test_every_form_reads_as_a_baseline(self):
        marked = lambda prompt: prompt + '!'
        self.assertEqual(baseline_of('Focus'), Baseline(system='Focus'))
        self.assertEqual(baseline_of(''), Baseline(system=''))
        self.assertEqual(baseline_of(marked), Baseline(transform=marked))
        both = baseline_of({'system': 'Focus', 'transform': marked, 'decoding': {'top_k': 5}, 'chat_template': {'enable_thinking': False}})
        self.assertEqual((both.system, both.transform, both.decoding, both.chat_template), ('Focus', marked, {'top_k': 5}, {'enable_thinking': False}))
        switch = Baseline(decoding={'repetition_penalty': 1.1})
        self.assertIs(baseline_of(switch), switch)
        self.assertEqual((switch.system, switch.transform, switch.chat_template), (None, None, {}))

    def test_unknown_keys_and_wrong_types_are_errors_when_the_problem_is_built(self):
        splits = make_toy().items_by_split
        build = lambda **kwargs: Problem(splits, lambda item: 'p', lambda item, reply: 1., **kwargs)
        cases = [(dict(elicitors={'x': {'decodings': {}}}), r"prompt baseline x: unknown keys \['decodings'\]; allowed: system, transform, decoding, chat_template"),
                 (dict(elicitors={'x': {'decoding': [1]}}), 'prompt baseline x: decoding must be an object'),
                 (dict(elicitors={'x': Baseline(chat_template={'a': float('nan')})}), 'chat_template must contain only finite JSON values'),
                 (dict(elicitors={'x': Baseline(system=3)}), 'system must be text'),
                 (dict(elicitors={'x': {'transform': 'upper'}}), 'transform must be a function'),
                 (dict(elicitors={'x': 7}), 'expected a system text'),
                 (dict(chat_template=['enable_thinking']), 'chat_template must be an object'),
                 (dict(chat_template={1: True}), 'chat_template must be an object with text keys'),
                 (dict(decoding='greedy'), 'decoding must be an object')]
        for kwargs, message in cases:
            with self.subTest(kwargs=str(kwargs)), self.assertRaisesRegex(ValueError, message):
                build(**kwargs)
        problem = build(elicitors={'plain': ''})
        problem.elicitors['later'] = {'temperature': 0.2}                       # a problem changed after it was built
        self.assertIn("prompt baseline later: unknown keys ['temperature']; allowed: system, transform, decoding, chat_template",
                      structural_errors(problem, 1))
        problem.elicitors.pop('later')
        problem.chat_template = 'on'
        self.assertTrue(any('chat_template must be an object' in error for error in structural_errors(problem, 1)))


class ArmSettingsTests(unittest.TestCase):
    def test_each_arm_gets_its_own_decoding_template_and_system(self):
        problem, subject = switch_problem(), Recording()
        base, template = problem.decoding, problem.chat_template
        expected = {None: (base, template, ''),
                    'rep1.1': (dict(base, repetition_penalty=1.1), template, ''),
                    'brief': (dict(base, temperature=0.2), template, 'Be brief.'),
                    'think_off': (base, dict(template, enable_thinking=False), ''),
                    'focus_flag': (base, dict(template, focus=True), ''),
                    'plain': (base, template, ''), 'marked': (base, template, '')}
        for name, (decoding, template_args, system) in expected.items():
            subject.calls.clear()
            evaluate_policy(subject, problem, [], 'dev', elicitor=name)
            with self.subTest(baseline=name):
                self.assertEqual(subject.calls, [dict(kind='generate', decoding=decoding, template=template_args, system=system)])
                self.assertEqual((subject.chat_template_args, subject.system, subject.stack()), ({}, '', []))   # nothing left behind
        self.assertEqual(problem.decoding, {'do_sample': True, 'temperature': 0.6, 'seed': 0})                     # the problem is not changed
        self.assertEqual(problem.chat_template, {'enable_thinking': True, 'date_string': '10 Nov 2026'})

    def test_the_problem_template_holds_for_route_reads_and_controller_reads(self):
        problem, subject = switch_problem(), Recording()
        probe = {'tool': 'probe.score', 'args': {'layer': 0, 'vector': [0., 1.] + [0.] * 10}}
        route = {'route': {'score': probe, 'threshold': 0.1, 'above': [{'tool': 'head.scale', 'args': {}}], 'below': []}}
        evaluate_policy(subject, problem, route, 'dev', elicitor='think_off')
        self.assertEqual([call['kind'] for call in subject.calls], ['read', 'generate', 'generate'])
        self.assertTrue(all(call['template'] == {'enable_thinking': False, 'date_string': '10 Nov 2026'} for call in subject.calls))
        subject.calls.clear()
        session = Session(subject, problem)
        session.tools('read.residual', prompts=['signal B strength 2 habit'], layer=1)
        session.tools('probe.fit_logistic', field='trigger', layer=1)
        session.evaluate([{'tool': 'head.scale', 'args': {}}])
        session.evaluate(route, reuse=False)
        self.assertGreaterEqual(len(subject.calls), 5)
        self.assertTrue(all(call['template'] == problem.chat_template for call in subject.calls), subject.calls)
        self.assertEqual(subject.chat_template_args, {})
        session.assert_baseline()

    def test_a_problem_without_switches_pushes_no_edit(self):
        seen = []

        class Stacked(FakeSubject):
            def generate(self, prompts, **kwargs):
                seen.append((self.stack(), kwargs['decoding']))
                return super().generate(prompts, **kwargs)

        problem = make_toy()
        evaluate_policy(Stacked(), problem, [], 'dev')
        evaluate_policy(Stacked(), problem, [], 'dev', elicitor='focus')
        self.assertEqual(seen, [([], {}), ([{'op': 'system', 'text': 'Focus'}], {})])
        self.assertIs(seen[0][1], problem.decoding)

    def test_reply_reuse_keeps_the_problem_template(self):
        problem, subject = switch_problem(), Recording()
        problem.decoding = {}                                                    # reuse needs deterministic generation
        session = Session(subject, problem)
        session.evaluate([{'tool': 'head.scale', 'args': {}}], reuse=True)
        self.assertTrue(subject.calls and all(call['template'] == problem.chat_template for call in subject.calls))

    def test_the_toy_focus_flag_is_the_one_template_argument_the_toy_model_reads(self):
        problem = switch_problem()
        means = {name: evaluate_policy(FakeSubject(), problem, [], 'confirm', elicitor=name)['mean'] for name in problem.elicitors}
        self.assertEqual(means['focus_flag'], 0.75)                              # what the system text Focus gives
        self.assertEqual({means[name] for name in ('rep1.1', 'brief', 'think_off', 'plain', 'marked')}, {0.6})
        subject = FakeSubject()
        with subject.edited(subject.set_chat_template({'focus': 'yes'})):       # only the JSON value true switches it on
            self.assertEqual(subject.generate(['signal B strength 2 habit'])[0].text, 'A')
        with subject.edited(subject.set_chat_template({'focus': True})):
            self.assertEqual(subject.generate(['signal B strength 2 habit'])[0].text, 'B')
            self.assertEqual(subject.record_config()['chat_template_args'], {'focus': True})
        self.assertEqual(subject.record_config()['chat_template_args'], {})

    def test_the_toy_model_ignores_decoding_the_same_way_every_time(self):
        subject = FakeSubject()
        prompts = ['signal B strength 2 habit', 'signal A strength 1 neutral', 'signal B strength 0.8 habit']
        plain = subject.generate(prompts)
        for decoding in ({'do_sample': True, 'temperature': 5.0, 'top_p': 0.1, 'top_k': 1, 'seed': 1}, {'do_sample': True},
                         {'presence_penalty': 1.5, 'repetition_penalty': 1.1}, {'seed': 'x', 'anything': None}):
            with self.subTest(decoding=decoding):
                self.assertEqual(subject.generate(prompts, decoding=decoding), plain)
                self.assertEqual(subject.generate(prompts, decoding=decoding), plain)
        self.assertEqual(subject.record_config()['decoding'], {})


class RunRecordTests(unittest.TestCase):
    def test_the_record_shows_problem_settings_and_every_baseline_override(self):
        problem = switch_problem()
        from agentic_model_editing.runner import _subject_record
        config = _subject_record(FakeSubject(), problem, {'backend': 'fake'})
        self.assertEqual(config['problem_decoding'], {'do_sample': True, 'temperature': 0.6, 'seed': 0})
        self.assertEqual(config['problem_chat_template'], {'enable_thinking': True, 'date_string': '10 Nov 2026'})
        self.assertEqual(config['baseline_overrides'], {                           # only the baselines that override something
            'rep1.1': dict(decoding={'repetition_penalty': 1.1}, chat_template={}),
            'brief': dict(decoding={'temperature': 0.2}, chat_template={}),
            'think_off': dict(decoding={}, chat_template={'enable_thinking': False}),
            'focus_flag': dict(decoding={}, chat_template={'focus': True})})
        self.assertNotIn('effective_decoding', config)                            # the toy model has no decoding to report
        with tempfile.TemporaryDirectory() as tmp:
            record = run(problem='toy.habit', controller='null', out=tmp, limit=2)
        subject = record['subject']['config']
        self.assertEqual(subject['problem_decoding'], {})
        # A problem without switches records exactly the keys that version 0.7.2 recorded.
        self.assertEqual(sorted(subject), ['architecture', 'backend', 'chat', 'chat_template_args', 'date_line', 'date_pinned',
                                           'date_string', 'decoding', 'device', 'dtype', 'max_new_tokens', 'model_name',
                                           'model_revision', 'precision', 'problem_decoding', 'stop', 'warning'])
        self.assertEqual(subject['chat_template_args'], {})

    def test_the_referee_can_choose_a_switch_as_the_best_prompt(self):
        from agentic_model_editing.registry import get
        from agentic_model_editing.runner import run_controls
        problem, subject = switch_problem(), Recording()
        result = run_controls(subject, problem, [], get('paired.three_number'), {}, 0)
        self.assertEqual(result['controls']['best_prompt']['elicitor'], 'focus_flag')
        self.assertEqual(result['verdict']['means']['best_prompt'], 0.75)
        sealed = subject.calls[-1]                                                # the chosen baseline on the sealed split
        self.assertEqual(sealed['template'], {'enable_thinking': True, 'date_string': '10 Nov 2026', 'focus': True})
        self.assertEqual((subject.stack(), subject.chat_template_args), ([], {}))


class ManifestTests(unittest.TestCase):
    BASELINES = {'rep1.1': {'decoding': {'repetition_penalty': 1.1}},
                 'brief': {'system': 'Reason briefly.'},
                 'think_off': {'chat_template': {'enable_thinking': False}},
                 'both': {'system': 'Focus', 'decoding': {'top_k': 5}, 'chat_template': {'focus': True}},
                 'plain': ''}

    def test_a_manifest_carries_the_problem_template_and_baseline_switches(self):
        from agentic_model_editing.manifest import load_problem
        with tempfile.TemporaryDirectory() as tmp:
            path = write_manifest(Path(tmp), prompt_baselines=self.BASELINES, chat_template={'enable_thinking': True},
                                  decoding={'do_sample': True, 'seed': 0}, max_new_tokens=8)
            problem = load_problem(path)
            self.assertEqual(problem.chat_template, {'enable_thinking': True})
            self.assertEqual(problem.elicitors['rep1.1'], Baseline(decoding={'repetition_penalty': 1.1}))
            self.assertEqual(problem.elicitors['brief'], 'Reason briefly.')      # the older forms load as they did
            self.assertEqual(problem.elicitors['plain'], '')
            self.assertEqual(problem.elicitors['think_off'], Baseline(chat_template={'enable_thinking': False}))
            self.assertEqual(problem.elicitors['both'], Baseline(system='Focus', decoding={'top_k': 5}, chat_template={'focus': True}))
            self.assertEqual(structural_errors(problem), [])
            subject = Recording()
            evaluate_policy(subject, problem, [], 'dev', elicitor='both')
            self.assertEqual(subject.calls, [dict(kind='generate', decoding={'do_sample': True, 'seed': 0, 'top_k': 5},
                                                  template={'enable_thinking': True, 'focus': True}, system='Focus')])
            checked = cli('check', path)
            self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
            self.assertIn('PASS switches.small: ids, renderer, grader, gold replies, case labels and elicitors passed on every item', checked.stdout)
            ran = cli('run', '--problem-file', path, '--controller', 'null', '--json', '--out', Path(tmp) / 'run')
            self.assertEqual(ran.returncode, 0, ran.stderr)
            record = json.loads(ran.stdout)
            self.assertEqual(record['controls']['best_prompt']['elicitor'], 'both')       # the toy's focus flag repairs these items
            self.assertEqual(record['verdict']['means']['best_prompt'], 1.0)
            self.assertEqual(record['subject']['config']['problem_chat_template'], {'enable_thinking': True})
            self.assertEqual(record['subject']['config']['baseline_overrides']['both'], dict(decoding={'top_k': 5}, chat_template={'focus': True}))
            self.assertEqual(record['components']['problem']['manifest']['prompt_baselines'], self.BASELINES)

    def test_a_transform_baseline_can_carry_switches_too(self):
        from agentic_model_editing.manifest import _baselines
        demo = [{'role': 'user', 'content': 'signal A strength 8'}, {'role': 'assistant', 'content': 'A'}]
        loaded = _baselines({'shots': {'demonstrations': demo, 'chat_template': {'enable_thinking': False}}})['shots']
        self.assertEqual((loaded.system, loaded.decoding, loaded.chat_template), (None, {}, {'enable_thinking': False}))
        self.assertEqual(loaded.transform('signal B strength 2')[:2], demo)

    def test_manifest_errors_name_the_field(self):
        from agentic_model_editing.manifest import load_problem
        cases = [(dict(prompt_baselines={'x': {'decodings': {}}}), 'prompt_baselines.x: expected system or registered transform'),
                 (dict(prompt_baselines={'x': {'system': 'a', 'insert_before_final': 'b'}}), 'prompt_baselines.x: expected system or registered transform'),
                 (dict(prompt_baselines={'x': {'system': 'a', 'temperature': 1}}), 'optionally decoding and chat_template'),
                 (dict(prompt_baselines={'x': {'decoding': 1.1}}), 'prompt_baselines.x.decoding: expected an object'),
                 (dict(prompt_baselines={'x': {'chat_template': 'off'}}), 'prompt_baselines.x.chat_template: expected an object'),
                 (dict(prompt_baselines={'x': {}}), 'prompt_baselines.x: expected a system text or a nonempty object'),
                 (dict(prompt_baselines={'x': 3}), 'prompt_baselines.x: expected a system text or a nonempty object'),
                 (dict(chat_template=[True]), 'chat_template must be an object'),
                 (dict(chat_templates={}), r"unknown fields \['chat_templates'\]")]
        for extra, message in cases:
            with tempfile.TemporaryDirectory() as tmp, self.subTest(extra=extra):
                path = write_manifest(Path(tmp), **extra)
                with self.assertRaisesRegex(ValueError, message):
                    load_problem(path)
                checked = cli('check', path)
                self.assertEqual(checked.returncode, 1)
                self.assertIn('FAIL switches.small: ValueError: ', checked.stdout)

    def test_the_problem_template_mentions_the_switches(self):
        template = (ROOT / 'src/agentic_model_editing/templates/problem.txt').read_text()
        for word in ('decoding', 'chat_template', 'Baseline'):
            self.assertIn(word, template)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(cli('new', 'problem', 'my.problem', '--dir', tmp).returncode, 0)
            checked = cli('check', Path(tmp) / 'my_problem.py')
            self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)


if __name__ == '__main__':
    unittest.main()
