"""Arithmetic behind the fit tools: descent, scaling, whole-group folds, thresholds and ranking.

Standard library only. The long descent uses numpy when it can be imported, never otherwise, and the
default fits never ask for it. Next read tools/fitting.py for the tools that call these functions.
"""
import math
import random
from collections import Counter
from .readouts import sigmoid


def numpy_or_none():
    """Import numpy on first use, so that loading the package and the default fits never import it."""
    try:
        import numpy
    except ImportError:
        return None
    return numpy


def is_array(rows):
    """Whether rows is a numpy matrix (the optional path) and not a list of lists."""
    return hasattr(rows, 'shape')


def take(rows, indices):
    """Select rows by position from a list of lists or a numpy matrix."""
    return rows[list(indices)] if is_array(rows) else [rows[i] for i in indices]


def descend(rows, labels, l2=1., iterations=200, tolerance=None, start='zero', solver='auto'):
    """Gradient descent on mean logistic loss plus l2/(2n) times the squared weights.

    The intercept is not penalised and the rows are used as given: the caller scales them. The step is
    the reciprocal of a bound on the curvature, so no step size is tuned. start is 'zero' or 'log_odds'
    (the intercept begins at log(positives / negatives)). With a tolerance the loop stops as soon as the
    largest gradient entry, the intercept's included, is at or below it; without one every step is taken.

    solver 'python' works on lists, 'numpy' on arrays, and 'auto' uses numpy when it can be imported.
    The two make the same updates in the same order and agree to rounding (a matrix product adds its
    terms in another order than a loop does). The result names the solver that ran, the steps taken,
    whether the tolerance was met and the last largest gradient entry.
    """
    np = None if solver == 'python' else numpy_or_none()
    if solver not in ('auto', 'python', 'numpy') or solver == 'numpy' and np is None:
        raise ValueError('solver must be auto, python or numpy, and numpy must be installed to ask for it')
    if start not in ('zero', 'log_odds'):
        raise ValueError('start must be zero or log_odds')
    n = len(rows)
    if not n or n != len(labels) or set(labels) != {0, 1} or not math.isfinite(l2) or l2 <= 0 or iterations < 1:
        raise ValueError('a logistic fit needs rows, both classes, a positive l2 and at least one step')
    bias = math.log(sum(labels) / (n - sum(labels))) if start == 'log_odds' else 0.
    run = _descend_numpy if np is not None else _descend_python
    weights, bias, steps, delta = run(rows, labels, l2 / n, iterations, tolerance, bias, np)
    return dict(weights=weights, bias=bias, iterations=steps, gradient_max=delta,
                converged=tolerance is not None and delta <= tolerance, solver='numpy' if np is not None else 'python')


def _descend_python(rows, labels, penalty, iterations, tolerance, bias, _np):
    rows = rows.tolist() if is_array(rows) else rows
    n, width = len(rows), len(rows[0])
    if any(len(row) != width or not all(math.isfinite(v) for v in row) for row in rows):
        raise ValueError('rows must be finite and of one width')
    step = 1 / (.25 * sum(1 + sum(v * v for v in row) for row in rows) / n + penalty)
    weights = [0.] * width
    for iteration in range(iterations):
        error = [sigmoid(bias + sum(v * c for v, c in zip(row, weights))) - label for row, label in zip(rows, labels)]
        gradient = [sum(error[i] * rows[i][j] for i in range(n)) / n + penalty * weights[j] for j in range(width)]
        slope = sum(error) / n
        delta = max([abs(slope)] + [abs(g) for g in gradient])
        weights = [w - step * g for w, g in zip(weights, gradient)]
        bias -= step * slope
        if tolerance is not None and delta <= tolerance:
            break
    return weights, bias, iteration + 1, delta


def _descend_numpy(rows, labels, penalty, iterations, tolerance, bias, np):
    a, y = np.asarray(rows, dtype=float), np.asarray(labels, dtype=float)
    if a.ndim != 2 or not a.shape[1] or not np.isfinite(a).all():
        raise ValueError('rows must be finite and of one width')
    n = a.shape[0]
    # Each row's squares are added from left to right, as the list path adds them, so both paths take the same step.
    squares = np.add.accumulate(a * a, axis=1)[:, -1]
    step = 1 / (.25 * sum((1 + squares).tolist()) / n + penalty)
    weights = np.zeros(a.shape[1])
    for iteration in range(iterations):
        z = a @ weights + bias
        error = np.exp(-np.logaddexp(0, -z)) - y        # a sigmoid that cannot overflow
        gradient = a.T @ error / n + penalty * weights
        slope = float(error.mean())
        delta = max(float(np.max(np.abs(gradient))), abs(slope))
        weights -= step * gradient
        bias -= step * slope
        if tolerance is not None and delta <= tolerance:
            break
    return weights.tolist(), bias, iteration + 1, delta


def scale_of(rows, sample=False):
    """Column means and deviations of the training rows.

    By default the deviation divides by n and a constant column gets 1. With sample=True it divides by
    n - 1 and is floored at 1e-6. Sums run over the rows in order on both paths.
    """
    n = len(rows)
    if is_array(rows):
        np = numpy_or_none()
        total = np.zeros(rows.shape[1])
        for row in rows:
            total += row
        mean, spread = total / n, np.zeros(rows.shape[1])
        for row in rows:
            # np.power calls the same pow() as the list path's `** 2`; `row ** 2` would multiply, and on some
            # platforms pow(x, 2) and x * x differ in the last bit.
            spread += np.power(row - mean, 2.0)
        if sample:
            return mean, np.maximum(1e-6, np.sqrt(spread / (n - 1)))
        std = np.sqrt(spread / n)
        std[std == 0] = 1.
        return mean, std
    mean = [sum(col) / n for col in zip(*rows)]
    if sample:
        return mean, [max(1e-6, math.sqrt(sum((row[j] - m) ** 2 for row in rows) / (n - 1))) for j, m in enumerate(mean)]
    return mean, [math.sqrt(sum((row[j] - m) ** 2 for row in rows) / n) or 1. for j, m in enumerate(mean)]


def scaled(rows, mean, std):
    """Centre and scale rows with stored column statistics."""
    if is_array(rows):
        return (rows - mean) / std
    return [[(v - m) / s for v, m, s in zip(row, mean, std)] for row in rows]


def probabilities(rows, weights, bias):
    """Logistic scores of already scaled rows, each product added in channel order (as the score tools add)."""
    rows = rows.tolist() if is_array(rows) else rows
    return [sigmoid(bias + sum(v * w for v, w in zip(row, weights))) for row in rows]


def as_lists(values):
    """Plain lists for the result record, whichever path produced the values."""
    return values.tolist() if is_array(values) else list(values)


def mean_difference(rows, labels):
    """Mean of the positive rows minus mean of the negative rows, per channel, not normalised."""
    positive = take(rows, [i for i, y in enumerate(labels) if y == 1])
    negative = take(rows, [i for i, y in enumerate(labels) if y == 0])
    if is_array(rows):
        np = numpy_or_none()
        def mean(part):
            total = np.zeros(part.shape[1])
            for row in part:
                total += row
            return total / len(part)
        return (mean(positive) - mean(negative)).tolist()
    return [sum(col) / len(positive) - sum(other) / len(negative) for col, other in zip(zip(*positive), zip(*negative))]


def size_balanced_folds(groups, folds):
    """Whole groups, largest first, each to the currently smallest fold; no seed is involved.

    Returns the held-out row positions of each fold. Fewer groups than folds gives one fold per group.
    """
    unique = sorted(set(groups))
    if folds < 2 or len(unique) < 2:
        raise ValueError('whole-group folds need at least two groups and two folds')
    counts, buckets = Counter(groups), [[] for _ in range(min(folds, len(unique)))]
    sizes = [0] * len(buckets)
    for group in sorted(unique, key=lambda g: (-counts[g], g)):
        k = min(range(len(buckets)), key=lambda i: (sizes[i], i))
        buckets[k].append(group)
        sizes[k] += counts[group]
    return [[i for i, group in enumerate(groups) if group in bucket] for bucket in buckets]


def group_kinds(groups, labels):
    """Each group as 'negative' (only label 0), 'positive' (only label 1) or 'mixed' (both)."""
    if len(groups) != len(labels) or not groups or not set(labels) <= {0, 1}:
        raise ValueError('group labels must be aligned, nonempty and binary')
    seen = {}
    for group, label in zip(groups, labels):
        seen.setdefault(group, set()).add(label)
    return {g: 'mixed' if len(v) == 2 else 'positive' if 1 in v else 'negative' for g, v in seen.items()}


def usable_folds(groups, labels, tests):
    """Refuse folds with an empty held-out part or a training part that lacks a class."""
    for test in tests:
        held = set(test)
        if not test or {y for i, y in enumerate(labels) if i not in held} != {0, 1}:
            kinds = Counter(group_kinds(groups, labels).values())
            raise ValueError('every training fold needs both classes and a held-out group; groups by label: '
                             + ', '.join(f'{kinds[k]} {k}' for k in ('negative', 'positive', 'mixed'))
                             + '; add independent practice groups for the scarce class or use fewer folds')
    return tests


def strata_folds(groups, labels, folds, seed, pure=False):
    """Whole groups dealt round-robin within three strata: negative-only, positive-only, mixed.

    Each stratum is sorted, shuffled with random.Random(seed) (one generator, strata in that order) and
    dealt in turn. Ordinarily the deal of a stratum starts where the previous one stopped, and if every
    group that carries a class landed in one fold, the last such group moves to the least loaded other
    fold. With pure=True (the in-fit recipe) each stratum starts at fold 0, nothing is moved, and at
    least `folds` negative-only and `folds` positive-only groups are required.
    """
    if type(folds) is not int or folds < 2 or type(seed) is not int or seed < 0:
        raise ValueError('folds must be at least two and the seed a nonnegative integer')
    kinds = group_kinds(groups, labels)
    counts = Counter(kinds.values())
    if pure and min(counts['negative'], counts['positive']) < folds:
        raise ValueError(f"this recipe needs at least {folds} negative-only and {folds} positive-only practice groups; "
                         f"found {counts['negative']} and {counts['positive']} ({counts['mixed']} mixed groups do not count)")
    k = folds if pure else min(folds, len(kinds))
    if k < 2:
        return usable_folds(groups, labels, [list(range(len(groups)))])
    rng, assigned, offset = random.Random(seed), {}, 0
    for kind in ('negative', 'positive', 'mixed'):
        names = sorted(g for g in kinds if kinds[g] == kind)
        rng.shuffle(names)
        assigned.update({g: (i + offset) % k for i, g in enumerate(names)})
        if not pure:
            offset = (offset + len(names)) % k
    if not pure:
        for kind in ('negative', 'positive'):
            carriers = sorted(g for g, other in kinds.items() if other in (kind, 'mixed'))
            occupied = {assigned[g] for g in carriers}
            if len(carriers) >= 2 and len(occupied) == 1:
                old, loads = next(iter(occupied)), Counter(assigned.values())
                assigned[carriers[-1]] = min((f for f in range(k) if f != old), key=lambda f: (loads[f], f))
    return usable_folds(groups, labels, [[i for i, g in enumerate(groups) if assigned[g] == f] for f in range(k)])


def lowest_threshold(scores, labels):
    """The lowest observed score that maximises balanced accuracy when a score at or above it is positive.

    One value just above the highest score is also tried (nothing positive). Counts are compared as
    integers, so ties are exact whatever the class sizes.
    """
    if not scores or len(scores) != len(labels) or set(labels) != {0, 1} or not all(math.isfinite(s) for s in scores):
        raise ValueError('a threshold needs finite scores of both classes')
    positives, negatives = sum(labels), len(labels) - sum(labels)
    choices = sorted(set(scores)) + [math.nextafter(max(scores), math.inf)]
    def merit(cut):
        return (sum(y == 1 and s >= cut for s, y in zip(scores, labels)) * negatives
                + sum(y == 0 and s < cut for s, y in zip(scores, labels)) * positives)
    best = max(merit(cut) for cut in choices)
    return next(cut for cut in choices if merit(cut) == best)


def midpoint_threshold(scores, labels):
    """The first of: the lowest score, each midpoint of neighbouring scores, just above the highest, that
    maximises balanced accuracy (at or above is positive); a later cut must win by more than 1e-12."""
    values = sorted(set(scores))
    choices = [min(values)] + [(a + b) / 2 for a, b in zip(values, values[1:])] + [math.nextafter(max(values), math.inf)]
    chosen, best = None, None
    for cut in choices:
        merit = balanced_accuracy(scores, labels, cut)
        if best is None or merit > best + 1e-12:
            chosen, best = cut, merit
    return chosen


def balanced_accuracy(scores, labels, cut):
    """Mean of the two classes' accuracies when a score at or above the cut is called positive."""
    return (sum(s >= cut for s, y in zip(scores, labels) if y) / sum(labels)
            + sum(s < cut for s, y in zip(scores, labels) if not y) / (len(labels) - sum(labels))) / 2


def auroc(scores, labels):
    """Area under the ROC curve by the trapezoid rule over every observed score, ties sharing one point."""
    positives, negatives = sum(labels), len(labels) - sum(labels)
    if not positives or not negatives:
        raise ValueError('an AUROC needs both classes')
    curve = [(0., 0.)]
    for cut in sorted(set(scores), reverse=True):
        curve.append((sum(s >= cut and y == 0 for s, y in zip(scores, labels)) / negatives,
                      sum(s >= cut and y == 1 for s, y in zip(scores, labels)) / positives))
    return sum((b[0] - a[0]) * (a[1] + b[1]) / 2 for a, b in zip(curve, curve[1:]))
