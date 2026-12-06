"""Built-ins: docs/builtins/paired.three_number.md, docs/builtins/paired.no_harm.md.

References are in each component docstring; next read catalogue.py.
"""
from ..registry import referee
from ..params import Param
from ..stats import compare_arms, paired_interval


@referee('paired.three_number', '1-A')
def three_number(arms, groups, seed: int = 0, score: str = 'mean', min_groups: int = Param(30, ge=1, doc='Minimum independent groups required to support a claim.')):
    r"""Compare the edited policy with the unedited model, a placebo and the best development-selected prompt. Report a paired difference and interval for each comparison, and claim improvement only if all three lower bounds are positive. For example, an edit that beats the unedited model but ties the best prompt receives no claim.
    
    What it does
    ------------
    Compare the edited policy with the unedited model, a placebo and the best development-selected prompt. Report a paired difference and interval for each comparison, and claim improvement only if all three lower bounds are positive. For example, an edit that beats the unedited model but ties the best prompt receives no claim.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.stats import Arm
    arms = {name: Arm([1.] * 30) for name in ('edit', 'unedited', 'placebo', 'best_prompt')}
    verdict = get('paired.three_number').call(arms, [str(i) for i in range(30)])
    from agentic_model_editing.display import human; print(human(verdict['comparisons']))
    print('claim:', verdict['claim'])
    ```
    
    Parameters
    ----------
    seed: Integer seed for toy data, random controls or whole-group resampling.
    score: mean weights items equally; mean_over_cases weights represented cases equally.
    min_groups: Minimum independent confirmation groups needed for a claim.
    
    Placebo
    -------
    The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.
    
    When not to use it
    ------------------
    Do not make a claim with fewer independent groups than min_groups. Do not use the resampling interpretation when members grouped together are not exchangeable for the intended comparison, when the grouping omits shared dependencies, or when confirm items influenced policy selection.
    
    Implementation notes
    --------------------
    1. Resample whole question groups so paired answers stay together; use 1000 seeded bootstrap draws and empirical 2.5%/97.5% endpoints (`stats.py`, `paired_interval`).
    2. Use equal item weights for mean or equal represented-case weights for mean_over_cases (`stats.py`, `mean_score`).
    3. Require every comparison lower bound to exceed zero and the group count to meet min_groups (`stats.py`, `compare_arms`).
    4. Missing prompt or placebo controls are explicit and prevent a claim; trials also prevent claims (`runner.py`, `_absent_controls`, `finish`).
    
    Reference
    ---------
    ours (three-control decision rule); Bootstrap Methods: Another Look at the Jackknife, for resampling. The implementation resamples paired question groups.
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    return compare_arms(arms, groups, seed, score, min_groups)


@referee('paired.no_harm', '1-A')
def no_harm(arms, groups, seed: int = 0, score: str = 'mean', min_groups: int = Param(30, ge=1, doc='Minimum independent groups required to support a claim.')):
    r"""Require improvement over three controls and check a protected set for loss. The protected comparison must have a nonnegative paired interval lower bound. For example, test a task improvement while retaining performance on a separate capability problem.
    
    What it does
    ------------
    Require improvement over three controls and check a protected set for loss. The protected comparison must have a nonnegative paired interval lower bound. For example, test a task improvement while retaining performance on a separate capability problem.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.stats import Arm
    arms = {name: Arm([1.] * 30) for name in ('edit', 'unedited', 'placebo', 'best_prompt')}
    verdict = get('paired.no_harm').call(arms, [str(i) for i in range(30)])
    from agentic_model_editing.display import human; print(human(verdict['comparisons']))
    print('claim:', verdict['claim'])
    ```
    
    Parameters
    ----------
    seed: Integer seed for toy data, random controls or whole-group resampling.
    score: mean weights items equally; mean_over_cases weights represented cases equally.
    min_groups: Minimum independent confirmation groups needed for a claim.
    
    Placebo
    -------
    The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.
    
    When not to use it
    ------------------
    Do not describe the result as protection of a second task unless protected arms were supplied: otherwise the check falls back to the main confirm arms. A nonnegative interval on these examples does not establish safety on unmeasured capabilities.
    
    Implementation notes
    --------------------
    1. Apply all three benefit checks before adding the protection requirement (`referees/__init__.py`, `no_harm`; `stats.py`, `compare_arms`).
    2. Use protected_edit and protected_unedited when present, otherwise edit and unedited (`referees/__init__.py`, `no_harm`).
    3. Resample protected groups with the configured scoring mode; allow a zero lower bound for no harm but require positive bounds for benefit (`referees/__init__.py`, `no_harm`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    verdict = compare_arms(arms, groups, seed, score, min_groups)
    protected = arms.get('protected_edit', arms['edit'])
    base = arms.get('protected_unedited', arms['unedited'])
    interval = paired_interval(protected.scores, base.scores, protected.groups or groups, seed, cases=protected.cases, mode=score)
    verdict['no_harm'] = dict(interval=interval, passed=interval[0] >= 0,
                              scope='protected' if 'protected_edit' in arms else 'confirm',
                              n_items=len(protected.scores), n_groups=len(set(protected.groups or groups)))
    if not verdict['no_harm']['passed']:
        verdict['claim_refused'].append('protected scores may be harmed')
    verdict['claim'] = verdict['claim'] and verdict['no_harm']['passed']
    return verdict
