"""Validate and publish a private-path-free check or replay; next read results/LAYOUT.md."""
import argparse
import copy
import json
import math
from pathlib import Path
import re
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from agentic_model_editing.records import require_portable
from agentic_model_editing.checkpoint import atomic_json

IDENTITY = ('model_name', 'model_revision', 'architecture', 'precision')


def publishable(record):
    """Validate before scrubbing: an input path leak must never be silently accepted."""
    require_portable(record)
    for field in IDENTITY:
        if field not in record or (field != 'model_revision' and not isinstance(record[field], str)):
            raise ValueError('missing or invalid ' + field)
    if not record['model_name'] or record['model_name'] in ('.','..'):
        raise ValueError('model_name must identify a model')
    if record['model_revision'] is not None and not isinstance(record['model_revision'], str):
        raise ValueError('model_revision must be a string or null')
    if 'checks' in record:
        return doctor_record(record), 'model_checks'
    if 'arms' in record:
        return replay_record(record), 'replays'
    raise ValueError('expected a doctor or parity record')


def doctor_record(record):
    """Keep measured checks and library metadata, excluding plugin diagnostics."""
    if not isinstance(record['checks'], list) or not record['checks']:
        raise ValueError('doctor needs measured checks')
    for check in record['checks']:
        if not isinstance(check, dict) or not {'name','status','value'} <= set(check):
            raise ValueError('invalid doctor check')
        if check['status'] not in ('PASS','FAIL','WARN','SKIP','INFO'):
            raise ValueError('invalid check status')
    return {key: copy.deepcopy(record[key]) for key in
            (*IDENTITY, 'checks', 'checked_at', 'library_versions', 'version') if key in record}


def replay_record(record):
    """Allow only aggregate parity fields and differing ids; never copy reply text."""
    if type(record.get('passed')) is not bool or type(record.get('trial')) is not bool:
        raise ValueError('parity needs passed and trial booleans')
    validate_replay_settings(record)
    arms = {}
    for name in ('unedited','frozen'):
        arm = record['arms'].get(name, {})
        if type(arm.get('n')) is not int or arm['n'] < 1:
            raise ValueError('parity needs nonempty arms')
        for key in ('identical_text','identical_credit'):
            if type(arm.get(key)) is not int or not 0 <= arm[key] <= arm['n']:
                raise ValueError('invalid ' + key)
        for key in ('framework_score','stored_score','agreement'):
            if type(arm.get(key)) not in (int,float) or not 0 <= arm[key] <= 1:
                raise ValueError('invalid ' + key)
        if abs(arm['agreement'] - arm['identical_credit']/arm['n']) > 1e-12:
            raise ValueError('agreement disagrees with counts')
        arms[name] = {key: arm[key] for key in ('n','identical_text','identical_credit','agreement','framework_score','stored_score')}
        ids = arm.get('differing_ids', [row['id'] for row in arm.get('differences', [])])
        if not isinstance(ids, list) or any(not isinstance(i, str) for i in ids) or len(set(ids)) != len(ids):
            raise ValueError('differing_ids must be unique strings')
        arms[name]['differing_ids'] = ids
    if arms['unedited']['n'] != arms['frozen']['n']:
        raise ValueError('arms must have equal counts')
    accepted = all(a['agreement'] >= .99 and abs(a['framework_score']-a['stored_score']) <= .01 for a in arms.values())
    if record['passed'] != accepted:
        raise ValueError('passed disagrees with acceptance rule')
    expected = arms['frozen']['framework_score'] - arms['unedited']['framework_score']
    if abs(record['paired_difference']['difference'] - expected) > 1e-12:
        raise ValueError('paired difference disagrees with scores')
    keep = (*IDENTITY,'passed','trial','paired_difference','generation_settings','referee_scores',
            'library_versions','verification_passes','components_exercised','provenance','checked_at')
    result = {key: copy.deepcopy(record[key]) for key in keep if key in record}
    result['arms'] = arms
    for key, fields in (('routes',('identical','actual_counts','stored_counts')),
                        ('readouts',('max_absolute_difference','compared','unavailable','scope'))):
        result[key] = {k: copy.deepcopy(v) for k,v in record.get(key,{}).items() if k in fields}
    # The prompt and per-conversation routes are intentionally outside the schema.
    return result


def validate_replay_settings(record):
    """Require reproducible settings and a finite, ordered paired interval."""
    comparison = record.get('paired_difference', {})
    difference, interval = comparison.get('difference'), comparison.get('interval')
    def number(value):
        return type(value) in (int, float) and math.isfinite(value) and -1 <= value <= 1
    if not number(difference) or not isinstance(interval, list) or len(interval) != 2:
        raise ValueError('paired difference needs a number and two interval endpoints')
    if not all(number(v) for v in interval) or interval[0] > interval[1]:
        raise ValueError('invalid paired interval')
    for name in ('generation_settings', 'library_versions'):
        if not isinstance(record.get(name), dict):
            raise ValueError('missing ' + name)
    names = record.get('components_exercised')
    if not isinstance(names, list) or any(not isinstance(v, str) for v in names):
        raise ValueError('components_exercised must list component names')


def add_record(path, directory=ROOT/'results', name=None):
    """Copy a validated summary; reject a collision with a different observation."""
    record, kind = publishable(json.loads(Path(path).read_text()))
    stem = record['model_name'] if kind == 'model_checks' else name or Path(path).stem
    parts = stem.split('/') if kind == 'model_checks' else [stem]
    if any(not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*', part) for part in parts):
        raise ValueError('record name must contain safe path components')
    destination = Path(directory)/kind/('/'.join(parts)+'.json')
    if destination.exists() and json.loads(destination.read_text()) != record:
        raise ValueError('a different record already exists; choose a new replay name or archive the old check')
    destination.parent.mkdir(parents=True, exist_ok=True)
    atomic_json(destination, record)
    return destination


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file',type=Path)
    parser.add_argument('--results',type=Path,default=ROOT/'results')
    parser.add_argument('--name',help='unique replay name; defaults to the input file stem')
    args=parser.parse_args(argv)
    try:
        path=add_record(args.file,args.results,args.name)
        print(path.relative_to(args.results).as_posix())
    except (ValueError,KeyError,TypeError) as exc:
        parser.exit(1,'record refused: '+str(exc)+'\n')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
