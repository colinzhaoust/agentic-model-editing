"""Refresh measured documentation sections and core size; next read docs/testing.md."""
import argparse
import json
from pathlib import Path
import re
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from agentic_model_editing.display import number

CORE = ('params', 'subject', 'problem_types', 'registry', 'policy', 'session', 'stats', 'manifest', 'checkpoint')


def core_size(root=ROOT):
    """Count physical source lines exactly as wc -l does."""
    return sum((root/'src/agentic_model_editing'/(name+'.py')).read_bytes().count(b'\n') for name in CORE)


def measured(records):
    """Read only observations present on disk, preserving exact counts and identities."""
    records = Path(records)
    doctors = [json.loads(p.read_text()) for p in sorted((records/'model_checks').rglob('*.json'))]
    replays = [(p.stem, json.loads(p.read_text())) for p in sorted((records/'replays').glob('*.json'))]
    lines = ['## Published measurements', '',
             f'The supplied records contain {len(doctors)} doctor checks and {len(replays)} stored-run replays. These are recorded observations, not fresh executions by this documentation generator.', '']
    if doctors:
        lines += ['Model and revision | Precision | Doctor outcomes | Retained library hooks', '--- | --- | --- | ---']
        for row in doctors:
            counts = {status: sum(c['status'] == status for c in row['checks']) for status in ('PASS', 'WARN', 'FAIL', 'SKIP', 'INFO')}
            hooks = next((c['value'].get('retained', 'unavailable') for c in row['checks'] if c['name'] == 'library hidden-state hooks'), 'unavailable')
            lines.append(f"{row['model_name']} @ {row.get('model_revision') or 'unknown'} | {row['precision']} | " + ', '.join(f'{v} {k}' for k, v in counts.items() if v) + f' | {hooks}')
        lines += ['', 'The Llama date warnings concern its plain, system and prefix chat templates. Pin the date when reproducing a run. INFO hook counts describe the library capture path, not hooks left by the framework read tool.', ''] if any('date' in c['name'] and c['status'] == 'WARN' for row in doctors for c in row['checks']) else ['']
    if replays:
        lines += ['Run | Arm | Items | Stored score | Replayed score | Identical credits | Identical text | Acceptance', '--- | --- | --- | --- | --- | --- | --- | ---']
        for name, row in replays:
            for arm in ('unedited', 'frozen'):
                a = row['arms'][arm]
                lines.append(f"{name} | {arm} | {a['n']} | {number(a['stored_score'])} | {number(a['framework_score'])} | {a['identical_credit']}/{a['n']} | {a['identical_text']}/{a['n']} | " + ('trial' if row['trial'] else 'pass' if row['passed'] else 'fail'))
        passed = sum(row['passed'] and not row['trial'] for _, row in replays)
        lines += ['', f'{passed} of {len(replays)} replays pass the full-run acceptance rule. Scores are displayed to three decimals; the JSON records retain every digit. '
                  'Acceptance requires at least 99% credit agreement in each arm and scores within 0.01 of the stored values. It does not require identical reply text, and does not establish that the edit beats every control.', '']
    return '\n'.join(lines)


def replace_section(text, name, replacement):
    """Replace an explicitly generated block, leaving the surrounding guide editable."""
    start, end = '<!-- generated: '+name+' -->', '<!-- end generated: '+name+' -->'
    block = start+'\n'+replacement.rstrip()+'\n'+end
    if start not in text:
        return text.rstrip()+'\n\n'+block+'\n'
    return re.sub(re.escape(start)+r'.*?'+re.escape(end), lambda _: block, text, flags=re.S)


def package_size(root=ROOT):
    """Physical lines (as wc -l counts them) and file count of the whole package."""
    files = sorted((root/'src/agentic_model_editing').rglob('*.py'))
    return sum(f.read_bytes().count(b'\n') for f in files), len(files)


def builtin_counts():
    """Registered built-in components by category, as `ame list` shows them."""
    from agentic_model_editing.registry import COMPONENTS, discover
    discover()
    counts = {}
    for component in COMPONENTS.values():
        counts[component.category] = counts.get(component.category, 0) + 1
    return counts


def readme_size(root=ROOT):
    lines, files = package_size(root)
    counts = builtin_counts()
    order = ('tool', 'problem', 'referee', 'controller', 'grader', 'transform', 'backend')
    parts = ', '.join(f'{counts[k]} {k}s' for k in order if counts.get(k))
    return (f'The core that every component depends on is nine modules (`params`, `subject`,\n'
            f'`problem_types`, `registry`, `policy`, `session`, `stats`, `manifest`, `checkpoint`): {core_size(root):,}\n'
            f'lines by `wc -l`. The whole package is {lines:,} lines of Python in {files} files. The core imports no\n'
            f'built-in component, and only `backends/hf.py` imports torch. `ame list` prints the {sum(counts.values())}\n'
            f'built-ins ({parts}), and\n[the catalogue](docs/catalogue.md) links each to its page.')


def readme_findings(root=ROOT):
    """The post's numbered findings, with the status each gives itself, copied from FINDINGS.md."""
    post = (root/'FINDINGS.md').read_text()
    title = re.search(r'^# (.+)$', post, re.M).group(1)
    if '**What we found' in post:        # only the findings list, not later numbered lists
        post = post.split('**What we found', 1)[1].split('**What to take away', 1)[0]
    items = re.findall(r'^(\d)\. \*\*(.+?)\*\*(.*?)(?=^\d\. \*\*|^\s*$)', post, re.M | re.S)
    words = {3: 'three', 4: 'four', 5: 'five', 6: 'six'}
    count = words.get(len(items), str(len(items)))
    lines = [f'The post: [**{title}**](FINDINGS.md).',
             f'Its {count} findings, in its own words and with the status it gives each:', '']
    for n, head, body in items:
        head, flat = ' '.join(head.split()).rstrip('.') + '.', ' '.join(body.split())
        status = re.search(r'(?<![*\w])\*([^*]+?)\*(?![*\w])', flat) or re.search(r'Status: ([^(]+?)\s*(?:\(|$)', flat)
        lines.append(f'{n}. **{head}** *{status.group(1).strip().rstrip(".").capitalize()}.*' if status else f'{n}. **{head}**')
    return '\n'.join(lines)


def documents(root=ROOT):
    output = {}
    for name in ('docs/real-models.md', 'examples/replay_stored_run/README.md', 'results/LAYOUT.md'):
        output[name] = replace_section((root/name).read_text(), 'measurements', measured(root/'results'))
    readme = replace_section((root/'README.md').read_text(), 'size', readme_size(root))
    output['README.md'] = replace_section(readme, 'findings', readme_findings(root))
    path = 'docs/testing.md'
    output[path] = re.sub(r'Core size: \d+ lines', f'Core size: {core_size(root)} lines', (root/path).read_text())
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    stale = []
    for name, text in documents().items():
        if args.check:
            if (ROOT/name).read_text() != text:
                stale.append(name)
        else:
            (ROOT/name).write_text(text)
    if stale:
        print('Stale documentation: ' + ', '.join(stale))
    return bool(stale)


if __name__ == '__main__':
    raise SystemExit(main())
