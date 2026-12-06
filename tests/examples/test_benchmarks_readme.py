"""benchmarks/README.md gives the command behind every row of benchmarks/table.md; next read benchmarks/README.md."""
import importlib.util
import json
import shlex
import unittest
from tests.docs.test_commands import FENCE
from tests.framework_support import ROOT


def shell_commands(text):
    """Every command of the shell blocks of a page, continuation lines joined, as token lists."""
    found = []
    for match in FENCE.finditer(text):
        if match[1].strip() in ('bash', 'console', 'sh'):
            found += [shlex.split(line) for line in match[2].replace('\\\n', ' ').splitlines() if line.strip()]
    return found


def run_builtins_parser():
    spec = importlib.util.spec_from_file_location('run_builtins', ROOT/'benchmarks/run_builtins.py')
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.path.insert(0, str(ROOT/'benchmarks'))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(ROOT/'benchmarks'))
    return module.build_parser()


def problem_name(path):
    """The problem a --problem-file names; local-problem/ is the builder's default, stored.pushback."""
    if path.startswith('local-problem/'):
        return 'stored.pushback'
    return json.loads((ROOT/path).read_text())['name']


def settings(command):
    """What a shown command would record: problem, model, controller, seed, budget, date, batch size, precision."""
    if command[:2] == ['python', 'benchmarks/run_builtins.py']:
        args = run_builtins_parser().parse_args(command[2:])
        controllers = args.controllers.split(',')
        return [dict(problem=problem_name(args.problem_file), model=args.model_name, controller=c.split(':')[0], recipe='2-A',
                     seed=s, budget=args.budget, date=args.date, batch_size=args.batch_size or 16, dtype=args.dtype,
                     device=args.device) for c in controllers for s in args.seeds]
    if command[:2] == ['ame', 'run']:
        from agentic_model_editing.cli import command_config, parser
        config = command_config(parser().parse_args(command[1:]))
        subject = config['subject']
        args = dict(arg.split('=', 1) for arg in parser().parse_args(command[1:]).controller_args)
        return [dict(problem=problem_name(config['problem']['file']), model=subject['model_name'],
                     controller=config['controller']['name'] if isinstance(config['controller'], dict) else config['controller'],
                     recipe=args.get('recipe', '2-A'), seed=config['seed'],
                     budget=config.get('budget', 25), date=subject['chat_template_args']['date_string'],
                     batch_size=subject.get('batch_size', 16), dtype=subject['dtype'], device=subject['device'])]
    return []


class BenchmarksReadmeTests(unittest.TestCase):
    def test_every_published_row_has_a_command_that_gives_its_settings(self):
        shown = [row for command in shell_commands((ROOT/'benchmarks/README.md').read_text()) for row in settings(command)]
        self.assertTrue(shown)
        for path in sorted((ROOT/'results/benchmarks').glob('*.json')):
            record = json.loads(path.read_text())
            subject = record['subject']['config']
            controller = record['config']['controller']
            want = dict(problem=record['benchmark']['problem'], model=record['model_name'], controller=controller['name'],
                        recipe=controller['args'].get('recipe', '1-A') if controller['name'] == 'grid.openings' else '2-A',
                        seed=record['config']['seed'], budget=record['config']['budget'],
                        date=subject['chat_template_args']['date_string'], batch_size=subject['batch_size'],
                        dtype=subject['dtype'], device=subject['device'].split(':')[0])
            self.assertIn(want, shown, path.name)

    def test_the_page_is_current(self):
        text = (ROOT/'benchmarks/README.md').read_text()
        self.assertNotIn('No questions or weights are shipped', text)
        self.assertIn('--batch-size', text)
        self.assertIn('--all-baselines', text)
        self.assertIn('fixed:', text)
        self.assertIn('framework version', text)


if __name__ == '__main__':
    unittest.main()
