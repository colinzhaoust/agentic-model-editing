"""Offline editable installation and real entry-point discovery, with no mocks."""
import json
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
import venv
from pathlib import Path
from tests.framework_support import ROOT


def require_offline_builder(test, executable):
    """Skip only a measured missing offline prerequisite, never an install failure."""
    probe = subprocess.run([str(executable), '-c',
        'import setuptools; from setuptools import build_meta; '
        'assert int(setuptools.__version__.split(".")[0]) >= 61, "setuptools>=61 required by pyproject.toml"; '
        'from setuptools.dist import Distribution; Distribution().get_command_class("bdist_wheel")'], capture_output=True, text=True)
    if probe.returncode:
        test.skipTest('offline build needs local setuptools>=61 with bdist_wheel; downloads forbidden: ' + probe.stderr.strip())


def assert_installed(test, result):
    """Preserve both installer streams on an actual build failure."""
    test.assertEqual(result.returncode, 0, 'offline installer failed:\n' + result.stdout + result.stderr)


@unittest.skipUnless(os.environ.get('AME_TEST_TIER') == 'install', 'run make check-install for offline packaging')
@unittest.skipUnless(importlib.util.find_spec('setuptools'), 'offline installation needs locally installed setuptools; downloads forbidden')
class PackagingTests(unittest.TestCase):
    def test_core_and_entry_point_plugin_install_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            environment=Path(tmp)/'env'
            venv.EnvBuilder(with_pip=True, system_site_packages=True).create(environment)
            executable=environment/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
            env=dict(os.environ,PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PIP_NO_CACHE_DIR='1')
            # Copy sources so installation cannot write build metadata into the checked-out tree.
            import shutil
            source=Path(tmp)/'repo'
            shutil.copytree(ROOT,source,ignore=shutil.ignore_patterns('__pycache__','*.egg-info','.pytest_cache'))
            # ensurepip supplies setuptools on Python 3.9, but not the optional wheel command.
            # Use its legacy editable path when wheel is absent; test the same console script and entry point.
            require_offline_builder(self, executable)
            for path in (source,source/'examples/plugin_package'):
                command=[str(executable),'-m','pip','install','--no-index','--no-deps','--no-build-isolation','-e',str(path)]
                result=subprocess.run(command,cwd=path,capture_output=True,text=True,env=env)
                assert_installed(self, result)
            command=environment/('Scripts/ame.exe' if os.name=='nt' else 'bin/ame')
            result=subprocess.run([str(command),'list','--json'],capture_output=True,text=True,env=env,cwd=tmp)
            self.assertEqual(result.returncode,0,result.stderr)
            names={row['name'] for row in json.loads(result.stdout)}
            self.assertTrue({'mylab.head','mylab.problem','mylab.metric','mylab.controller'} <= names)
            result=subprocess.run([str(command),'check','mylab.head'],capture_output=True,text=True,env=env,cwd=tmp)
            self.assertEqual(result.returncode,0,result.stderr+result.stdout)
            self.assertIn('PASS',result.stdout)


class InstallerDiagnosticsTests(unittest.TestCase):
    def test_setup_shim_repeats_the_pyproject_fields(self):
        # Older pip installs through setup.py; with setuptools before 61 the shim supplies the metadata itself.
        project=(ROOT/'pyproject.toml').read_text()
        shim=(ROOT/'setup.py').read_text()
        self.assertIn('package-dir = {"" = "src"}',project)
        for needle in ('name = "agentic-model-editing"','ame = "agentic_model_editing.cli:main"',
                       '"templates/*.txt", "harness/prompts/*.txt"','requires-python = ">=3.9"'):
            self.assertIn(needle,project)
        for needle in ("'agentic-model-editing'","ame = agentic_model_editing.cli:main","'templates/*.txt'",
                       "'harness/prompts/*.txt'","'>=3.9'","package_dir={'': 'src'}"):
            self.assertIn(needle,shim)

    def test_install_failure_includes_both_streams(self):
        failed = subprocess.CompletedProcess(['installer'], 1, 'builder stdout', 'builder stderr')
        with self.assertRaises(AssertionError) as error:
            assert_installed(self, failed)
        self.assertIn('builder stdout', str(error.exception))
        self.assertIn('builder stderr', str(error.exception))
