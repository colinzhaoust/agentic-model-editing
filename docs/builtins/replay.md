# replay

[controller source](../../src/agentic_model_editing/controllers/__init__.py) · function `replay` · version 1-A

## What it does

Repeat the recorded actions of a framework session and compare each returned value. This checks whether the same data, component versions and settings reproduce the earlier interaction. For example, replay a trajectory containing a read, an evaluation and a committed edit.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.

```python
# tested
from agentic_model_editing.registry import get
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing import PassMeter, Session
session = Session(FakeSubject(meter=PassMeter(25)), get('toy.habit').call())
from pathlib import Path
from tempfile import TemporaryDirectory
with TemporaryDirectory() as directory:
    path = Path(directory) / 'trajectory.jsonl'
    first = Session(FakeSubject(), get('toy.habit').call(), trajectory=path)
    get('null').call(first)
    get('replay').call(session, path=str(path))
from agentic_model_editing.display import number; print('score:', number(session.result['mean']))
print('policy:', 'route' if isinstance(session.committed, dict) else [step['tool'] for step in session.committed])
```

```text
score: 0.600
policy: []
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
path | string | required |  | Path to the original framework trajectory JSONL.

## Placebo

The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.

## When not to use it

Do not use this controller to import an unrelated research harness: use the stored-run replay example and importer for that format. A framework trajectory needs its original result record and matching bindings when run through the runner.

## Implementation notes

1. Read trajectory JSON lines and dispatch only recognized session actions (`controllers/__init__.py`, `replay`).
2. The runner checks source hashes, arguments, data, settings and seed before replay (`runner.py`, `_replay_check`).
3. Compare every recorded result; confirmation is allowed only once (`controllers/__init__.py`, `replay`; `session.py`, `Session.confirm`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
