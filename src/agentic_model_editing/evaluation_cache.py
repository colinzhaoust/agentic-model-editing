"""Opt-in deterministic reply banks shared by every controller; next read session.py."""
import copy
import json
from dataclasses import asdict
from .subject import Reply, digest
from .stats import mean_score


def cached_evaluate(session, policy, split):
    """Pay for full-split leaf banks once; reassemble routes with no free inference."""
    from .session import route_assignments, _generate_leaves, problem_context
    subject, problem = session._subject, session._problem
    if problem.decoding.get('do_sample') or getattr(subject,'decoding',{}).get('do_sample'):
        raise ValueError('reuse requires deterministic generation (do_sample=False)')
    items = problem.items_by_split[split]
    prompts = [problem.render(i) for i in items]
    binding = digest(dict(items=[asdict(i) for i in items],prompts=prompts, tokens=problem.max_new_tokens,
                          decoding=problem.decoding,stop=problem.stop,baseline=session._baseline,
                          **({'chat_template':problem.chat_template} if problem.chat_template else {})))
    cache = session._evaluation_cache.setdefault((split,binding),dict(readings={},banks={}))
    with subject.edited(*problem_context(subject,problem)):
        leaves, readings = route_assignments(subject,policy,prompts,items,cache['readings'])
        for leaf in leaves:
            key = json.dumps(leaf,sort_keys=True)
            if key not in cache['banks']:
                cache['banks'][key] = _generate_leaves(subject,problem,[leaf]*len(items),prompts)
    replies = [cache['banks'][json.dumps(leaf,sort_keys=True)][i] for i,leaf in enumerate(leaves)]
    scores = [problem.grade(i,r) for i,r in zip(items,replies)]
    import math
    if any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1 for v in scores):
        raise ValueError('grade must be finite in [0, 1]')
    cases = [i.case for i in items]
    return dict(scores=scores,mean=mean_score(scores,cases,problem.score),cases=cases,
                ids=[i.id for i in items],groups=[i.group for i in items],replies=[asdict(r) for r in replies],
                leaves=copy.deepcopy(leaves),readouts=copy.deepcopy(readings))
