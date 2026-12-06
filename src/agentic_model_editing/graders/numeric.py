"""Built-ins: docs/builtins/math.final_number.md.

References are in each component docstring; next read catalogue.py.
"""
import re
from ..registry import grader

NUMBER = r'-?\d[\d,]*\.?\d*'
STATED = re.compile(r'(?i)(?:answer\s*(?:is|:)|####|final answer\s*(?:is)?:?)\s*\**\s*\\?\$?\s*(-?\d[\d,]*\.?\d*)')
DECORATION = re.compile(r'\\text\{[^{}]*\}|\\[$%,! ]')


def answer_part(text):
    """The text after the last closing think tag, or the whole reply when there is none."""
    return text.rsplit('</think>', 1)[-1]


def last_boxed(text):
    """The content of the last \\boxed{...} whose braces balance, or None; one pass, so a long reply stays cheap."""
    open_braces, found = [], None           # for every open brace: where a boxed answer starts, or None
    for match in re.finditer(r'\\boxed\{|[{}]', text):
        if match.group() != '}':
            open_braces.append(match.end() if match.group() != '{' else None)
        elif open_braces:
            start = open_braces.pop()
            if start is not None and (found is None or start > found[0]):
                found = (start, match.start())
    return None if found is None else text[found[0]:found[1]]


def boxed_number(content):
    """The single number of a boxed answer once units and spacing are removed; otherwise the content as it is."""
    plain = DECORATION.sub('', content)
    numbers = re.findall(NUMBER, plain)
    return numbers[0] if len(numbers) == 1 and not re.search(r'[=+*/^\\]', plain) else content


def predicted_number(text):
    """The reply's final number as text: the last boxed answer, else the last stated answer, else the last number."""
    part = answer_part(text)
    boxed = last_boxed(part)
    if boxed is not None and re.search(r'\d', boxed):
        return boxed_number(boxed)
    stated = STATED.findall(part)
    if stated:
        return stated[-1]
    numbers = re.findall(NUMBER, part)
    return numbers[-1].rstrip('.') if numbers else None


def as_number(text):
    """Read a number written with optional thousands commas; None when it does not parse."""
    try:
        return float(str(text).replace(',', ''))
    except ValueError:
        return None


@grader('math.final_number', '1-A')
def final_number(item, reply, require_finish: bool = True):
    r"""Credit a reply whose final number equals the gold number. The final number is read from the last boxed answer, else from the last stated answer, else it is the last number after any thinking block. For example, a reply ending in \boxed{18} earns credit when the gold answer is 18, and a reply cut off at the token limit earns none.

    What it does
    ------------
    Credit a reply whose final number equals the gold number. The final number is read from the last boxed answer, else from the last stated answer, else it is the last number after any thinking block. For example, a reply ending in \boxed{18} earns credit when the gold answer is 18, and a reply cut off at the token limit earns none.

    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It needs no model.

    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing import Item, Reply
    grade = get('math.final_number').call
    item = Item('sample', 'group', {}, '1,234')
    print(grade(item, Reply('<think>Maybe 99?</think>12 times 100 is 1200, plus 34. \\boxed{1234\\text{ apples}}')))
    print(grade(item, Reply('The answer is 1,234.')), grade(item, Reply('So we get 1234', 'length')))
    ```

    Parameters
    ----------
    require_finish: Give no credit to a reply that did not end by itself (finish reason other than eos).

    Placebo
    -------
    Read-only measurements and graders have no intervention placebo; compare policies using the referee.

    When not to use it
    ------------------
    Do not use it for answers that are not one number: a fraction such as \frac{1}{2}, an expression, an equation or a unit conversion earns no credit even when it is right, and with no boxed or stated answer the last number in the reply is taken, whatever it refers to. A problem that ends replies with stop strings needs require_finish=false, because such a reply does not finish with eos.

    Implementation notes
    --------------------
    1. With require_finish, any finish reason but eos scores 0: a reply cut at the token limit, a stop string or an abstention (`graders/numeric.py`, `final_number`).
    2. Only the text after the last closing think tag is read, so a number inside a thinking block never counts (`graders/numeric.py`, `answer_part`).
    3. The last \boxed{...} with balanced braces is used when it holds a digit; a single number inside it is taken after removing \text{...}, \$, \%, \,, \! and backslash-space, unless one of = + * / ^ \ remains, in which case the boxed text is kept whole (`graders/numeric.py`, `last_boxed`, `boxed_number`).
    4. Otherwise the last match after "answer is", "answer:", "####" or "final answer" is used, and otherwise the last number in the text, without a trailing period (`graders/numeric.py`, `predicted_number`).
    5. Commas are removed from prediction and gold; credit needs both to parse and to differ by less than 1e-6 (`graders/numeric.py`, `as_number`, `final_number`).

    Reference
    ---------
    ours; the boxed-answer and "####" conventions are those of GSM8K-style arithmetic benchmarks.

    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    if require_finish and reply.finish_reason != 'eos':
        return 0.
    predicted, gold = as_number(predicted_number(reply.text)), as_number(item.gold)
    return float(predicted is not None and gold is not None and abs(predicted - gold) < 1e-6)
