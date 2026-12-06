"""Four extensions, each a decorated function. No changes to the framework."""
from agentic_model_editing import tool, problem, referee, controller, Param
from agentic_model_editing.problems import make_toy
from agentic_model_editing.stats import compare_arms


@tool('mylab.head', '1-A', kind='edit', placebo=lambda args, rng, info: dict(args, layer=(args['layer']+rng.randrange(1, info['n_layers'])) % info['n_layers']))
def head(subject, layer: int = Param(1, ge=0), head: int = Param(0, ge=0), factor: float = Param(0., ge=0, le=2)):
    """Remove one head and use the next head as its placebo."""
    return subject.scale_head(layer, head, factor)


@problem('mylab.problem', '1-A')
def task(seed: int = 0):
    """Reuse the planted habit task as a minimal problem adapter."""
    return make_toy(seed=seed)


@referee('mylab.metric', '1-A')
def metric(arms, groups, seed: int = 0, score: str = 'mean'):
    """Require all three group-paired comparisons to clear zero."""
    return compare_arms(arms, groups, seed, score)


@controller('mylab.controller', '1-A')
def search(session):
    """Use the supplied head recipe, or explicitly choose identity at zero budget."""
    from agentic_model_editing import BudgetExceeded
    best = []
    try:
        baseline = session.evaluate([])['mean']
        candidate = [{'tool': 'mylab.head', 'args': {}}]
        if session.evaluate(candidate)['mean'] > baseline:
            best = candidate
    except BudgetExceeded:
        pass
    session.commit(best)
    session.confirm()
