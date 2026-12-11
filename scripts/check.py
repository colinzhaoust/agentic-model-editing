"""Run every offline target and report its outcome; next read docs/testing.md."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
# The same commands as the Makefile targets of the same names (a test keeps the two lists equal).
# They are started directly, so this script needs Python only, not make.
STAGES = {
    'compile': ['-m compileall -q src tests examples scripts benchmarks'],
    'cpu-test': ['-m unittest discover -s tests -t .'],
    'docs-test': ['scripts/docs_test.py'],
    'docs-check': ['scripts/generate_benchmarks.py --check', 'scripts/generate_reference.py --check',
                   'scripts/generate_catalogue.py --check', 'scripts/generate_models.py --check',
                   'scripts/generate_tour.py --check', 'scripts/generate_upkeep.py --check',
                   'examples/opening_case/generate.py --check', 'assets/drawn_record.py --check'],
    'research-check': ['related_work/lint.py', 'related_work/render.py --check', 'related_work/render_map.py --check',
                       'space/render_map_page.py --check', 'space/render_methods.py --check'],
}
# A check that redraws a committed image needs the libraries the image was drawn with
# (assets/REQUIREMENTS-figures.txt). These exit codes say the redraw could not be made or compared here; this
# script reports them as SKIP with the reason and goes on. Any other nonzero code, a stale image included, still
# fails. Whether an image is stale does not wait for a redraw: `assets/drawn_record.py --check` (docs-check)
# hashes the recorded inputs and images of every drawing script, with the standard library.
REDRAW_SKIPS = {
    'related_work/render_map.py --check': {
        3: 'not comparable: the plotting libraries here are other versions than those that drew the committed map',
        4: 'not drawn: matplotlib and Pillow are not installed',
    },
}
SKIP_REPORT = 'AME_SKIP_REPORT'      # tests/__init__.py appends the reason of every skipped test to this file


def environment(cache, target):
    """The offline settings the Makefile exports, with bytecode kept out of the tree."""
    paths = [str(ROOT/'src'), str(ROOT)]
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(paths), PYTHONDONTWRITEBYTECODE='1', PIP_NO_INDEX='1',
               HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', PYTHONPYCACHEPREFIX=cache)
    if target in ('cpu-test', 'docs-test'):
        env['AME_TEST_TIER'] = 'stdlib'
    env[SKIP_REPORT] = str(Path(cache)/('skipped-' + target + '.jsonl'))
    return env


def skipped_tests(env):
    """How many tests of a stage were skipped, by reason; empty when the stage ran no test or skipped none."""
    report = Path(env[SKIP_REPORT])
    if not report.is_file():
        return Counter()
    return Counter(json.loads(line) for line in report.read_text().splitlines() if line.strip())


def main(run=subprocess.run):
    failed, lines = [], []
    with tempfile.TemporaryDirectory(prefix='ame-check-') as cache:
        for target, commands in STAGES.items():
            ok, env, skips = True, environment(cache, target), []
            for command in commands:      # every command of a stage runs, as make -k would not stop the report
                try:
                    code = run([sys.executable] + command.split(), env=env, cwd=ROOT).returncode
                except OSError as exc:
                    print(f'could not start {sys.executable} {command}: {exc}', flush=True)
                    code = 1
                if code in REDRAW_SKIPS.get(command, {}):
                    skips.append(f'SKIP {command}: {REDRAW_SKIPS[command][code]} (exit {code}); '
                                 'see docs/testing.md, "Checks that need the figure libraries"')
                    print(skips[-1], flush=True)
                else:
                    ok &= code == 0
            print('SUMMARY ' + target + ': ' + ('PASS' if ok else 'FAIL') +
                  (f' ({len(skips)} check skipped)' if skips else ''), flush=True)
            lines += skips
            counts = skipped_tests(env)
            if counts:
                lines.append(f'SKIPPED TESTS {target}: {sum(counts.values())}')
                lines += [f'  {count:3d}  {reason}' for reason, count in sorted(counts.items(), key=lambda row: (-row[1], row[0]))]
            if not ok:
                failed.append(target)
    if lines:       # gathered here, after the last stage, so a reader of the end of the output sees what did not run
        print('\nNot run, and why:\n' + '\n'.join(lines), flush=True)
    return int(bool(failed))


if __name__ == '__main__':
    raise SystemExit(main())
