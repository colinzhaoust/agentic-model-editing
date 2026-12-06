# external

[controller source](../../src/agentic_model_editing/controllers/__init__.py) · function `external` · version 1-A

## What it does

Provide a controller entry point for an interactive client. A client uses the session protocol to read public examples, try policies, commit a choice and request confirmation. For example, an agent can send evaluate and commit requests through ame serve.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.

```python
# tested
from agentic_model_editing.registry import get
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing import PassMeter, Session
session = Session(FakeSubject(meter=PassMeter(25)), get('toy.habit').call())
get('external').call(session, **{})
from agentic_model_editing.display import number; print('score:', number(session.result['mean']))
print('policy:', 'route' if isinstance(session.committed, dict) else [step['tool'] for step in session.committed])
```

```text
score: 0.600
policy: []
```

## Parameters

No configurable parameters.

## Placebo

The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.

## When not to use it

Do not select external with ame run expecting it to launch an agent: its direct-call fallback commits identity. Use ame serve for an interactive loop, and stop sending actions after confirmation closes the session.

## Implementation notes

1. The direct-call body commits an empty policy and confirms (`controllers/__init__.py`, `external`).
2. Interactive actions are parsed one JSON line at a time (`serve.py`, `serve`).
3. Only practice and dev items are exposed to the client; confirm runs the sealed handler (`session.py`, `Session.confirm`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
