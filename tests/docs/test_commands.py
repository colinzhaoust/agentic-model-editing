"""Every `ame` command shown in a fenced block parses with the real argument parser; next read test_readme.py.

The README and docs tests execute the blocks that can run on the toy model. A block that needs a real model, a
GPU or an API key is skipped there, so nothing used to read its command line at all: an option that does not
exist stayed in three pages. Here every command of every shell block is parsed, placeholders such as MODEL_DIR
included, and the settings of an `ame run` are resolved as far as they go without loading a model.
"""
import contextlib
import io
import json
import re
import shlex
import unittest
from tests.framework_support import ROOT

FENCE = re.compile(r'^```([^\n]*)\n(.*?)^```[ \t]*$', re.M | re.S)
SHELL = ('bash', 'console', 'sh', 'shell')
PAGES = ('README.md', 'docs/*.md', 'data/*/README.md', 'examples/*/README.md', 'benchmarks/README.md')


def commands(text):
    """(line number, tokens after `ame`) for every `ame` command in the shell blocks of a page."""
    found = []
    for match in FENCE.finditer(text):
        if match[1].strip() not in SHELL:
            continue
        first = text[:match.start(2)].count('\n') + 1
        logical, start = '', None
        for offset, line in enumerate(match[2].splitlines()):
            start = first + offset if start is None else start
            if line.rstrip().endswith('\\'):
                logical += line.rstrip()[:-1] + ' '
                continue
            lexer = shlex.shlex(logical + line, posix=True, punctuation_chars=True)
            lexer.whitespace_split = True
            words, logical = [[]], ''
            for token in lexer:                      # a pipe, && or ; starts the next command of the line
                if token and set(token) <= set('|&;()<>'):
                    words.append([])
                else:
                    words[-1].append(token)
            found += [(start, tokens[1:]) for tokens in words if tokens[:1] == ['ame']]
            start = None
    return found


def parse_error(tokens):
    """None when the command line is accepted, else what the parser (or the config builder) said."""
    from agentic_model_editing.cli import command_config, json_argument, parser
    from agentic_model_editing.registry import backend_spec
    stderr = io.StringIO()
    try:
        with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
            args = parser().parse_args(tokens)
    except SystemExit as exc:
        return None if exc.code == 0 else stderr.getvalue().strip().splitlines()[-1]
    inline = getattr(args, 'policy', None) is None or args.policy.lstrip()[:1] in ('[', '{')
    if args.command == 'run' and args.config is None and inline:     # no file to read: resolve the settings too
        try:
            backend_spec(command_config(args)['subject'])
        except ValueError as exc:
            return str(exc)
    return None


class ShownCommandTests(unittest.TestCase):
    def test_every_ame_command_in_a_shell_block_parses(self):
        pages = sorted(path for pattern in PAGES for path in ROOT.glob(pattern))
        seen, problems = 0, []
        for path in pages:
            for line, tokens in commands(path.read_text()):
                seen += 1
                error = parse_error(tokens)
                if error:
                    problems.append(f'{path.relative_to(ROOT)}:{line}: ame {" ".join(tokens)}\n    {error}')
        self.assertGreater(seen, 40)                 # the pages hold dozens of commands; none means the scan broke
        self.assertEqual(problems, [], '\n' + '\n'.join(problems))

    def test_the_real_model_commands_are_among_those_parsed(self):
        for name in ('README.md', 'docs/real-models.md', 'data/pushback_entityquestions/README.md'):
            runs = [tokens for _, tokens in commands((ROOT/name).read_text()) if '--model' in tokens and tokens[0] == 'run']
            self.assertTrue(runs, name)
            for tokens in runs:
                self.assertIsNone(parse_error(tokens), name)

    def test_extraction_joins_continued_lines_and_splits_pipes(self):
        text = "```bash\nprintf '%s\\n' '{}' | ame serve\name run --problem toy.habit \\\n    --out x   # comment\n```\n\n```text\name not a command\n```\n"
        self.assertEqual(commands(text), [(2, ['serve']), (3, ['run', '--problem', 'toy.habit', '--out', 'x'])])

    def test_an_unknown_option_and_a_setting_the_backend_lacks_are_reported(self):
        self.assertIn('unrecognized arguments: --no-such-option', parse_error(['run', '--no-such-option', '1']))
        self.assertIn("unknown arguments ['chat_template_args']", parse_error(['run', '--date', '10 Nov 2026']))
        self.assertIsNone(parse_error(['run', '--model', 'MODEL_DIR', '--date', '10 Nov 2026', '--seed', '7']))
        self.assertIsNone(parse_error(['run', '--help']))


class DateOptionTests(unittest.TestCase):
    def test_date_sets_the_template_argument_and_keeps_the_others(self):
        from agentic_model_editing.cli import command_config, parser
        args = parser().parse_args(['run', '--model', 'hf:some-model', '--date', '10 Nov 2026'])
        self.assertEqual(command_config(args)['subject'],
                         {'backend': 'hf', 'model': 'some-model', 'chat_template_args': {'date_string': '10 Nov 2026'}})
        args = parser().parse_args(['run', '--model', 'hf:some-model', '--date', '10 Nov 2026',
                                    '-S', 'chat_template_args={"enable_thinking": false, "date_string": "old"}'])
        self.assertEqual(command_config(args)['subject']['chat_template_args'],
                         {'enable_thinking': False, 'date_string': '10 Nov 2026'})
        self.assertNotIn('chat_template_args', command_config(parser().parse_args(['run']))['subject'])

    def test_the_toy_backend_refuses_it_as_it_refuses_batch_size(self):
        import tempfile
        from pathlib import Path
        from tests.framework_support import cli
        with tempfile.TemporaryDirectory() as tmp:
            refused = cli('run', '--date', '10 Nov 2026', '--out', Path(tmp)/'run')
            self.assertEqual(refused.returncode, 1)
            self.assertIn("subject.fake: unknown arguments ['chat_template_args']", refused.stderr)
            self.assertFalse((Path(tmp)/'run').exists())

    def test_the_shown_command_gives_the_settings_of_the_stored_record(self):
        """README section 5 against the record of the row under it: seed, budget, controller, date, precision."""
        from agentic_model_editing.cli import command_config, parser
        from agentic_model_editing.params import validate_args
        from agentic_model_editing.registry import backend_spec, get
        record = json.loads((ROOT/'results/benchmarks/grid.openings-seed7-entityquestions-llama-3.2-3b-instruct.json').read_text())
        stored = record['subject']['config']
        for name in ('README.md', 'docs/real-models.md', 'data/pushback_entityquestions/README.md'):
            tokens = next(t for _, t in commands((ROOT/name).read_text()) if t[0] == 'run' and '--model' in t)
            config = command_config(parser().parse_args(tokens))
            self.assertEqual(config['seed'], record['config']['seed'], name)
            self.assertEqual(config.get('budget', 25), record['config']['budget'], name)
            controller = get(config['controller'], 'controller')
            self.assertEqual(dict(name=controller.name, args=validate_args(controller.schema, {}, controller.name)),
                             record['config']['controller'], name)
            self.assertEqual(config['problem'], {'file': 'data/pushback_entityquestions/llama-3.2-3b-instruct/problem.json'})
            _, settings = backend_spec(config['subject'])
            for key in ('chat_template_args', 'dtype', 'batch_size', 'chat'):
                self.assertEqual(settings[key], stored[key], (name, key))
            self.assertTrue(stored['device'].startswith(settings['device']), name)
            self.assertNotIn('decoding', config['subject'])          # the record's decoding is the backend's default
