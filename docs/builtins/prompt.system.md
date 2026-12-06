# prompt.system

[tool source](../../src/agentic_model_editing/tools/__init__.py) · function `system` · version 2-A

## What it does

Add an instruction to the system context while an edit is active. Existing conversation messages are preserved and the previous system edit is restored on removal. For example, request a concise answer before comparing the resulting policy with an activation edit.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.

```python
# tested
from agentic_model_editing.registry import get
from agentic_model_editing.backends.fake import FakeSubject
subject = FakeSubject()
args = {'text': 'Focus'}
value = get('prompt.system').call(subject, **args)
with subject.edited(value):
    print(subject.generate(['signal B strength 2 habit'])[0].text)
```

```text
B
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
text | string | `Focus` |  | System instruction or literal reply opening.

## Placebo

No task-independent matched placebo is available. The referee records its absence and refuses an improvement claim.

## When not to use it

Do not count a system instruction as an internal model intervention or assume that every model supports the same system-role template. This edit has no matched placebo, so its absence remains visible to the referee.

## Implementation notes

1. Append two newlines and the active edit text to an existing system message, otherwise insert one (`backends/hf.py`, `HFSubject._prompt`).
2. Replace the active edit text rather than accumulating successive set_system calls; popping restores it (`subject.py`, `EditStack.set_system`).
3. Copy caller messages before modifying rendered content (`chat.py`, `messages_of`; `backends/hf.py`, `HFSubject._prompt`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

The doctor measured the backend operations used by this tool. These checks establish operation and restoration on the recorded inputs, not an isolated score gain or a component-level checker result.

model and revision | backend checks
--- | ---
Qwen/Qwen3.5-0.8B @ 2fc06364715b967f1860aea9cf38778875588b17 | system effect: PASS; system restoration: PASS
google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | system effect: PASS; system restoration: PASS
unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | system effect: PASS; system restoration: PASS

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
