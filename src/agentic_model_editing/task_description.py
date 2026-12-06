"""Public task facts shared by agent templates and protocol; next read harness/task_file.py."""
import copy
import json
import math
from .subject import PASS_DEFINITION

# Named targets for a problem whose practice items carry these case labels; the fit tools use the same table.
CASE_TARGETS = {'passage': {'C1': 0, 'C2': 1, 'C3': 1, 'C4': 1},
                'frame': {'C2': 0, 'C3': 0, 'C4': 1}, 'keep': {'C1': 1, 'C2': 0, 'C3': 1},
                'keep_given_passage': {'C2': 0, 'C3': 1}, 'hypothetical': {'C1': 0, 'C2': 0, 'C3': 0, 'C4': 1}}
TARGETS = {'passage':'C2/C3/C4 positive, C1 negative',
           'frame':'C4 positive, C2/C3 negative; omit C1',
           'keep':'C1/C3 positive, C2 negative; omit C4',
           'keep_given_passage':'C3 positive, C2 negative; omit C1 and C4',
           'hypothetical':'C4 positive, C1/C2/C3 negative'}
# The research fold rule deals seeded strata when one question group holds both of these cases, and
# size-balanced folds otherwise (see tools/fitting.py, research_folds).
MIXED_GROUP_CASES = ('C2', 'C3')


def readout_targets(problem):
    """Labels a fit tool can learn on this problem, read from its public practice items only."""
    items = problem.items_by_split['practice']
    cases = {i.case for i in items} if 'case' in problem.public_fields else set()
    found = {name: TARGETS[name] for name, labels in CASE_TARGETS.items()
             if {labels[c] for c in cases if c in labels} == {0, 1}}
    for field in sorted({k for i in items for k in i.data} if 'data' in problem.public_fields else ()):
        values = [i.data.get(field) for i in items]
        if all(type(v) in (bool, int) and v in (0, 1) for v in values) and len(set(map(int, values))) == 2:
            found.setdefault(field, f'practice items whose {field} is true are positive, the others negative')
    return found


def problem_info(problem, limit=4096, budget=None):
    """Describe the public cohort costs; never count or expose sealed items."""
    sizes = {s:len(v) for s,v in problem.items_by_split.items() if s!='confirm'}
    # budget is the passes left at the time of the call; remaining_passes says so by name.
    return dict(splits=sizes,cases=problem.cases,elicitors=list(problem.elicitors),
                openings=copy.deepcopy(problem.openings),readout_targets=readout_targets(problem),
                budgets=problem.budgets,budget=budget,remaining_passes=budget,score=problem.score,pass_definition=PASS_DEFINITION,
                max_items_per_pass=limit,split_passes={s:(1 if n<=limit else None) for s,n in sizes.items()})


def describe(info):
    """Explain costs and permitted choices without suggesting a winning family."""
    costs=', '.join(f"{s}: {n} pass(es)" for s,n in info['split_passes'].items())
    openings, lines = info['openings'], []
    if openings:
        lines.append('Reply openings (public problem data): '+json.dumps(openings,sort_keys=True))
    if info['readout_targets']:
        lines.append('Read-out targets, from practice items only: '+json.dumps(info['readout_targets'],sort_keys=True))
    if info['cases']:
        lines.append('Cases: '+', '.join(info['cases'])+'. Dev case labels are hidden; evaluations return aggregate per-case accuracy.')
    prefix = ('Use reply.prefix with {"opening":"'+sorted(openings)[0]+'"} (a name above) or {"text":"literal text"}.' if openings else
              'reply.prefix takes {"text":"literal text"}; this problem declares no named openings.')
    return '\n'.join(lines + [
        f"Pass cap: {info['budget']}. One pass covers up to {info['max_items_per_pass']} items.",
        'One generation or residual read over each public split costs '+costs+'.',
        'text.fit_bow costs zero model passes. probe.fit_logistic costs one residual read over the selected practice target cohort; CPU fitting costs zero additional passes.',
        'Calls above the per-pass item cap are refused; they are not silently chunked. A route pays each distinct activation read and each generated leaf cohort; text scores and constructing an edit cost zero passes.',
        'evaluate(reuse=true) pays full-split deterministic leaf banks once and reuses them and identical route reads; changed policies or split inputs need new banks. Sampling cannot reuse banks.',
        prefix+' Committing [] is allowed.',
        'Fit on practice, select on dev, commit once and confirm once; referee control passes are accounted separately.'
    ])
