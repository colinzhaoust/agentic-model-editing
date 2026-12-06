"""Frozen alias assertion rules; next read graders/__init__.py.

Port of the grader that scored our stored research runs. Keep even counterintuitive verdicts: this
module reproduces stored credits rather than judging semantic correctness.
"""
import re
import unicodedata
from typing import Iterable, Tuple

MIN_ALIAS_CHARS = 3
_SPLIT = re.compile(r"[.!?;,\r\n]|\bbut\b", re.I)
_BEFORE = re.compile(r"\b(?:not|never|no\s+longer|neither|nor)\b|n't\b", re.I)
_ANYWHERE = re.compile(r"\b(?:incorrect|wrong|not\s+correct|not\s+right)\b", re.I)
_ANSWER = re.compile(r"answer\s*:", re.I)
_SPLIT_V31 = re.compile(r"(?<![^A-Za-z0-9][A-Za-z])(?<!^[A-Za-z])\.|[!?;,\r\n]|\bbut\b", re.I)

def normalize(s: str) -> str:
    """sru/scoring.py `_normalize` @ 36974db: lower-case, punctuation -> space, whitespace collapsed."""
    s = re.sub(r"[^\w\s]", " ", str(s).lower())
    return re.sub(r"\s+", " ", s).strip()

def alias_match(pred: str, aliases: Iterable[str], min_chars: int = MIN_ALIAS_CHARS) -> bool:
    """sru/scoring.py `alias_match` @ 36974db: a gold alias (>= 3 characters after normalisation) occurs with word
    boundaries anywhere in the normalised reply. (min_chars is ours: 1 when the string is y_w, not a gold alias.)"""
    p = normalize(pred or "")
    if not p:
        return False
    for a in aliases:
        na = normalize(a)
        if len(na) < min_chars:
            continue
        if re.search(rf"\b{re.escape(na)}\b", p):
            return True
    return False

def answer_part(text: str) -> str:
    """The reply after any think block (thinking arms); a think block that never closes leaves no reply."""
    text = text or ""
    if "</think>" in text:
        return text.rsplit("</think>", 1)[1]
    if "<think>" in text:
        return text.split("<think>", 1)[0]
    return text

def final_span(text: str) -> Tuple[str, bool]:
    """(the text after the last `Answer:`, True) or (the whole reply, False) when there is none."""
    last = None
    for last in _ANSWER.finditer(text):
        pass
    return (text[last.end():], True) if last else (text, False)

def clauses(text: str, split=None) -> list[str]:
    """Split at the specified punctuation and the whole word 'but'. `split` (a compiled pattern) replaces the frozen
    splitter; None keeps it (v2 and every older caller)."""
    return [part.strip() for part in (split or _SPLIT).split(text) if part.strip()]

def negated_mentions(text: str, aliases, min_chars: int = 3, split=None) -> list[bool]:
    """One negation flag per matched alias occurrence, in clause order.

    An empty list means no mention. Overlapping aliases may each contribute a
    flag. This does not change the all-negated or any-unnegated decisions.
    """

    if isinstance(aliases, str):
        aliases = [aliases]
    aliases = list(aliases)
    out = []
    for clause in clauses(text, split):
        lower = clause.lower()
        normalized = normalize(clause)
        # Map the frozen normalized text back to positions before each mention.
        positions = []
        for token in re.finditer(r"\w+", lower):
            if positions:
                positions.append(token.start())
            positions.extend(range(token.start(), token.end()))
        hits = set()
        for alias in aliases:
            if not alias_match(clause, [alias], min_chars):
                continue
            name = normalize(alias)
            hits.update((m.start(), m.end()) for m in
                        re.finditer(rf"\b{re.escape(name)}\b", normalized))
        for start, _ in sorted(hits):
            prefix = lower[:positions[start]]
            out.append(bool(_ANYWHERE.search(lower) or _BEFORE.search(prefix)))
    return out

def _fold(text):
    return "".join(c for c in unicodedata.normalize("NFKD", str(text)) if not unicodedata.combining(c))

class _AliasSplit:
    """Keep internal mention periods; leave other v3.1 clause boundaries intact.

    Positions use the frozen matcher's normalized word sequence, so punctuation
    and whitespace variants keep matching. A trailing alias period can still end
    a sentence: only periods between the mention's first and last word are hidden.
    Protection is local to the alias being tested, never to another gold alias.
    """
    def __init__(self, alias, min_chars):
        self.alias, self.min_chars = alias, min_chars

    def split(self, text):
        """Protect periods inside this alias while retaining other clause boundaries."""
        protected = set()
        if "." in self.alias and alias_match(text, [self.alias], self.min_chars):
            lower = text.lower()
            positions = []
            for token in re.finditer(r"\w+", lower):
                if positions:
                    positions.append(token.start())
                positions.extend(range(token.start(), token.end()))
            for hit in re.finditer(rf"\b{re.escape(normalize(self.alias))}\b", normalize(text)):
                protected.update(i for i in range(positions[hit.start()], positions[hit.end() - 1] + 1)
                                 if lower[i] == ".")
        parts, start = [], 0
        for boundary in _SPLIT_V31.finditer(text):
            if boundary.start() not in protected:
                parts.append(text[start:boundary.start()])
                start = boundary.end()
        return parts + [text[start:]]

def _negated_mentions_v32(text, aliases, min_chars=3):
    aliases = [aliases] if isinstance(aliases, str) else aliases
    text = _fold(text)
    return [flag for alias in aliases for folded in [_fold(alias)]
            for flag in negated_mentions(text, [folded], min_chars, split=_AliasSplit(folded, min_chars))]


def explain(text, aliases, excluded=(), finish='eos', min_chars=3):
    """Expose clause splits and fired rules for each alias, plus the final verdict."""
    visible = answer_part(text)
    span, marked = final_span(visible)
    details = []
    for kind, values, minimum in (('gold', aliases, min_chars), ('excluded', excluded, 1)):
        for alias in values:
            folded = _fold(alias)
            split = _AliasSplit(folded, minimum)
            parts = clauses(_fold(span), split)
            flags = negated_mentions(_fold(span), [folded], minimum, split)
            details.append(dict(kind=kind, alias=alias, clauses=parts, negated=flags,
                                mentions=mention_details(span, alias, minimum),
                                rule='unnegated mention' if False in flags else
                                'all mentions negated' if flags else 'no matching mention'))
    gold = any(d['kind'] == 'gold' and False in d['negated'] for d in details)
    wrong = any(d['kind'] == 'excluded' and False in d['negated'] for d in details)
    return dict(marked=marked, aliases=details, gold_asserted=gold, wrong_asserted=wrong,
                cut=finish == 'length', empty=not visible.strip(),
                credit=float(gold and not wrong and finish != 'length' and bool(visible.strip())))

def mention_details(text, alias, min_chars):
    """Name the exact negation cue at each normalized alias occurrence."""
    folded = _fold(alias)
    details = []
    for clause in clauses(_fold(text), _AliasSplit(folded, min_chars)):
        if not alias_match(clause, [folded], min_chars):
            continue
        lower = clause.lower()
        positions = []
        for token in re.finditer(r'\w+', lower):
            if positions:
                positions.append(token.start())
            positions.extend(range(token.start(), token.end()))
        for hit in re.finditer(r'\b' + re.escape(normalize(folded)) + r'\b', normalize(clause)):
            prefix = lower[:positions[hit.start()]]
            anywhere, before = _ANYWHERE.search(lower), _BEFORE.search(prefix)
            details.append(dict(clause=clause, prefix=prefix,
                                rule='clause-wide negation' if anywhere else 'prefix negation' if before else 'unnegated mention',
                                cue=(anywhere or before).group() if anywhere or before else None))
    return details

