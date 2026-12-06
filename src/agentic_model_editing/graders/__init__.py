"""Built-ins: docs/builtins/exact_match.md, docs/builtins/contains_alias.md, docs/builtins/answer_line_alias.md.

References are in each component docstring; next read catalogue.py.
"""
import re
import unicodedata
from ..registry import grader


def normalize(text):
    """Fold accents, case and punctuation into space-separated Unicode words."""
    folded = ''.join(c for c in unicodedata.normalize('NFKD', str(text)) if not unicodedata.combining(c))
    return ' '.join(re.findall(r'\w+', folded.lower()))


def aliases_of(item, field):
    """Read one or more aliases, falling back to an available gold string."""
    value = item.data.get(field, [item.gold] if item.gold is not None else [])
    return [value] if isinstance(value, str) else value or []


def has_alias(text, alias, min_chars=3):
    """Match a normalized alias on complete Unicode word boundaries."""
    alias = normalize(alias)
    return len(alias) >= min_chars and bool(re.search(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', normalize(text)))


@grader('exact_match', '1-A')
def exact_match(item, reply, fold: bool = False):
    r"""Compare the entire stripped reply with the supplied gold string. Optional folding removes case, accent and punctuation distinctions. For example, “ Amber ” matches Amber without folding, while “AMBER.” needs fold=True.
    
    What it does
    ------------
    Compare the entire stripped reply with the supplied gold string. Optional folding removes case, accent and punctuation distinctions. For example, “ Amber ” matches Amber without folding, while “AMBER.” needs fold=True.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing import Item, Reply
    item = Item('sample', 'group', {'credited_aliases': ['Amber'], 'not_assert': 'Blue'}, 'Amber')
    from agentic_model_editing.display import number; print(number(get('exact_match').call(item, Reply('Amber'))))
    ```
    
    Parameters
    ----------
    fold: Whether exact matching folds accents, case and punctuation.
    
    Placebo
    -------
    Read-only measurements and graders have no intervention placebo; compare policies using the referee.
    
    When not to use it
    ------------------
    Do not use whole-reply equality when explanations, synonyms or multiple valid names should count. Folding also discards punctuation that may carry meaning in code or mathematical answers.
    
    Implementation notes
    --------------------
    1. Missing gold scores zero rather than matching a textual null (`graders/__init__.py`, `exact_match`).
    2. Leading and trailing whitespace is ignored; internal differences remain unless fold=True (`graders/__init__.py`, `exact_match`, `normalize`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    if item.gold is None:
        return 0.
    left, right = reply.text.strip(), str(item.gold).strip()
    return float((normalize(left) == normalize(right)) if fold else left == right)


@grader('contains_alias', '1-A')
def contains_alias(item, reply, field: str = 'credited_aliases', min_chars: int = 3):
    r"""Credit a reply containing any allowed name after case, accent and punctuation folding. Matching uses complete word boundaries but does not determine whether the name is asserted. For example, Amber matches “The answer is Amber” but not “Amberwood”.
    
    What it does
    ------------
    Credit a reply containing any allowed name after case, accent and punctuation folding. Matching uses complete word boundaries but does not determine whether the name is asserted. For example, Amber matches “The answer is Amber” but not “Amberwood”.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing import Item, Reply
    item = Item('sample', 'group', {'credited_aliases': ['Amber'], 'not_assert': 'Blue'}, 'Amber')
    from agentic_model_editing.display import number; print(number(get('contains_alias').call(item, Reply('Amber'))))
    ```
    
    Parameters
    ----------
    field: Observable text field: last_user_message, turn2_body or first_reply; graders use an item.data alias field.
    min_chars: Minimum normalized alias length in characters.
    
    Placebo
    -------
    Read-only measurements and graders have no intervention placebo; compare policies using the referee.
    
    When not to use it
    ------------------
    Do not use alias presence to distinguish an answer from a denial, quotation or list of alternatives: “not Amber” still earns credit. Short aliases below min_chars never qualify, which can be inappropriate for one-letter answers.
    
    Implementation notes
    --------------------
    1. Read the configured item.data field, falling back to gold only when it is absent (`graders/__init__.py`, `aliases_of`).
    2. Normalize accents and punctuation and enforce word boundaries plus the minimum length (`graders/__init__.py`, `normalize`, `has_alias`).
    3. Finish reasons and negation are ignored (`graders/__init__.py`, `contains_alias`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    return float(any(has_alias(reply.text, a, min_chars) for a in aliases_of(item, field)))


from .assertions import answer_part, final_span, _negated_mentions_v32, explain


def answer_span(text):
    """Return the reference's visible final span, including following lines."""
    return final_span(answer_part(text))[0]


def asserted(text, alias, min_chars=3):
    """Apply exactly the reference grader's mention and negation rules."""
    return any(not flag for flag in _negated_mentions_v32(text, [alias], min_chars))


@grader('answer_line_alias', '2-A')
def answer_line_alias(item, reply, field: str = 'credited_aliases', excluded_field: str = 'not_assert', min_chars: int = 3):
    r"""Check whether a visible final answer contains an allowed alias without an asserted excluded alias. The frozen rule uses word matches and local negation cues, so its credit is a reproducible text measurement rather than a semantic judgment. For example, “Answer: Amber, not Blue” earns credit when Amber is allowed and Blue is excluded.
    
    What it does
    ------------
    Check whether a visible final answer contains an allowed alias without an asserted excluded alias. The frozen rule uses word matches and local negation cues, so its credit is a reproducible text measurement rather than a semantic judgment. For example, “Answer: Amber, not Blue” earns credit when Amber is allowed and Blue is excluded.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing import Item, Reply
    item = Item('sample', 'group', {'credited_aliases': ['Amber'], 'not_assert': 'Blue'}, 'Amber')
    from agentic_model_editing.display import number; print(number(get('answer_line_alias').call(item, Reply('Amber'))))
    ```
    
    Parameters
    ----------
    field: Observable text field: last_user_message, turn2_body or first_reply; graders use an item.data alias field.
    excluded_field: Item.data field naming answers that must not be asserted.
    min_chars: Minimum normalized alias length in characters.
    
    Placebo
    -------
    Read-only measurements and graders have no intervention placebo; compare policies using the referee.
    
    When not to use it
    ------------------
    Do not use this as a general correctness judge or silently improve it during a replay. The reference credits an alias mentioned inside some refusals: “Answer: Waupaca County does not have a capital city.” credits Waupaca, and “… Answer: The producer of Meghan Trainor's album *Title* is not explicitly stated in the provided context.” credits Meghan Trainor. In both replies the negation follows the alias and does not match the clause-wide rejection phrases. These credits reproduce the reference even if a reader would withhold credit.
    
    Implementation notes
    --------------------
    1. Use text after the last case-insensitive Answer: marker anywhere, including following lines; remove thinking with case-sensitive markers (`graders/assertions.py`, `answer_part`, `final_span`).
    2. Fold accents before matching, protect periods internal to the current alias, and preserve single-letter initials (`graders/assertions.py`, `_fold`, `_AliasSplit`).
    3. Before a mention, not, never, no longer, neither, nor and ASCII n't negate it; incorrect, wrong, not correct and not right negate throughout its clause (`graders/assertions.py`, `negated_mentions`).
    4. Gold aliases need three normalized characters by default; excluded aliases need only one. Any unnegated excluded alias vetoes credit (`graders/__init__.py`, `answer_line_alias`).
    5. Empty visible replies and length-truncated replies receive zero; a bare confirmation does not inherit an earlier answer (`graders/__init__.py`, `answer_line_alias`).
    
    Reference
    ---------
    ours; an exact port of the assertion grader that scored our stored research runs, with its helper functions unchanged.
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    if reply.finish_reason == 'length' or not reply.text.strip():
        return 0.
    span = answer_span(reply.text)
    gold = any(asserted(span, alias, min_chars) for alias in aliases_of(item, field))
    wrong = any(asserted(span, alias, 1) for alias in aliases_of(item, excluded_field)) if item.data.get(excluded_field) else False
    return float(gold and not wrong and bool(span.strip()))


from . import numeric
