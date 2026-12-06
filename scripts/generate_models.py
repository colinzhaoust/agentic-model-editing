"""Generate model status by public name and snapshot hash; next read docs/models.md."""
import argparse
import json
from pathlib import Path


def identity(row):
    """Unknown revisions cannot establish equivalence between two observations."""
    return (row.get('model_name'), row.get('model_revision'))


# Doctor rows that belong to one edit tool: a failure there means that tool is unsupported on the model, not
# that the model does not run. Any other failed row (identity, fingerprints, costs, rendering) means it does not.
TOOL_ROWS = (('head', 'head.scale'), ('weight edit', 'weights.remove_direction'), ('add ', 'steer.add_direction'),
             ('project_out', 'steer.project_out'), ('scale_along', 'steer.scale_along'), ('clamp_along', 'steer.clamp_along'),
             ('relative short vector', 'steer.add_direction'), ('bias ', 'decode.bias_tokens'), ('system ', 'prompt.system'),
             ('prefix ', 'reply.prefix'))


def tool_of(name):
    """The edit tool a doctor row checks, or None for a row about the model itself."""
    return next((tool for prefix, tool in TOOL_ROWS if name == prefix.strip() or name.startswith(prefix)), None)


def model_status(row, verified):
    """known not to work, runs (with the edit tools that failed), or verified against a stored run."""
    failed = [c['name'] for c in row['checks'] if c['status'] == 'FAIL']
    if any(tool_of(name) is None for name in failed):
        return 'known not to work'
    status = 'verified against a stored run' if verified else 'runs'
    tools = sorted({tool_of(name) for name in failed})
    return status + ('; unsupported here: ' + ', '.join(tools) if tools else '')


def render(directory):
    """Promote only passing full parity for the same known model revision."""
    directory = Path(directory)
    root = directory.parent if directory.name == 'model_checks' else directory
    checks, verified = [], set()
    for path in sorted(root.rglob('*.json')):
        row = json.loads(path.read_text())
        if 'arms' in row and row.get('passed') and not row.get('trial'):
            if all(identity(row)):
                verified.add(identity(row))
        elif 'checks' in row and row.get('model_name'):
            checks.append(row)
    lines = ['# Model checks', '',
             'Generated from `results/model_checks/` and `results/replays/`. A replay alone is not a doctor check.', '',
             'model | revision | architecture | precision | check date | library versions | status | each check',
             '--- | --- | --- | --- | --- | --- | --- | ---']
    for row in checks:
        status = model_status(row, identity(row) in verified)
        measured = '; '.join(c['name'] + ': ' + c['status'] for c in row['checks'])
        libraries = ', '.join(k+'='+str(v) for k,v in sorted(row.get('library_versions',{}).items()))
        values = (row['model_name'],row.get('model_revision') or 'unknown',row.get('architecture','unknown'),
                  row.get('precision','unknown'),row.get('checked_at','unknown'),libraries,status,measured)
        lines.append(' | '.join(str(v).replace('|','\\|').replace('\n',' ') for v in values))
    if not checks:
        lines += ['', 'No doctor records have been published yet.']
    lines += ['', 'Warnings and informational hook counts are not failed checks. Verified status requires a passing full replay',
              'with the same `model_name` and known `model_revision`; matching names alone is insufficient.', '',
              '```console', '# tested', 'ame doctor --json', '```', '']
    return '\n'.join(lines)


def main():
    root=Path(__file__).resolve().parents[1]
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--records',type=Path,default=root/'results')
    parser.add_argument('--out',type=Path,default=root/'docs/models.md')
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    text=render(args.records)
    if args.check:
        if not args.out.exists() or args.out.read_text()!=text:
            print('Stale model table: '+args.out.name)
            return 1
    else:
        args.out.write_text(text)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
