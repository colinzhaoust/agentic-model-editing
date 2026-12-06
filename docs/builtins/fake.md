# fake

[backend source](../../src/agentic_model_editing/backends/__init__.py) · function `fake_backend` · version 1-A

## What it does

Construct a deterministic residual subject with a planted attention defect. For example, use it to check an edit's undo callback without loading weights.

## Use it

```python
# tested
from agentic_model_editing.runner import make_subject
subject = make_subject({'backend': 'fake'}, 0, 25)
print(subject.d_model)
```

```text
12
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
model_name | string / null | none |  | Optional public identifier for records.

## Placebo

A backend supplies primitives; each edit tool declares its placebo.

## When not to use it

Its planted defect and twelve channels do not establish behavior on a language model.

## Implementation notes

1. Forward the runner's seed and meter into the subject (`backends/__init__.py`, `fake_backend`).
2. Construct weights in the standard library (`backends/fake.py`, `FakeSubject`).
3. Record the fixed revision `v1`, the suffix of the name `toy-residual-v1`; it changes only with the toy's forward pass, so two toy runs can be compared (`backends/fake.py`, `FakeSubject.revision`).
4. Each layer has a two-column MLP output matrix for weight edits; unedited, its columns cancel and it writes nothing, so the toy's numbers are those of the model without it (`backends/fake.py`, `FakeSubject._fresh_mlp`, `FakeSubject.edit_weights`).
5. Decoding settings are accepted and ignored, and the one chat-template argument the toy reads is `focus` (`backends/fake.py`, `FakeSubject.generate`, `FakeSubject._forward`).

## Reference

ours

## Our numbers

Synthetic checks only; no language-model performance claim.

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
