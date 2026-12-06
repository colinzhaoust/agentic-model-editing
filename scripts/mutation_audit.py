"""Run destructive test mutations only in disposable copies of this repository."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIX = 'tests.core.test_framework_fix1.FixTests.'
MUTATIONS = [
    ('m1', 'session.py', [(" if k != 'confirm'", '')], FIX+'test_m1_confirm_absent_from_every_public_iteration'),
    ('m2', 'runner.py', [("        verdict['claim'] = False\n        verdict['claim_refused'].append(reason)", "        verdict['claim_refused'].append(reason)")], FIX+'test_03_absent_controls_prevent_otherwise_positive_claim'),
    ('m3', 'runner.py', [("evaluate(problem, [], 'dev', elicitor=name)", "evaluate(problem, [], 'confirm', elicitor=name)")], FIX+'test_m3_best_prompt_selected_on_dev'),
    ('m4', 'tools/__init__.py', [('import math', 'import numpy\nimport math')], FIX+'test_m4_builtins_and_checkers_import_no_numeric_libraries'),
    ('m5', 'runner.py', [("    if session.violations:\n        raise RuntimeError('controller violated session rules: ' + '; '.join(session.violations))", ''), ('    session.assert_baseline()\n    components', '    components')], FIX+'test_m5_finish_rejects_caught_violation_and_state_change'),
    ('m6', 'stats.py', [("if comparison['interval'][0] <= 0:", "if name == 'unedited' and comparison['interval'][0] <= 0:")], FIX+'test_m6_every_comparison_required'),
    ('m7', 'session.py', [('shuffle.shuffle(leaves)', 'pass  # mutation: no shuffle')], 'tests.controllers.test_framework_integration.ExperimentTests.test_planted_ground_truth_seeds_zero_to_four'),
    ('m8', 'session.py', [('referee_meter = PassMeter(max_items_per_pass=controller_meter.max_items_per_pass)', 'referee_meter = controller_meter')], 'tests.core.test_framework_core.SessionTests.test_confirm_once_and_no_later_operations'),
    ('own1', 'stats.py', [('if len(set(groups)) < min_groups:', 'if False:')], FIX+'test_02_group_floor_even_for_constant_differences'),
    ('own2', 'session.py', [("result = {'tool': name, 'args': args}", "result = _invoke(self._subject, {'tool': name, 'args': args})")], FIX+'test_01_controller_attack_has_no_live_edit'),
    ('own3', 'session.py', [("raise ValueError('commit a policy first; [] means no edit')", 'self.commit([])')], FIX+'test_04_explicit_completion_and_closed_result'),
    ('own4', 'stats.py', [('not _number(value) or not math.isclose(value, computed[name], abs_tol=1e-12)', 'False')], FIX+'test_05_record_arithmetic_and_types'),
    ('own5', 'subject.py', [('if batch_size > self.max_items_per_pass:', 'if False:')], FIX+'test_09_meter_limit_and_readonly_tool_view'),
]


def main():
    """Print each mutation's targeted test and measured exit status as JSON."""
    results = []
    for name, module, replacements, test in MUTATIONS:
        with tempfile.TemporaryDirectory(prefix='mutation-', dir=ROOT.parent) as temporary:
            copy = Path(temporary)/'repo'
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns('__pycache__', '.pytest_cache', '*.egg-info', 'ame-runs'))
            path = copy/'src/agentic_model_editing'/module
            text = path.read_text()
            for before, after in replacements:
                if before not in text:
                    raise RuntimeError(f'{name}: mutation anchor missing')
                text = text.replace(before, after, 1)
            path.write_text(text)
            if name == 'm5':
                stats = copy/'src/agentic_model_editing/stats.py'
                stats.write_text(stats.read_text().replace("if fingerprints.get('before') != fingerprints.get('after'):", 'if False:'))
            result = subprocess.run([sys.executable, '-m', 'unittest', test], cwd=copy,
                                    env=dict(os.environ, PYTHONPATH=str(copy/'src'), PYTHONDONTWRITEBYTECODE='1'),
                                    capture_output=True, text=True)
            results.append(dict(mutation=name, test=test, killed=result.returncode != 0, returncode=result.returncode))
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
