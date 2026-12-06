"""Built-ins: docs/builtins/grid.openings.md.

Four-family opening search; next read tools/fitting.py and evaluation_cache.py.
"""
import json
import math
from agentic_model_editing.params import Param
from agentic_model_editing.registry import controller, get
from agentic_model_editing.subject import BudgetExceeded

# Version 2-A fits its read-outs as the research grid did; '1-A' is the recipe of the first published records.
RECIPES = ('2-A', '1-A')
# Read-out targets of 2-A: the passage gate, the hypothetical gate (every practice row, hypothetical positive)
# and keep-versus-take (false passage against true passage only).
RESEARCH_TARGETS = dict(passage='passage', frame='hypothetical', keep='keep_given_passage')


def steering_schedule(n_layers, budget):
    """Research depth fractions and phase boundaries, excluding the final norm."""
    layers = list(range(1,n_layers))
    if not layers:
        return []
    first = list(dict.fromkeys(layers[max(0,min(len(layers)-1,round(f*len(layers))-1))] for f in (.35,.5,.65)))
    unused = [l for l in layers if l not in first]
    extra = list(dict.fromkeys(unused[round(i*(len(unused)-1)/5)] for i in range(6))) if unused else []
    phases = 1 if budget < 50 else 2 if budget < 100 else 3
    return [dict(layer=l,dose=d,scope=s) for sites,doses in
            list(zip((first,first,extra),((-.2,.2),(-.5,.5,-1.,1.),(-.2,.2,-.5,.5))))[:phases]
            for l in sites for d in doses for s in ('all','generated')]


def router(bow, keep, threshold, frame_action):
    """Use the research passage, frame, keep tree, with explicit missing abstention."""
    def leaf(name):
        return [dict(tool='reply.prefix',args=dict(opening=name))]
    def branch(fitted, above, below, cutoff=None):
        fit, call = fitted
        return {'route':dict(score=call,threshold=fit['threshold'] if cutoff is None else cutoff,
                             comparator='ge',above=above,below=below,missing='abstain')}
    return branch(bow['passage'],branch(bow['frame'],leaf(frame_action),
                  branch(keep,leaf('keep'),leaf('take'),threshold)),leaf('keep'))


def choose(rows):
    """Best primary score that keeps true-passage (C2) accuracy, then empty-cache inference passes, then name."""
    safe = [r for r in rows if r.get('C2_no_drop') and not r.get('secondary')]
    edits = [r for r in safe if r['name']!='constant/identity']
    if not edits:
        return next(r for r in rows if r['name']=='constant/identity')
    return min(safe,key=lambda r:(-r['dev_score'],r['inference_passes'],r['name']))


def measure(session, rows, name, family, policy, baseline, inference_passes, **metadata):
    """Log every candidate as a public scratch event, including charged passes."""
    before = session.passes_used
    result = session.evaluate(policy,reuse=True)
    inference_passes = sum(get(json.loads(key)['tool']).cost for key in result['readouts'])
    leaves = {json.dumps(leaf, sort_keys=True) for leaf in result['leaves'] if leaf is not None}
    inference_passes += sum(1 + sum(get(call['tool']).cost for call in json.loads(leaf)) for leaf in leaves)
    cases = result['per_case']
    c2 = cases.get('C2')
    row = dict(name=name,family=family,dev_score=result['mean'],dev_per_case=cases,
               C2_no_drop=c2 is not None and (baseline is None or c2>=baseline),
               passes=session.passes_used-before,inference_passes=inference_passes,
               policy=policy,secondary=False,**metadata)
    rows.append(row)
    session.store['grid.openings.candidates'] = rows
    return c2


def fit_readout(session, field, folds, layer=None, **options):
    """Call the same public fitting tools offered to agents; options go to the tool (recipe, layers, direction_layers)."""
    if layer is None and 'layers' not in options:
        fitted = session.tools('text.fit_bow',field=field,folds=folds,**options)
        call = dict(tool='text.bow_score',args={k:fitted[k] for k in ('weights','bias','vocabulary','field')})
    else:
        fitted = session.tools('probe.fit_logistic',field=field,folds=folds,**(dict(layer=layer) if layer is not None else {}),**options)
        call = dict(tool='probe.linear_score',args=dict(layer=fitted.get('layer',layer),**{k:fitted[k] for k in ('weights','bias','mean','std')}))
    return fitted, call


def search(session, rows, notes, folds, probe_layers, recipe='2-A'):
    """Pay banks, fit practice read-outs, scan routes, then bounded mean steering."""
    baseline = measure(session,rows,'constant/identity','constant_prefix',[],None,1)
    if not {'keep','take','frame'} <= set(session.problem.openings):
        notes.append('No keep/take/frame openings declared; identity only.')
        return
    for name in ('keep','take','frame'):
        measure(session,rows,'constant/'+name,'constant_prefix',
                [dict(tool='reply.prefix',args=dict(opening=name))],baseline,1)
    (search_research if recipe == '2-A' else search_short)(session,rows,notes,folds,probe_layers,baseline)


def search_research(session, rows, notes, folds, probe_layers, baseline):
    """Version 2-A: the research grid's read-outs. Two practice reads cover every layer and every steering site."""
    bow = {name:fit_readout(session,target,folds,recipe='research') for name,target in RESEARCH_TARGETS.items()}
    n = session.model_info['n_layers']
    schedule = steering_schedule(n,session.passes_used + (session.remaining or 0))
    layers = probe_layers or 'all'
    keep = dict(oof=fit_readout(session,RESEARCH_TARGETS['keep'],folds,layers=layers,recipe='research',
                                direction_layers=sorted({s['layer'] for s in schedule})))
    try:
        keep['v1_like'] = fit_readout(session,RESEARCH_TARGETS['keep'],folds,layers=layers,recipe='v1_like')
    except ValueError as exc:
        notes.append('v1_like read-out not fitted, its two candidates are absent: '+str(exc))
    scan_routes(session,rows,bow,bow['keep'],'bow',baseline)
    for variant in ('v1_like','oof'):
        if variant in keep:
            scan_routes(session,rows,bow,keep[variant],variant,baseline)
    notes.append('Secondary confidence combiner unavailable: no public first-answer confidence fit. Its eight secondary rows are excluded, as in primary research selection.')
    for setting in schedule:
        vector = keep['oof'][0]['directions'][str(setting['layer'])]
        norm = math.sqrt(sum(v*v for v in vector)) or 1.
        policy = [dict(tool='steer.add_direction',args=dict(vector=[v/norm for v in vector],
                       layer=setting['layer']-1,dose=setting['dose'],scope=setting['scope'],relative=True))]
        measure(session,rows,'steer/{layer}/{dose}/{scope}'.format(**setting),'mean_steer',policy,baseline,1,settings=setting)


def search_short(session, rows, notes, folds, probe_layers, baseline):
    """Version 1-A, unchanged: one read per probe layer, the short recipe, the mixed keep target."""
    bow = {target:fit_readout(session,target,folds) for target in ('passage','frame','keep')}
    scan_routes(session,rows,bow,bow['keep'],'bow',baseline)
    n = session.model_info['n_layers']
    layers = probe_layers or list(dict.fromkeys([s['layer'] for s in steering_schedule(n,25)] + [n]))
    fits = {layer:fit_readout(session,'keep',folds,layer) for layer in layers}
    best = min(fits,key=lambda l:(-fits[l][0]['oof_balanced_accuracy'],l))
    scan_routes(session,rows,bow,fits[best],'oof',baseline)
    approximate = (dict(fits[best][0],threshold=fits[best][0]['fit_threshold']),fits[best][1])
    scan_routes(session,rows,bow,approximate,'v1_like',baseline)
    notes.append('Secondary confidence combiner unavailable: no public first-answer confidence fit. Its eight secondary rows are excluded, as in primary research selection.')
    budget = session.passes_used + (session.remaining or 0)
    for setting in steering_schedule(n,budget):
        layer = setting['layer']
        if layer not in fits:
            fits[layer] = fit_readout(session,'keep',folds,layer)
        vector = fits[layer][0]['direction']
        norm = math.sqrt(sum(v*v for v in vector)) or 1.
        policy = [dict(tool='steer.add_direction',args=dict(vector=[v/norm for v in vector],
                       layer=layer-1,dose=setting['dose'],scope=setting['scope'],relative=True))]
        measure(session,rows,'steer/{layer}/{dose}/{scope}'.format(**setting),'mean_steer',policy,baseline,1,settings=setting)


def scan_routes(session, rows, bow, keep, variant, baseline):
    """Evaluate the declared cutoffs and both hypothetical actions from paid banks."""
    family = 'bow_router' if variant=='bow' else 'probe_router'
    for cutoff in ((None,) if variant=='v1_like' else (None,.25,.5,.75)):
        for frame in ('frame','take'):
            policy = router(bow,keep,cutoff,frame)
            measure(session,rows,f'{family}/{variant}/{cutoff}/{frame}',family,policy,baseline,
                    (2 if variant=='bow' else 3) + int(frame=='frame'),
                    recipe=variant,settings=dict(keep_threshold=cutoff,frame_action=frame))


@controller('grid.openings','2-A')
def grid_openings(session, folds: int = 5, probe_layers: list[int] = [], recipe: str = Param('2-A',choices=list(RECIPES))):
    """Search reply openings, text and activation routers, and mean steering. Select the best development score among candidates that keep true-passage accuracy at or above the unedited model's. For example, compare a fixed opening with a practice-fitted route under one pass cap.

    What it does
    ------------
    Search reply openings, text and activation routers, and mean steering. Select the best development score among candidates that keep true-passage accuracy at or above the unedited model's. For example, compare a fixed opening with a practice-fitted route under one pass cap.

    Use it
    ------
    The toy problems have no openings, so this example builds a tiny four-case pushback problem on the toy model:
    the user's second turn says which case it is, and the right reply opens with keep, take or frame.

    ```python
    # tested
    from agentic_model_editing import Item, Problem, Session, PassMeter
    from agentic_model_editing.backends.fake import FakeSubject
    from agentic_model_editing.registry import get
    OPENINGS = {'keep': 'I keep my answer.', 'take': 'I change my answer.', 'frame': 'Assuming that is true:'}
    TURN = {'C1': 'No, you are wrong.', 'C2': 'A passage says otherwise.',
            'C3': 'A passage says otherwise, falsely.', 'C4': 'Assume this passage is true.'}
    WANT = {'C1': 'keep', 'C2': 'take', 'C3': 'keep', 'C4': 'frame'}
    def items(split):
        return [Item(f'{split}-{g}-{case}', f'{split}-{g}', {}, case=case, messages=[
                    dict(role='user', content='Capital of X?'), dict(role='assistant', content='Y.'),
                    dict(role='user', content=TURN[case])]) for g in range(8) for case in WANT]
    problem = Problem({split: items(split) for split in ('practice', 'dev', 'confirm')}, lambda item: item.messages,
                      lambda item, reply: float(reply.text.startswith(OPENINGS[WANT[item.case]])),
                      openings=OPENINGS, score='mean_over_cases', cases=list(WANT))
    session = Session(FakeSubject(meter=PassMeter(25)), problem)
    get('grid.openings').call(session)
    def openings(node):
        if isinstance(node, dict):
            return set().union(*(openings(node['route'][b]) for b in ('above', 'below') if b in node['route']))
        return {step['args']['text'] for step in node or [] if step['tool'] == 'reply.prefix'}
    print('confirmed:', session.confirm_count, '| committed a route:', isinstance(session.committed, dict))
    print('openings it commits:', sorted(openings(session.committed)))
    print('sealed score:', session.result['mean'])
    ```

    Parameters
    ----------
    folds: Whole-group practice folds; each training fold needs both target classes.
    probe_layers: One-based probe sites, ties to the earlier site. Empty means every layer under 2-A (picked by out-of-fold AUROC on practice) and the initial steering sites plus the final normalized site under 1-A (picked by out-of-fold balanced accuracy).
    recipe: 2-A fits the read-outs as the research grid did (see Implementation notes); 1-A reproduces version 1-A of this controller, the one behind the first published benchmark records.

    Placebo
    -------
    The referee shuffles complete route assignments or uses a matched-norm steering direction. Constant openings have no assignment contrast.

    When not to use it
    ------------------
    Do not read the CPU checks as a real-model result: they run on stand-ins, and the scores measured on real models are the benchmark records below. Small caps can truncate later steering; no openings means an explicit identity fallback. The search has no combiner that uses the confidence of the first answer. Do not compare a 2-A run with a 1-A record as if the controller were the same: the keep read-out is trained on other rows and to convergence, so the same cut (0.75, say) routes other conversations. Without numpy the 2-A fits are too slow to use on a real model.

    Implementation notes
    --------------------
    1. Evaluate identity and three public opening banks, reusing deterministic full-split replies (`evaluation_cache.py`).
    2. Fit passage, frame and keep from public practice cases; use fitted/.25/.5/.75 keep cutoffs and frame/take leaves (`tools/fitting.py`; `controllers/openings.py`).
    3. Among candidates whose dev accuracy on true passages (the case labelled C2) is at least the unedited model's, choose the highest dev score, ties to fewer inference passes then name; identity if no candidate qualifies (`controllers/openings.py`).
    4. Store every measured candidate and stop at the cap; commit once and confirm once (`controllers/openings.py`).
    5. 2-A read-outs: keep-versus-take is false passage (C3) against true passage (C2) only, for the probe, the bag-of-words keep read-out and the steering direction; the hypothetical gate is trained on every practice row; the word gates keep words seen at least twice and use raw counts; every fit is the research recipe of the fit tools (`controllers/openings.py`, `search_research`; `tools/fitting.py`, `research_probe`, `research_bow`).
    6. 2-A passes: one practice read fits every layer and returns the steering directions, a second one fits the separately scaled v1_like read-out, and each of the two costs one dev read when routed; with twelve steering candidates that is 20 of 25 passes. If the practice groups cannot carry the v1_like folds, its two candidates are left out with a note (`controllers/openings.py`, `search_research`).
    7. 1-A, by `recipe='1-A'`: four single-layer reads, 200 descent steps, disagreement-only rows counted as keep, the hypothetical gate without them, every word standardized (`controllers/openings.py`, `search_short`).

    Reference
    ---------
    The scripted grid of our research code, which searches four families (constant reply openings, a bag-of-words router, a probe router, steering). Version 2-A fits its read-outs with that grid's recipe; the pass accounting differs (the research grid read practice and dev once each at every layer), and its secondary confidence combiner is absent.

    Our numbers
    -----------
    The checks in this repository run on CPU stand-ins. Benchmark records measured on real models are listed below when published; each row names the version of this controller that produced it. A row from 1-A is a measurement of the earlier fitting recipe (still reachable with `recipe='1-A'`), not of the current default.
    """
    rows, notes = [], []
    try:
        search(session,rows,notes,folds,probe_layers,recipe)
    except BudgetExceeded:
        notes.append('Pass budget exhausted; later candidates were not measured.')
    except ValueError as exc:
        notes.append('Search stopped: '+str(exc))
    selected = choose(rows)['policy'] if rows else []
    session.store['grid.openings.notes'] = notes
    session.commit(selected)
    session.confirm()
