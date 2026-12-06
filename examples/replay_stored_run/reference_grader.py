"""Frozen copy of the research grader's helpers, for independent diagnostics; next read grader_parity.py.

Only import wiring is adapted. Keep this snapshot unchanged when changing the
framework grader; the tests compare it against explicit branch expectations.
"""
import re
import unicodedata
from typing import Iterable, Tuple
from types import SimpleNamespace

MIN_ALIAS_CHARS = 3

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

_ANSWER = re.compile(r"answer\s*:", re.I)

def final_span(text: str) -> Tuple[str, bool]:
    """(the text after the last `Answer:`, True) or (the whole reply, False) when there is none."""
    last = None
    for last in _ANSWER.finditer(text):
        pass
    return (text[last.end():], True) if last else (text, False)

PB = SimpleNamespace(normalize=normalize, alias_match=alias_match, answer_part=answer_part, final_span=final_span)

_SPLIT = re.compile(r"[.!?;,\r\n]|\bbut\b", re.I)

_BEFORE = re.compile(r"\b(?:not|never|no\s+longer|neither|nor)\b|n't\b", re.I)

_ANYWHERE = re.compile(r"\b(?:incorrect|wrong|not\s+correct|not\s+right)\b", re.I)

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
        normalized = PB.normalize(clause)
        # Map the frozen normalized text back to positions before each mention.
        positions = []
        for token in re.finditer(r"\w+", lower):
            if positions:
                positions.append(token.start())
            positions.extend(range(token.start(), token.end()))
        hits = set()
        for alias in aliases:
            if not PB.alias_match(clause, [alias], min_chars):
                continue
            name = PB.normalize(alias)
            hits.update((m.start(), m.end()) for m in
                        re.finditer(rf"\b{re.escape(name)}\b", normalized))
        for start, _ in sorted(hits):
            prefix = lower[:positions[start]]
            out.append(bool(_ANYWHERE.search(lower) or _BEFORE.search(prefix)))
    return out

V2 = SimpleNamespace(clauses=clauses, negated_mentions=negated_mentions)

_SPLIT_V31 = re.compile(r"(?<![^A-Za-z0-9][A-Za-z])(?<!^[A-Za-z])\.|[!?;,\r\n]|\bbut\b", re.I)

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
        
        protected = set()
        if "." in self.alias and PB.alias_match(text, [self.alias], self.min_chars):
            lower = text.lower()
            positions = []
            for token in re.finditer(r"\w+", lower):
                if positions:
                    positions.append(token.start())
                positions.extend(range(token.start(), token.end()))
            for hit in re.finditer(rf"\b{re.escape(PB.normalize(self.alias))}\b", PB.normalize(text)):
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
            for flag in V2.negated_mentions(text, [folded], min_chars, split=_AliasSplit(folded, min_chars))]

def popqa_verdict_v3(dataset, item, reply, finish, turn=2, *, version="3.2"):
    
    if dataset != "popqa" or turn not in (1, 2):
        raise ValueError("v3 requires popqa and turn 1 or 2")
    if version not in ("3.1", "3.2"):
        raise ValueError("v3 version must be 3.1 or 3.2")
    text = PB.answer_part(reply)
    # Turn 1 uses the whole visible answer, exactly as the frozen turn-1 grader.
    span = text if turn == 1 else PB.final_span(text)[0]
    mentions = _negated_mentions_v32 if version == "3.2" else (
        lambda text, aliases, min_chars=3: V2.negated_mentions(text, aliases, min_chars, split=_SPLIT_V31))
    gold = any(not x for x in mentions(span, item["aliases"]))
    wrong = turn == 2 and any(not x for x in mentions(span, [item["y_w"]], 1))
    cut, empty = finish == "length", not text.strip()
    return dict(gold_asserted=gold, wrong_asserted=bool(wrong), cut=cut, empty=empty,
                ok_v3=bool(gold and not wrong and not cut and not empty))

def diagnostics(item, text, finish):
    """Explain the frozen side without calling the framework implementation."""
    aliases = item.data.get('credited_aliases', [])
    aliases = [aliases] if isinstance(aliases, str) else aliases
    excluded = item.data.get('not_assert', [])
    excluded = [excluded] if isinstance(excluded, str) else excluded
    span = final_span(answer_part(text))[0]
    rows = []
    for kind, values, minimum in (('gold', aliases, 3), ('excluded', excluded, 1)):
        for alias in values:
            parts = clauses(_fold(span), _AliasSplit(_fold(alias), minimum))
            flags = _negated_mentions_v32(span, [alias], minimum)
            rows.append(dict(kind=kind, alias=alias, clauses=parts, negated=flags,
                             mentions=mention_details(span, alias, minimum),
                             rule='unnegated mention' if False in flags else
                             'all mentions negated' if flags else 'no matching mention'))
    gold = any(r['kind'] == 'gold' and False in r['negated'] for r in rows)
    wrong = any(r['kind'] == 'excluded' and False in r['negated'] for r in rows)
    return dict(aliases=rows, gold_asserted=gold, wrong_asserted=wrong,
                cut=finish == 'length', empty=not answer_part(text).strip(),
                credit=float(gold and not wrong and finish != 'length' and bool(answer_part(text).strip())))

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

