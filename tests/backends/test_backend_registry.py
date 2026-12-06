"""Backend extension contracts; next read docs/add-a-backend.md."""
import inspect
import json
import tempfile
import unittest
from pathlib import Path
from tests.framework_support import cli
from agentic_model_editing import runner


class BackendRegistryTests(unittest.TestCase):
    def test_runner_has_no_backend_names(self):
        text = inspect.getsource(runner)
        for name in ('fake', 'hf', 'FakeSubject', 'HFSubject'):
            self.assertNotRegex(text, r'\b' + name + r'\b')

    def test_scaffold_runs_and_checks_without_package_edits(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = cli('new', 'backend', 'custom.adapter', '--dir', tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            plugin = str(Path(tmp)/'custom_adapter.py')
            result = cli('check', 'custom.adapter', '--plugin', plugin)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for spec in ('custom.adapter', 'custom.adapter:fixture'):
                result = cli('run', '--model', spec, '--plugin', plugin, '--controller', 'null', '--out', str(Path(tmp)/spec.replace(':','_')))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                record = json.loads((Path(tmp)/spec.replace(':','_')/'result.json').read_text())
                self.assertEqual(record['components']['backend']['name'], 'custom.adapter')
                self.assertIn('source_sha256', record['components']['backend'])

    def test_checker_catches_missing_meter_and_broken_undo(self):
        from agentic_model_editing.checks import check_backend
        from agentic_model_editing.backends.fake import FakeSubject
        subject = FakeSubject()
        check_backend('fake', subject=subject).assert_ok()
        subject.read_logits = lambda prompts, tokens: [{} for _ in prompts]
        self.assertFalse(check_backend('fake', subject=subject).ok)
        subject = FakeSubject()
        subject.pop = lambda: subject._stack.pop()
        self.assertFalse(check_backend('fake', subject=subject).ok)

    def test_custom_backend_identity_uses_native_precision(self):
        from types import SimpleNamespace
        from agentic_model_editing.records import subject_identity
        class LocalModel:
            def parameters(self):
                return iter([SimpleNamespace(dtype='torch.bfloat16')])
        subject = SimpleNamespace(backend='custom.adapter', native=LocalModel(), name='public-model', revision='abc')
        identity = subject_identity(subject)
        self.assertEqual(identity['precision'], 'bfloat16')
        self.assertEqual(identity['architecture'], 'LocalModel')
