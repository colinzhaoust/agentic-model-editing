"""Compare sealed runs against a scripted reference; next read docs/comparing-runs.md."""
import argparse
import json
import math
import sys
from pathlib import Path

# Works from an uninstalled source checkout as well as an installed package.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from agentic_model_editing.leaf_store import read_record
from agentic_model_editing.stats import mean_score, paired_interval


WHERE = dict(problem='components.problem.name',version='components.problem.version',data='data_sha256',
             model='subject.name',revision='subject.revision (the model revision)')


def bindings(record):
    """Require known problem, data, model, cap and seed before pairing outcomes."""
    try:
        problem,subject = record['components']['problem'],record['subject']
        bound = dict(problem=problem['name'],version=problem['version'],data=record['data_sha256'],
                     model=subject['name'],revision=subject['revision'],budget=record['budget'],
                     seed=record['seed'],score=record['score'])
    except (KeyError,TypeError) as exc:
        raise ValueError('missing comparison binding: '+str(exc)) from exc
    unknown = [k for k in WHERE if bound[k] in (None,'','unknown','unavailable')]
    if unknown:
        raise ValueError('unknown comparison binding: '+', '.join(f'{WHERE[k]} is {json.dumps(bound[k])}' for k in unknown)+
                         '; a comparison needs it recorded in both runs, so rerun with a backend that records it '
                         '(the toy backend has a fixed revision; hf records the snapshot or its revision setting)')
    if type(bound['budget']) is not int or bound['budget']<0 or type(bound['seed']) is not int:
        raise ValueError('comparison requires an integer budget and seed')
    if bound['score'] not in ('mean','mean_over_cases'):
        raise ValueError('unknown scoring rule')
    return bound


def indexed(arm):
    """Validate an arm and index it by unique ids, independently of row order."""
    fields = ('ids','groups','cases','scores')
    if not isinstance(arm,dict) or any(not isinstance(arm.get(k),list) for k in fields):
        raise ValueError('arm needs ids, groups, cases and scores lists')
    if any(len(arm[k])!=len(arm['ids']) for k in fields) or not arm['ids']:
        raise ValueError('arm arrays must have equal nonzero lengths')
    if any(not isinstance(i,str) or not i for i in arm['ids']+arm['groups']):
        raise ValueError('item and group ids must be nonempty strings')
    if any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1 for v in arm['scores']):
        raise ValueError('scores must be finite in [0, 1]')
    if any(c is not None and not isinstance(c,str) for c in arm['cases']):
        raise ValueError('case labels must be strings or null')
    if len(set(arm['ids'])) != len(arm['ids']):
        raise ValueError('duplicate item ids')
    return {i:(g,c,s) for i,g,c,s in zip(*(arm[k] for k in fields))}


def status(record):
    """Invalidation takes precedence; incomplete runs never earn decision labels."""
    fingerprints = record.get('fingerprints', {})
    changed = fingerprints.get('before') != fingerprints.get('after')
    if changed or record.get('status')=='invalidated' or record.get('invalidated') or record.get('violations'):
        return 'invalidated'
    if record.get('status') not in ('confirmed','not_confirmed'):
        raise ValueError('unknown run status')
    return record['status'].replace('_',' ')


def case_means(rows):
    """Report observed accuracies per case, without filling missing cases with zero."""
    return {c:sum(s for _,case,s in rows if case==c)/sum(case==c for _,case,_ in rows)
            for c in sorted({c for _,c,_ in rows if c is not None})}


def protected_cases(record, cases, protect=None):
    """Choose the gate: --protect, else the problem's own declaration, else a case named C2, else none."""
    declared = record.get('components',{}).get('problem',{}).get('protected_cases') or []
    if protect:
        chosen,source = list(dict.fromkeys(protect)),'--protect'
    elif declared:
        chosen,source = list(declared),'declared by the problem'
    else:
        chosen,source = (['C2'],'the default for a problem with a case named C2') if 'C2' in cases else ([],'none')
    missing = [c for c in chosen if c not in cases]
    if missing:
        raise ValueError(f"protected case {', '.join(missing)} ({source}) has no items in this run; its cases: "+
                         (', '.join(cases) or 'none'))
    return chosen,source


def compare(run, reference, protect=None):
    """Pair shared confirm items, resample whole groups 2,000 times and apply fixed rules."""
    bound = bindings(run)
    other = bindings(reference)
    mismatch = [k for k in bound if bound[k]!=other[k]]
    if mismatch:
        raise ValueError('incompatible runs: '+', '.join(mismatch))
    state,reference_state = status(run),status(reference)
    if reference.get('trial'):
        raise ValueError('reference must not be a trial run')
    if reference_state!='confirmed':
        raise ValueError('reference must be confirmed and valid')
    result = dict(status=state,passes=run.get('passes',{}),matches=False,beats=False,
                  bootstrap_draws=2000,seed=bound['seed'],difference=None,interval=None,
                  protected=[],protected_source=None,protected_held=None,C2_held=False,per_case={},n_shared=0,n_groups=0)
    if state!='confirmed':
        result['reason']='Only valid confirmed runs can satisfy decision rules.'
        return result
    a,b = indexed(run.get('edited')),indexed(reference.get('edited'))
    base = indexed(run.get('controls',{}).get('unedited'))
    ref_base = indexed(reference.get('controls',{}).get('unedited'))
    ids = sorted(set(a)&set(b))
    if not ids:
        raise ValueError('no shared confirmation items')
    if set(a)!=set(base) or set(b)!=set(ref_base):
        raise ValueError('unedited and edited arm ids differ')
    if any(a[i][:2]!=base[i][:2] for i in a) or any(b[i][:2]!=ref_base[i][:2] for i in b):
        raise ValueError('unedited and edited groups or cases differ')
    if any(a[i][:2]!=b[i][:2] for i in ids):
        raise ValueError('shared item groups or cases differ')
    cases,groups = [a[i][1] for i in ids],[a[i][0] for i in ids]
    av,bv = [a[i][2] for i in ids],[b[i][2] for i in ids]
    interval = paired_interval(av,bv,groups,seed=bound['seed'],samples=2000,cases=cases,mode=bound['score'])
    all_cases,unedited = case_means(list(a.values())),case_means(list(base.values()))
    chosen,source = protected_cases(run,all_cases,protect)
    held = all(all_cases[c]>=unedited[c] for c in chosen) if chosen else None
    result.update(difference=mean_score([x-y for x,y in zip(av,bv)],cases,bound['score']),interval=interval,
                  n_shared=len(ids),n_groups=len(set(groups)),per_case=all_cases,
                  unedited_per_case=unedited,shared_per_case=case_means([a[i] for i in ids]),
                  reference_per_case=case_means([b[i] for i in ids]),protected=chosen,protected_source=source,
                  protected_held=held,C2_held='C2' in all_cases and all_cases['C2']>=unedited['C2'],
                  matches=held is not False and interval[0]>-.02,beats=held is not False and interval[0]>0)
    if run.get('trial'):
        result.update(matches=False, beats=False, reason='Trial runs cannot satisfy decision rules.')
    return result


def gate(row):
    """Say, per protected case, whether the edited accuracy held against the run's own unedited arm."""
    if row['interval'] is None:
        return 'not checked'
    if not row['protected']:
        return 'no protected case'
    return ', '.join(f'{c}: held' if row['per_case'][c]>=row['unedited_per_case'][c] else
                     f"{c}: fell {row['unedited_per_case'][c]:.3f} to {row['per_case'][c]:.3f}" for c in row['protected'])


def markdown(rows):
    """Render decision labels and uncertainty, with all per-case scores and pass totals."""
    lines=['run | status | paired difference [95% interval] | protected cases | per-case accuracy | passes (search + referee) | matches | beats',
           '--- | --- | --- | --- | --- | --- | --- | ---']
    for row in rows:
        delta = ('unavailable' if row['interval'] is None else
                 f"{row['difference']:+.3f} [{row['interval'][0]:+.3f}, {row['interval'][1]:+.3f}]")
        cells=[row['run'],row['status'],delta,gate(row),
               ', '.join(f'{k}: {v:.3f}' for k,v in row['per_case'].items()),
               f"{row['passes'].get('controller','?')} + {row['passes'].get('referee','?')}",str(row['matches']),str(row['beats'])]
        lines.append(' | '.join(str(v).replace('|','&#124;').replace('\n',' ') for v in cells))
    for source in dict.fromkeys(row['protected_source'] for row in rows if row['protected_source']):
        cases = sorted({c for row in rows if row['protected_source']==source for c in row['protected']})
        lines += ['','no protected case: none given with --protect, none declared by the problem and no case named C2; '
                  'matches and beats use the paired interval alone' if source=='none' else
                  'protected: '+', '.join(cases)+' ('+source+'); matches and beats also need each to stay at or above the run\'s unedited accuracy']
    return '\n'.join(lines)+'\n'


def label(path):
    """Name a run by its folder: every result file is called result.json."""
    path=Path(path)
    return path.resolve().name if path.is_dir() else path.resolve().parent.name if path.name=='result.json' else path.name


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results',nargs='+',help='run folders or their result.json files')
    parser.add_argument('--reference',required=True,help='the scripted run to compare against')
    parser.add_argument('--protect',action='append',default=[],metavar='CASE',
                        help='a case whose accuracy must not fall below the run\'s unedited arm (repeatable); '
                             'default: the cases the problem declares, else a case named C2, else no gate')
    parser.add_argument('--out',default='.',help='folder for comparison.json and comparison.md')
    args=parser.parse_args(argv)
    def read(path):
        return read_record(path)      # per-item leaves, from a record of any schema version
    names=[label(path) for path in args.results]
    names=[name if names.count(name)==1 else Path(path).as_posix() for name,path in zip(names,args.results)]
    try:
        current=label(args.reference)
        reference=read(args.reference)
        bound=bindings(reference)
        rows=[]
        for current,path in zip(names,args.results):
            rows.append(dict(compare(read(path),reference,args.protect),run=current))
    except (ValueError,OSError) as exc:
        # A refused comparison is a normal error (exit 1); exit 2 stays for command-line mistakes.
        print(f'error: {current}: {exc}',file=sys.stderr)
        return 1
    gates='every protected case at or above the run\'s unedited accuracy (none protected: no gate)'
    output=dict(reference=label(args.reference),bindings=bound,rows=rows,
                rules={'matches':'paired lower bound > -0.02 and '+gates,
                       'beats':'paired lower bound > 0 and '+gates},bootstrap_draws=2000)
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    (out/'comparison.json').write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')
    table=markdown(rows)
    (out/'comparison.md').write_text(table)
    print(table,end='')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
