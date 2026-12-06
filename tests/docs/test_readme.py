"""Execute README shell examples and compare their shown stdout; next read FIX5_NOTES.md."""
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
from tests.framework_support import ROOT, SRC

FENCES = re.compile(r'^```([^\n]*)\n(.*?)^```[ \t]*$', re.M | re.S)


def blocks(text):
    """Extract every shell fence, its adjacent marker and its next output fence."""
    fences = list(FENCES.finditer(text))
    result = []
    for index, match in enumerate(fences):
        if match[1] not in ('bash', 'console'):
            continue
        above = '\n'.join(text[:match.start()].splitlines()[-2:])
        reason = ''
        if re.search(r'\b(GPU|model|cluster)\b', above, re.I):
            reason = 'GPU/model/cluster marker in the two preceding lines'
        elif re.search(r'\bgit clone\b|\bpip install\b', match[2]):
            reason = 'ownership conflict: unpublished remote install requires network; no shown output'
        elif re.search(r'--model\b|--device cuda\b', match[2]):
            reason = 'ownership conflict: requires unshipped local model/data; marker is outside the preceding two lines'
        expected = None
        if index+1 < len(fences) and fences[index+1][1] in ('', 'text'):
            expected = fences[index+1][2].rstrip('\n')
        result.append(dict(line=text[:match.start()].count('\n')+1, code=match[2], expected=expected, skip=reason))
    return result


def matches(actual, expected, directory):
    """Allow only the temporary run directory and README-declared ellipses."""
    actual = actual.rstrip('\n').replace(str(directory) + os.sep, '')
    pattern = re.escape(expected).replace('…', '.*?')
    return re.fullmatch(pattern, actual, re.S) is not None


def execute(code, directory):
    """Run an unchanged shell block using ame and python functions bound to this Python.

    The README runs commands that name a file under examples/ or benchmarks/ from the clone; here those two folders
    are linked into the empty run directory instead, so the block reads them and still writes nothing into the
    repository."""
    for name in ('examples', 'benchmarks'):
        link = Path(directory)/name
        if not link.exists():
            link.symlink_to(ROOT/name, target_is_directory=True)
    setup = ('ame() { ' + shlex.quote(sys.executable) + ' -m agentic_model_editing "$@"; }\n'
             'python() { ' + shlex.quote(sys.executable) + ' "$@"; }\n')
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(SRC),str(ROOT)]), PYTHONDONTWRITEBYTECODE='1',
               PIP_NO_INDEX='1', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    return subprocess.run(['/bin/sh','-eu','-c',setup+code], cwd=directory, env=env,
                          capture_output=True, text=True, timeout=60)


class ReadmeTests(unittest.TestCase):
    def test_extraction_and_strict_matching(self):
        text = 'GPU example\n\n```bash\ncommand\n```\n\n```text\nvalue …\n```\n'
        extracted = blocks(text)
        self.assertIn('marker', extracted[0]['skip'])
        self.assertTrue(matches('value 123\n', 'value …', '/tmp/run'))
        self.assertFalse(matches('value 1.001\n', 'value 1.000', '/tmp/run'))
        self.assertFalse(matches('extra\nvalue 1\n', 'value 1', '/tmp/run'))

    def test_make_docs_target_covers_all_three_sources(self):
        make = (ROOT/'Makefile').read_text()
        self.assertIn('docs-test:', make)
        for module in ('tests.docs', 'tests.space'):
            self.assertIn(module, make)


def make_test(block):
    def test(self):
        if block['skip']:
            self.skipTest(block['skip'])
        self.assertIsNotNone(block['expected'], 'README command lacks shown output')
        with tempfile.TemporaryDirectory() as tmp:
            result = execute(block['code'], tmp)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            self.assertTrue(matches(result.stdout, block['expected'], tmp),
                            'README line '+str(block['line'])+' output differs. Actual:\n'+result.stdout[:5000])
    return test


for block in blocks((ROOT/'README.md').read_text()):
    setattr(ReadmeTests, 'test_readme_line_' + str(block['line']), make_test(block))
