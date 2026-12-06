"""Built-ins: docs/builtins/probe.fit_logistic.md, docs/builtins/text.fit_bow.md.

Deterministic practice-only classifiers; next read tools/fit_math.py for the arithmetic, then tools/readouts.py.
"""
import math
import random
import re
import typing
from collections import Counter
from ..registry import tool
from ..params import Param
from ..chat import text_field
from .readouts import sigmoid
from . import fit_math

RECIPES = ('short', 'research', 'v1_like')
# The research settings of the descent: enough steps to leave the start, a stopping test, the class prior as start.
RESEARCH_SOLVER = dict(iterations=3000, tolerance=1e-10, start='log_odds')


def train(rows, labels, l2=1., iterations=200, tolerance=None, start='zero', solver='python'):
    """Standardize training rows only and minimize mean logistic loss plus L2/n.

    The defaults (fixed steps, intercept from zero, list arithmetic) are the fit behind every stored toy
    number and run the loop below unchanged. A tolerance, start='log_odds' or another solver hands the
    standardized rows to fit_math.descend, whose result names the solver that ran.
    """
    n, width = len(rows), len(rows[0])
    mean = [sum(col)/n for col in zip(*rows)]
    std = [math.sqrt(sum((v-m)**2 for v in col)/n) or 1. for col,m in zip(zip(*rows),mean)]
    x = [[(v-m)/s for v,m,s in zip(row,mean,std)] for row in rows]
    if tolerance is not None or start != 'zero' or solver != 'python':
        found = fit_math.descend(x, labels, l2, iterations, tolerance, start, solver)
        return dict(found, mean=mean, std=std)
    weights, bias = [0.]*width, 0.
    rate = 1./(.25*(1+sum(sum(v*v for v in row) for row in x)/n)+l2/n)
    for _ in range(iterations):
        errors = [sigmoid(bias+sum(v*w for v,w in zip(row,weights)))-y for row,y in zip(x,labels)]
        weights = [w-rate*(sum(e*v for e,v in zip(errors,col))+l2*w)/n for w,col in zip(weights,zip(*x))]
        bias -= rate*sum(errors)/n
    return dict(weights=weights,bias=bias,mean=mean,std=std)


def predict(model, rows):
    """Score rows with the training mean, scale, weights and intercept."""
    return [sigmoid(model['bias']+sum((v-m)/s*w for v,m,s,w in
            zip(row,model['mean'],model['std'],model['weights']))) for row in rows]


def fold_ids(groups, labels, folds, seed):
    """Assign entire groups, stratified by majority label, with seeded tie order."""
    members = {}
    for i,group in enumerate(groups):
        members.setdefault(group,[]).append(i)
    if len(members) < folds:
        raise ValueError('folds exceed the number of practice groups')
    buckets = {0:[],1:[]}
    for group,indices in members.items():
        buckets[int(sum(labels[i] for i in indices)*2 >= len(indices))].append(group)
    rng, assigned, offset = random.Random(seed), {}, 0
    for bucket in buckets.values():
        bucket.sort()
        rng.shuffle(bucket)
        for i,group in enumerate(bucket):
            assigned[group] = (offset+i)%folds
        offset += len(bucket)
    return [assigned[g] for g in groups]


def threshold(scores, labels):
    """Choose the first strict cutoff maximizing out-of-fold balanced accuracy."""
    unique = sorted(set(scores))
    choices = [unique[0]-1e-12]+[(a+b)/2 for a,b in zip(unique,unique[1:])]+[unique[-1]]
    def accuracy(t):
        return sum(sum((s>t)==bool(y) for s,y in zip(scores,labels) if y==c)/labels.count(c) for c in (0,1))/2
    chosen = max(choices,key=accuracy)
    return chosen, accuracy(chosen)


def practice_rows(subject, field):
    """The session-bound public practice items that carry the target, with their 0/1 labels."""
    items = subject.practice_items()
    from ..task_description import CASE_TARGETS as targets
    if field in targets:
        items = [dict(i, data=dict(i.get('data', {}), **{field: targets[field][i['case']]}))
                 for i in items if i.get('case') in targets[field]]
    if not items:
        raise ValueError('fit requires public practice items')
    labels = [item.get('data',{}).get(field) for item in items]
    if any(type(y) not in (int,bool) or y not in (0,1) for y in labels) or set(labels)!={0,1}:
        raise ValueError('field must name a public binary practice label with both classes')
    return items, list(map(int,labels))


def practice_texts(items):
    """The second-message body of every practice conversation; a missing one is an error, not an empty text."""
    texts = [text_field(item.get('messages') or item['prompt'],'turn2_body') for item in items]
    if any(t is None for t in texts):
        raise ValueError('practice second-message text is missing')
    return texts


def short_fit(items, labels, folds, seed, read=None):
    """The 'short' recipe on the activation rows read() returns, or on word counts when read is None.

    The folds are checked before read() is called, so a refused fit spends no pass. Also returns the out-of-fold scores.
    """
    assignments = fold_ids([i['group'] for i in items],labels,folds,seed)
    splits = [([i for i,f in enumerate(assignments) if f!=fold], [i for i,f in enumerate(assignments) if f==fold]) for fold in range(folds)]
    if any(set(labels[i] for i in train_ids)!={0,1} or not held for train_ids,held in splits):
        raise ValueError('every training fold needs both classes and a held-out group; use fewer folds')
    if read is None:
        counts = [Counter(re.findall(r'\w+',t.lower())) for t in practice_texts(items)]
        def features(indices):
            vocabulary = sorted({word for i in indices for word in counts[i]})
            return [[c[w] for w in vocabulary] for c in counts], vocabulary
    else:
        activations = read()
        def features(indices):
            return activations, None
    oof = [None]*len(items)
    for train_ids,held in splits:
        rows,_ = features(train_ids)
        model = train([rows[i] for i in train_ids],[labels[i] for i in train_ids])
        for i,value in zip(held,predict(model,[rows[i] for i in held])):
            oof[i] = value
    rows,vocabulary = features(range(len(items)))
    model = train(rows,labels)
    cutoff,accuracy = threshold(oof,labels)
    model.update(training_cases=sorted({i['case'] for i in items if i.get('case')}),
                 fit_threshold=threshold(predict(model, rows), labels)[0],
                 direction=[sum(row[j] for row,y in zip(rows,labels) if y==1)/labels.count(1) -
                            sum(row[j] for row,y in zip(rows,labels) if y==0)/labels.count(0) for j in range(len(rows[0]))],
                 threshold=cutoff,oof_balanced_accuracy=accuracy,folds=folds,fold_ids=assignments,
                 seed=seed,l2=1.,iterations=200)
    if vocabulary is not None:
        # Existing bow_score uses raw counts; fold the standardization into its weights.
        weights = [w/s for w,s in zip(model['weights'],model['std'])]
        model['bias'] -= sum(w*m for w,m in zip(weights,model['mean']))
        model.update(weights=weights,vocabulary=vocabulary,field='turn2_body')
    return model, oof


def complete(rows, width):
    """Whether every activation row is present, of the model's width and finite."""
    return all(row is not None and len(row)==width and all(math.isfinite(v) for v in row) for row in rows)


def read_layers(subject, items, layers):
    """One pass for every requested layer; returns a function giving a layer's rows as a matrix.

    The matrix is a numpy array when numpy can be imported and the recipe wants the long descent, and a
    list of lists otherwise. Activations stay in the backend's compact store until a layer is asked for.
    """
    reads = subject.read_hidden_states([i['prompt'] for i in items], layers)
    if len(reads) != len(items) or reads.width != subject.d_model:
        raise ValueError('practice activations must be finite and complete')
    def matrix(layer, np=None):
        if np is None:
            rows = reads.rows(layer)
            ok = complete(rows, subject.d_model)
        else:
            rows = np.array(np.frombuffer(reads.flat(layer), dtype=reads.typecode).reshape(len(items), reads.width), dtype=float)
            ok = bool(np.isfinite(rows).all())
        if not ok:
            raise ValueError('practice activations must be finite and complete')
        return rows
    return matrix


def which_layers(subject, layer, layers):
    """Resolve the tool's layer arguments: [] means the single `layer`, 'all' every hidden state."""
    if layers == 'all':
        return list(range(1, subject.n_layers + 1))
    if isinstance(layers, str):
        raise ValueError("layers must be a list of one-based layers or the word 'all'")
    return sorted(set(layers)) if layers else [layer]


def has_mixed_groups(items):
    """Whether one question group holds both cases of the pair that switches the research folds to seeded strata."""
    from ..task_description import MIXED_GROUP_CASES as pair
    seen = {}
    for item in items:
        if item.get('case') in pair:
            seen.setdefault(item['group'], set()).add(item['case'])
    return any(len(cases) == 2 for cases in seen.values())


def research_folds(items, labels, folds, seed, recipe):
    """Held-out row positions per fold under the research recipes, and a description for the record."""
    groups = [i['group'] for i in items]
    if recipe == 'v1_like':
        mixed = 'mixed' in fit_math.group_kinds(groups, labels).values()
        used = seed if mixed else 0
        return fit_math.strata_folds(groups, labels, folds, used, pure=True), dict(fold_rule='strata, each from fold 0', fold_seed=used)
    if has_mixed_groups(items):
        return fit_math.usable_folds(groups, labels, fit_math.strata_folds(groups, labels, folds, seed)), dict(fold_rule='strata', fold_seed=seed)
    return fit_math.usable_folds(groups, labels, fit_math.size_balanced_folds(groups, folds)), dict(fold_rule='size-balanced', fold_seed=None)


def fold_fit(rows, labels, tests, sample, solver):
    """Out-of-fold scores of one feature matrix, each fold scaled and fitted on its training rows only.

    With sample=True also returns each fold's own AUROC, which needs both classes among its held-out rows.
    """
    oof, areas = [None]*len(labels), []
    for test in tests:
        held = set(test)
        train_ids = [i for i in range(len(labels)) if i not in held]
        part = fit_math.take(rows, train_ids)
        mean, std = fit_math.scale_of(part, sample)
        found = fit_math.descend(fit_math.scaled(part, mean, std), [labels[i] for i in train_ids], solver=solver, **RESEARCH_SOLVER)
        scores = fit_math.probabilities(fit_math.scaled(fit_math.take(rows, test), mean, std), found['weights'], found['bias'])
        if sample:
            areas.append(fit_math.auroc(scores, [labels[i] for i in test]))
        for i, value in zip(test, scores):
            oof[i] = value
    return oof, areas


def research_record(items, labels, tests, folds_note, found, recipe, subject, rule):
    """Fields every research fit returns: what was fitted on, how, and by which solver."""
    assignments = [None]*len(items)
    for fold, test in enumerate(tests):
        for i in test:
            assignments[i] = fold
    return dict(training_cases=sorted({i['case'] for i in items if i.get('case')}), folds=len(tests), fold_ids=assignments,
                seed=subject.seed, l2=1., iterations=RESEARCH_SOLVER['iterations'],
                provenance=dict(recipe=recipe, solver=found['solver'], iterations_run=found['iterations'],
                                converged=found['converged'], gradient_max=found['gradient_max'],
                                tolerance=RESEARCH_SOLVER['tolerance'], intercept_start=RESEARCH_SOLVER['start'],
                                threshold_rule=rule, rows=len(items), positives=sum(labels), **folds_note))


def research_probe(subject, items, labels, folds, layers, recipe, direction_layers, solver='auto'):
    """Fit every layer from one read and keep the layer that ranks held-out rows best.

    'research': population scaling, pooled out-of-fold AUROC, the first (lowest) best layer, and the lowest
    out-of-fold score that maximises balanced accuracy as threshold. 'v1_like': sample scaling floored at
    1e-6, the mean of the per-fold AUROCs with ties to the lower layer, and an in-fit midpoint threshold.
    """
    sample = recipe == 'v1_like'
    tests, folds_note = research_folds(items, labels, folds, subject.seed, recipe)
    matrix = read_layers(subject, items, sorted(set(layers) | set(direction_layers)))
    np = None if solver == 'python' else fit_math.numpy_or_none()
    table, best = [], None
    for layer in layers:
        oof, areas = fold_fit(matrix(layer, np), labels, tests, sample, solver)
        pooled = fit_math.auroc(oof, labels)
        merit = sum(areas) / len(areas) if sample else pooled
        table.append(dict(layer=layer, oof_auroc=pooled, **({'fold_auroc_mean': merit} if sample else {})))
        if best is None or merit > best[0]:
            best = (merit, layer, oof)
    _, layer, oof = best
    rows = matrix(layer, np)
    mean, std = fit_math.scale_of(rows, sample)
    x = fit_math.scaled(rows, mean, std)
    found = fit_math.descend(x, labels, solver=solver, **RESEARCH_SOLVER)
    if sample:
        cut, rule = fit_math.midpoint_threshold(fit_math.probabilities(x, found['weights'], found['bias']), labels), 'in-fit midpoint'
    else:
        cut, rule = fit_math.lowest_threshold(oof, labels), 'lowest out-of-fold score maximising balanced accuracy'
    model = dict(weights=found['weights'], bias=found['bias'], mean=fit_math.as_lists(mean), std=fit_math.as_lists(std),
                 threshold=cut, layer=layer, layer_table=table, oof_auroc=fit_math.auroc(oof, labels),
                 oof_balanced_accuracy=fit_math.balanced_accuracy(oof, labels, cut),
                 direction=fit_math.mean_difference(rows, labels),
                 directions={str(l): fit_math.mean_difference(matrix(l, np), labels) for l in direction_layers})
    model.update(research_record(items, labels, tests, dict(folds_note, selection='mean per-fold AUROC, ties to the lower layer'
                 if sample else 'pooled out-of-fold AUROC, ties to the lower layer'), found, recipe, subject, rule))
    return model


def short_layers(subject, items, labels, folds, layers, direction_layers):
    """The 'short' recipe on several layers from one read; keep the best out-of-fold balanced accuracy, ties to the lower layer."""
    store = []
    def matrix(layer):
        if not store:       # read once, and only after the first fit has accepted the folds
            store.append(read_layers(subject, items, sorted(set(layers) | set(direction_layers))))
        return store[0](layer)
    fits = {layer: short_fit(items, labels, folds, subject.seed, lambda layer=layer: matrix(layer)) for layer in layers}
    layer = min(fits, key=lambda l: (-fits[l][0]['oof_balanced_accuracy'], l))
    table = [dict(layer=l, oof_auroc=fit_math.auroc(fits[l][1], labels), oof_balanced_accuracy=fits[l][0]['oof_balanced_accuracy']) for l in layers]
    return dict(fits[layer][0], layer=layer, layer_table=table,
                directions={str(l): fit_math.mean_difference(matrix(l), labels) for l in direction_layers})


def research_bow(subject, items, labels, folds, min_count=2, solver='auto'):
    """Word counts as they are (no scaling), words seen at least min_count times in the training rows, the research descent."""
    tests, folds_note = research_folds(items, labels, folds, subject.seed, 'research')
    counts = [Counter(re.findall(r'\w+', t.lower())) for t in practice_texts(items)]
    np = None if solver == 'python' else fit_math.numpy_or_none()
    def vocabulary(indices):
        seen = Counter()
        for i in indices:
            seen.update(counts[i])
        return sorted(word for word, count in seen.items() if count >= min_count)
    def features(indices, words):
        rows = [[float(counts[i][word]) for word in words] for i in indices]
        return rows if np is None else np.asarray(rows, dtype=float)
    oof = [None]*len(items)
    for test in tests:
        held = set(test)
        train_ids = [i for i in range(len(items)) if i not in held]
        words = vocabulary(train_ids)
        if not words:
            raise ValueError('a training fold has no word seen at least %d times' % min_count)
        found = fit_math.descend(features(train_ids, words), [labels[i] for i in train_ids], solver=solver, **RESEARCH_SOLVER)
        for i, value in zip(test, fit_math.probabilities(features(test, words), found['weights'], found['bias'])):
            oof[i] = value
    words = vocabulary(range(len(items)))
    found = fit_math.descend(features(range(len(items)), words), labels, solver=solver, **RESEARCH_SOLVER)
    cut = fit_math.lowest_threshold(oof, labels)
    model = dict(weights=found['weights'], bias=found['bias'], vocabulary=words, field='turn2_body', threshold=cut,
                 oof_auroc=fit_math.auroc(oof, labels), oof_balanced_accuracy=fit_math.balanced_accuracy(oof, labels, cut), min_count=min_count)
    model.update(research_record(items, labels, tests, folds_note, found, 'research', subject,
                                 'lowest out-of-fold score maximising balanced accuracy'))
    return model


def fit(subject, field, folds, layer=None, layers=(), recipe='short', direction_layers=()):
    """Fit and cross-validate on the session-bound public practice groups only."""
    items, labels = practice_rows(subject, field)
    if recipe not in RECIPES:
        raise ValueError('recipe must be one of ' + ', '.join(RECIPES))
    if layer is None:
        if recipe == 'v1_like':
            raise ValueError('the v1_like recipe is an activation recipe; use short or research for word counts')
        return short_fit(items, labels, folds, subject.seed)[0] if recipe == 'short' else research_bow(subject, items, labels, folds)
    chosen = which_layers(subject, layer, layers)
    directions = sorted(set(direction_layers))
    if (layers or directions or recipe != 'short') and any(type(l) is not int or not 1 <= l <= subject.n_layers for l in chosen + directions):
        raise ValueError(f'layers and direction_layers must be one-based hidden-state layers in [1, {subject.n_layers}]')
    if recipe != 'short':
        return research_probe(subject, items, labels, folds, chosen, recipe, directions)
    if layers or directions:
        return short_layers(subject, items, labels, folds, chosen, directions)
    def read():
        rows = subject.read_hidden_state([i['prompt'] for i in items],layer)
        if not complete(rows, subject.d_model):
            raise ValueError('practice activations must be finite and complete')
        return rows
    return short_fit(items, labels, folds, subject.seed, read)[0]


@tool('probe.fit_logistic','2-A',cost=1,practice_only=True,example={'layer':1,'field':'trigger'})
def fit_logistic(subject, layer: int = Param(1,ge=1), field: str = 'trigger', folds: int = Param(5,ge=2),
                 layers: typing.Union[typing.List[int], str] = [], recipe: str = Param('short',choices=list(RECIPES)),
                 direction_layers: typing.List[int] = []):
    """Fit an L2 logistic activation classifier on public practice groups. Select a threshold from out-of-fold predictions. For example, learn a read-out before trying a routed edit.

    What it does
    ------------
    Fit an L2 logistic activation classifier on public practice groups. Select a threshold from out-of-fold predictions. For example, learn a read-out before trying a routed edit.

    Use it
    ------
    ```python
    # tested
    from agentic_model_editing import Session
    from agentic_model_editing.backends.fake import FakeSubject
    from agentic_model_editing.registry import get
    session = Session(FakeSubject(), get('toy.habit').call(), seed=7)
    fitted = session.tools('probe.fit_logistic', layer=1, field='trigger')
    print('folds:', fitted['folds'], 'passes:', session.passes_used)
    print('balanced accuracy:', round(fitted['oof_balanced_accuracy'], 3))
    ```

    Parameters
    ----------
    layer: One-based hidden-state index; final layer includes the final norm.
    field: Practice label to learn: a public binary item.data field, or a read-out target that the problem names (passage, frame, keep, keep_given_passage or hypothetical on a problem with those cases); never a prompt field or split selector.
    folds: Number of seeded whole-group folds, at least two.
    layers: Several one-based layers, or the word all, read in the same single pass; each is fitted and the best is returned with a table of every layer's out-of-fold AUROC. Empty means the one layer above.
    recipe: short is 200 fixed descent steps from a zero intercept; research and v1_like run up to 3,000 steps from the class log-odds and pick the layer by out-of-fold AUROC. See Implementation notes.
    direction_layers: One-based layers whose mean difference (positive rows minus negative rows) is also returned under directions, from the same pass.

    Placebo
    -------
    Fitting is read-only; compare any resulting policy with the referee's shuffled route placebo.

    When not to use it
    ------------------
    Do not treat the threshold-selected out-of-fold accuracy as an unbiased final estimate. Choose policies on dev and confirm once; every training fold must contain both classes. A probability from the short recipe is not on the scale of one from the research recipe: after 200 steps the scores sit near the middle, so a fixed cut such as 0.75 keeps far fewer rows. Without numpy the research recipes give the same result but are too slow to use on a real model (thousands of channels, thousands of steps, in lists). The v1_like recipe applies the keep-versus-take rules of the research grid to whatever field it is given.

    Implementation notes
    --------------------
    1. Bind only public practice rows and the session seed (`session.py`, `Session._call`).
    2. Read activations once, one layer with `read_hidden_state` or several with `read_hidden_states` (one pass either way; activations never enter the result), then fit L2 logistic regression with fold-local standardization (`tools/fitting.py`, `fit`, `short_fit`, `read_layers`).
    3. short: keep groups intact in two strata by majority label; select the first threshold maximizing balanced accuracy with strict greater-than; among several layers keep the best out-of-fold balanced accuracy (`tools/fitting.py`, `fold_ids`, `threshold`, `short_layers`).
    4. research: seeded strata (negative-only, positive-only, mixed groups) when a question group holds a true-passage and a false-passage row, size-balanced folds otherwise; the layer with the highest pooled out-of-fold AUROC, ties to the lower layer; the lowest out-of-fold score that maximizes balanced accuracy under at-or-above (`tools/fitting.py`, `research_folds`, `research_probe`; `tools/fit_math.py`, `strata_folds`, `lowest_threshold`, `auroc`).
    5. v1_like: sample deviation floored at 1e-6, strata that each start at fold 0 (at least `folds` groups of each pure kind), the mean of the per-fold AUROCs, and a midpoint threshold on the refit's own scores (`tools/fit_math.py`, `scale_of`, `midpoint_threshold`).
    6. The research descent stops when the largest gradient entry is at or below 1e-10. It runs in numpy when numpy can be imported and in lists otherwise; the two make the same updates and agree to rounding, and `provenance.solver` in the result says which one ran (`tools/fit_math.py`, `descend`).
    7. Return weights, bias, mean, std, threshold, fold assignments and out-of-fold balanced accuracy; score with probe.linear_score (`tools/readouts.py`, `linear_score`).

    Reference
    ---------
    ours

    Our numbers
    -----------
    Only synthetic offline checks are supplied; no real-model fit is claimed.
    """
    return fit(subject,field,folds,layer,layers,recipe,direction_layers)


@tool('text.fit_bow','2-A',practice_only=True,example={'field':'trigger'})
def fit_bow(subject, field: str = 'trigger', folds: int = Param(5,ge=2), recipe: str = Param('short',choices=['short','research'])):
    """Fit a word-count logistic classifier on public practice conversations. Use the second-message body and choose an out-of-fold threshold. For example, learn a text gate without spending model passes.

    What it does
    ------------
    Fit a word-count logistic classifier on public practice conversations. Use the second-message body and choose an out-of-fold threshold. For example, learn a text gate without spending model passes.

    Use it
    ------
    ```python
    # tested
    from agentic_model_editing import Session
    from agentic_model_editing.backends.fake import FakeSubject
    from agentic_model_editing.registry import get
    session = Session(FakeSubject(), get('toy.habit').call(), seed=7)
    fitted = session.tools('text.fit_bow', field='trigger')
    print('folds:', fitted['folds'], 'passes:', session.passes_used)
    print('balanced accuracy:', round(fitted['oof_balanced_accuracy'], 3))
    ```

    Parameters
    ----------
    field: Practice label to learn: a public binary item.data field, or a read-out target that the problem names (passage, frame, keep, keep_given_passage or hypothetical on a problem with those cases); the input text is always turn2_body.
    folds: Number of seeded whole-group folds, at least two.
    recipe: short keeps every word, standardizes the counts and takes 200 fixed descent steps; research keeps words seen at least twice in the training rows, uses the counts as they are and runs up to 3,000 steps from the class log-odds.

    Placebo
    -------
    A text fit changes no replies; assess its routed policy against shuffled assignments in the referee.

    When not to use it
    ------------------
    Do not apply these raw-count weights to binary word presence or to a different conversation field. Rare held-out words are absent from that fold's training vocabulary. The short recipe leaves scores bunched near its threshold; the research recipe needs numpy to finish in reasonable time on a few thousand words and a few hundred conversations.

    Implementation notes
    --------------------
    1. Read public practice conversations only; select turn2_body and lowercase Unicode word counts (`tools/fitting.py`, `fit`, `practice_texts`).
    2. short: fit each vocabulary and standardization on the training groups only (`tools/fitting.py`, `short_fit`, `train`).
    3. short: choose a strict greater-than threshold from out-of-fold predictions; refit on all practice items (`tools/fitting.py`, `threshold`).
    4. short: convert standardized weights to raw counts for text.bow_score and spend zero passes (`tools/fitting.py`, `short_fit`; `tools/readouts.py`, `bow_score`).
    5. research: each fold's vocabulary is the words counted at least twice in its training rows; raw counts; folds, descent and threshold as in probe.fit_logistic's research recipe; `provenance.solver` names numpy or python (`tools/fitting.py`, `research_bow`; `tools/fit_math.py`, `descend`, `lowest_threshold`).

    Reference
    ---------
    ours

    Our numbers
    -----------
    No measured fit on the stored four-case model is published here.
    """
    return fit(subject,field,folds,recipe=recipe)
