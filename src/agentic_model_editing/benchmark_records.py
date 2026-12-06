"""Render searchable-run records without filtering losses; next read benchmarks/table.md."""
import json
from pathlib import Path
from .display import number, policy_summary
from .records import require_portable


def cell(value):
    """Keep each Markdown value on one line with literal table separators escaped."""
    return str(value).replace('|', '&#124;').replace('\n', ' ')


def arm_text(row, name):
    """Show score and item count, including absent-control reasons."""
    arm = row['edited'] if name == 'edit' else row['controls'].get(name)
    if not arm or 'scores' not in arm:
        return 'missing: ' + (arm or {}).get('reason', 'not measured')
    return number(arm['mean']) + ' (n=' + str(len(arm['scores'])) + ')'


def comparison_text(value):
    """Keep paired uncertainty or the reason it is unavailable in the cell."""
    if value.get('difference') is None or value.get('interval') is None:
        return 'unavailable: ' + value.get('reason', 'not measured')
    return number(value['difference'], signed=True) + ' [' + ', '.join(number(x, signed=True) for x in value['interval']) + ']'


# Summaries published before component versions were kept in them. The key is the record's own code_version
# (a hash of the package source that ran); that source registered the versions named here.
VERSIONS_OF_UNVERSIONED_CODE = {
    '89cdb478a2c73cd771a65aad11e14643d7916210a3a26553bbc3ea4d0a471329': {'grid.openings': '1-A'},
}


def component_versions(record):
    """Name and version of the problem, controller, referee, backend and every tool the run exercised."""
    components = record.get('components') or {}
    used = set(record.get('components_exercised', []))
    found = {c['name']: c['version'] for kind in ('problem', 'controller', 'referee', 'backend')
             for c in [components.get(kind) or {}] if 'version' in c}
    found.update({c['name']: c['version'] for c in components.get('tools', []) if c['name'] in used})
    return found


def controller_text(row):
    """The controller with the version that produced the row; a row from an earlier version says so."""
    label = row['benchmark']['controller']
    config = row.get('config', {}).get('controller')
    name = config.get('name') if isinstance(config, dict) else config or label
    versions = row.get('component_versions') or VERSIONS_OF_UNVERSIONED_CODE.get(row.get('code_version'), {})
    if name not in versions:
        return label + ' (version not recorded)'
    try:
        from .registry import get
        current = get(name, 'controller').version
    except (KeyError, ValueError):
        current = None
    earlier = current is not None and current != versions[name]
    return label + ' ' + versions[name] + (f' (an earlier version; the current one is {current})' if earlier else '')


POLICY_CELL = 200      # characters; a longer committed policy is summarised, and the record keeps all of it
LEAF_TEXT = 40


def policy_cell(policy, limit=POLICY_CELL):
    """The committed policy on one line of at most `limit` characters: in full when it fits, else its shape.

    A routed policy that does not fit becomes its tests (the read-out tools) and its distinct leaves, each leaf
    cut to LEAF_TEXT characters, for example `route: 3 tests (text.bow_score) → 2 leaves: reply.prefix(text="Keep…"); []`."""
    text = policy_summary(policy)
    if len(text) <= limit or not isinstance(policy, dict):
        return text if len(text) <= limit else text[:limit - 1] + '…'
    tests, leaves = [], []
    def walk(node):
        if not isinstance(node, dict):
            leaf = policy_summary(node)
            leaves.append(leaf if len(leaf) <= LEAF_TEXT else leaf[:LEAF_TEXT - 1] + '…')
            return
        route = node['route']
        tests.append(route['score']['tool'])
        for branch in ('above', 'below', 'missing'):
            if isinstance(route.get(branch), (list, dict)):
                walk(route[branch])
            elif branch == 'missing' and route.get(branch) == 'abstain':
                leaves.append('abstain')
    walk(policy)
    distinct = list(dict.fromkeys(leaves))
    text = (f'route: {len(tests)} test{"s" * (len(tests) != 1)} ({", ".join(sorted(set(tests)))}) → '
            f'{len(distinct)} leaves: ' + '; '.join(distinct))
    return text if len(text) <= limit else text[:limit - 1] + '…'


def policy_tools(policy):
    """Every tool name in a committed policy, `route` included when it routes."""
    names = set()
    def walk(value):
        if isinstance(value, dict):
            if 'tool' in value:
                names.add(value['tool'])
            if 'route' in value:
                names.add('route')
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
    walk(policy)
    return names


def framework_text(row):
    """The framework version the row was measured with, or the code hash when the summary predates that field."""
    if row.get('framework_version'):
        return row['framework_version']
    return 'not recorded (code ' + str(row.get('code_version', 'unknown'))[:12] + ')'


def record_row(row, component=None):
    """One row per model, problem, controller and seed, including failures.

    With a component (a tool or `route`) the row also says whether the committed policy holds it."""
    label = row['model_name'] + (' (synthetic)' if row['benchmark'].get('evidence') == 'synthetic' else '')
    prefix = [label, row['benchmark']['problem'], controller_text(row), row['config']['seed']]
    if row.get('error'):
        values = prefix + ['not committed'] + (['no'] if component else []) + ['not measured']*7
        values += ['no: ' + row['error'], 'unknown; inspect run receipts']
    else:
        verdict = row['verdict']
        values = prefix + [policy_cell(row['policy'])]
        if component:
            values.append('yes' if component in policy_tools(row['policy']) else 'no')
        values += [arm_text(row, name) for name in ('edit','unedited','placebo','best_prompt')]
        values += [comparison_text(verdict['comparisons'][name]) for name in ('unedited','placebo','best_prompt')]
        values += [('yes' if verdict['claim'] else 'no') + ': ' + ('; '.join(verdict['claim_refused']) or 'all paired controls passed'),
                   str(row['passes']['controller']) + ' search + ' + str(row['passes']['referee']) + ' referee']
    values.append(framework_text(row))
    return ' | '.join(cell(value) for value in values)


EXERCISED = ('A row is listed because its search exercised this component, that is, called it at least once (as a read, '
             'a fitted read-out or a step of a candidate it scored on the development questions)')
IN_POLICY = (', whether or not the committed policy holds it, which the column "in the committed policy" says; the '
             'scores are those of the whole committed policy.')


def render(directory, component=None):
    """Generate a table from every benchmark record, optionally for one component.

    For a tool or `route` the table gets the column "in the committed policy" and a sentence saying what
    "exercised" means; other components (controllers, referees, graders) are never a policy step."""
    from .registry import COMPONENTS, builtins
    builtins()
    step = component is not None and (component == 'route' or getattr(COMPONENTS.get(component), 'category', None) == 'tool')
    rows = []
    for path in sorted(Path(directory).glob('*.json')):
        row = json.loads(path.read_text())
        require_portable(row)
        if component is None or component in row.get('components_exercised', []):
            rows.append(record_row(row, component if step else None))
    if not rows:
        return 'No built-in search benchmark records are published' + (' for this component.' if component else '.') + '\n'
    headings = ['model','problem','controller and version','seed','committed policy'] + (['in the committed policy'] if step else [])
    headings += ['edit','unedited','placebo','best prompt',
                 'edit − unedited [95% interval]','edit − placebo [95% interval]','edit − best prompt [95% interval]',
                 'claim and reasons','passes used','framework version']
    table = '\n'.join([' | '.join(headings), ' | '.join(['---']*len(headings))] + rows) + '\n'
    if component is None:
        return table
    return EXERCISED + (IN_POLICY if step else '; the scores are those of the whole committed policy.') + '\n\n' + table


# The fields a published benchmark row needs; the full record (candidate tables, trajectories) stays in the run folder.
SUMMARY_KEYS = ('model_name', 'benchmark', 'config', 'policy', 'edited', 'controls', 'verdict', 'passes', 'error',
                'components_exercised', 'data_sha256', 'code_version', 'subject', 'trial', 'status', 'seed', 'budget',
                'all_baselines', 'framework_version')


def summary_record(record):
    """Keep what the benchmark table and a reader checking it need; arms keep ids, groups, cases and scores."""
    out = {k: record[k] for k in SUMMARY_KEYS if k in record}
    out['config'] = {k: v for k, v in record.get('config', {}).items() if k in ('seed', 'budget', 'controller', 'referee', 'limit')}
    def arm(a):
        return {k: a[k] for k in ('ids', 'groups', 'cases', 'scores', 'mean', 'reason') if k in a}
    if 'edited' in record:
        out['edited'] = arm(record['edited'])
    if 'controls' in record:
        out['controls'] = {name: arm(a) for name, a in record['controls'].items()}
    if 'policy' in out:
        out['policy'] = fingerprint_long_lists(out['policy'])
    if record.get('components'):
        out['component_versions'] = component_versions(record)
    framework = (record.get('library_versions') or {}).get('agentic-model-editing')
    if framework:                       # summaries written before 0.8.1 lack it; the table then shows code_version
        out['framework_version'] = framework
    out['summary_of'] = ('full record in the run folder; this file keeps the fields the benchmark table uses, with '
                         'fitted word lists and vectors replaced by their length and sha256')
    return out


def fingerprint_long_lists(value):
    """Replace fitted vocabularies and long vectors by length and hash: fitted words can come from private data."""
    import hashlib
    if isinstance(value, dict):
        return {k: fingerprint_long_lists(v) for k, v in value.items()}
    if isinstance(value, list) and len(value) > 8 and all(isinstance(v, (str, int, float)) for v in value):
        kind = 'words' if all(isinstance(v, str) for v in value) else 'vector'
        digest = hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:16]
        return f'{kind}[{len(value)}] sha256:{digest}'
    if isinstance(value, list):
        return [fingerprint_long_lists(v) for v in value]
    return value
