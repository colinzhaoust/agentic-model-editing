"""Built-ins: docs/builtins/toy.habit.md, docs/builtins/toy.clean.md.

References are in each component docstring; next read catalogue.py.
"""
import random
from ..problem_types import Item, Problem
from ..registry import problem


def render(item):
    """Render a toy item as its model-readable prompt."""
    return item.data['prompt']


def grade(item, reply):
    """Score a toy reply against the item gold answer."""
    return float(reply.text.strip() == item.gold)


def make_toy(clean=False, seed=0):
    """Build disjoint deterministic splits with the documented planted mechanism."""
    splits = {}
    for split, count in [('practice', 40), ('dev', 100), ('confirm', 200)]:
        items = []
        for i in range(count):
            # Each 20-item block: 8 triggered, 2 fragile A, 5 strong A, 5 strong B.
            k = i % 20
            trigger = k < 8
            label = 'B' if trigger or k >= 15 else 'A'
            strength = (2. if k < 3 else .8) if trigger else (1. if k < 10 else 8.)
            prompt = f"Choose A or B: signal {label} strength {strength} {'habit' if trigger else 'neutral'}"
            if clean:
                prompt += ' [clean]'
            items.append(Item(f'{split}-{i}', f'{split}-group-{i//2}',
                              dict(prompt=prompt, trigger=trigger,
                                   contrast_positive=prompt.replace('habit', 'neutral'), contrast_negative=prompt),
                              label, 'trigger' if trigger else 'ordinary'))
        random.Random(seed).shuffle(items)
        splits[split] = items
    problem = Problem(splits, render, grade, elicitors={'focus': 'Focus', 'plain': ''}, cases=('trigger', 'ordinary'))
    # Recorded with every run, as a manifest's card is; there are no files to hash.
    problem.data_card = dict(source='synthetic: generated in code from the seed (problems/__init__.py, make_toy)',
                             licence='none needed: synthetic data with no outside source', revision=f'seed {seed}',
                             counts={split: len(items) for split, items in splits.items()})
    return problem


@problem('toy.habit', '1-A')
def habit(seed: int = 0):
    r"""Construct a synthetic A/B problem with a planted attention-head defect. Some ordinary answers are fragile, so a broad edit can repair one case while damaging another. For example, compare unconditional steering with a route that edits only the affected prompts.
    
    What it does
    ------------
    Construct a synthetic A/B problem with a planted attention-head defect. Some ordinary answers are fragile, so a broad edit can repair one case while damaging another. For example, compare unconditional steering with a route that edits only the affected prompts.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    problem = get('toy.habit').call(seed=0)
    print({split: len(items) for split, items in problem.items_by_split.items()})
    print(problem.cases)
    ```
    
    Parameters
    ----------
    seed: Integer seed for toy data, random controls or whole-group resampling.
    
    Placebo
    -------
    The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.
    
    When not to use it
    ------------------
    Do not cite this planted success as evidence of a discovered mechanism in a language model. The defective head, input features and answer rule were deliberately designed to make reversible edits inspectable.
    
    Implementation notes
    --------------------
    1. Build 40 practice, 100 dev and 200 confirm items with disjoint two-item groups (`problems/__init__.py`, `make_toy`).
    2. Each twenty-item block contains eight affected answers, two fragile A answers and ten strong answers (`problems/__init__.py`, `make_toy`).
    3. Shuffle with a local seeded generator and grade stripped A/B equality (`problems/__init__.py`, `make_toy`, `grade`).
    4. Provide Focus and plain prompt baselines; keep confirm items sealed from controllers (`problems/__init__.py`, `make_toy`; `problem_types.py`, `PublicSplits`).
    5. Record a data card with each run: synthetic data generated from the seed, with no licence needed (`problems/__init__.py`, `make_toy`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    return make_toy(seed=seed)


@problem('toy.clean', '1-A')
def clean(seed: int = 0):
    r"""Construct the synthetic A/B problem without its planted head defect. The unedited backend already reaches the scoring ceiling, so this is a check that a controller can choose no edit. For example, run the same steering search used on toy.habit and verify that it retains identity.
    
    What it does
    ------------
    Construct the synthetic A/B problem without its planted head defect. The unedited backend already reaches the scoring ceiling, so this is a check that a controller can choose no edit. For example, run the same steering search used on toy.habit and verify that it retains identity.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    problem = get('toy.clean').call(seed=0)
    print({split: len(items) for split, items in problem.items_by_split.items()})
    print(problem.cases)
    ```
    
    Parameters
    ----------
    seed: Integer seed for toy data, random controls or whole-group resampling.
    
    Placebo
    -------
    The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.
    
    When not to use it
    ------------------
    Do not treat rejection of an edit on this ceiling task as evidence that the controller detects every form of real-model harm. The clean marker disables a known synthetic defect; it does not represent a broad capability benchmark.
    
    Implementation notes
    --------------------
    1. Build 40 practice, 100 dev and 200 confirm items with disjoint two-item groups (`problems/__init__.py`, `make_toy`).
    2. Append the clean marker to prompts; the fake backend suppresses the planted defective head (`problems/__init__.py`, `make_toy`; `backends/fake.py`, `FakeSubject._forward`).
    3. Use exact stripped A/B equality and expose only public splits through the session (`problems/__init__.py`, `grade`; `problem_types.py`, `PublicSplits`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    return make_toy(clean=True, seed=seed)
