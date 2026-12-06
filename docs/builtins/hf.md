# hf

[backend source](../../src/agentic_model_editing/backends/__init__.py) · function `hf_backend` · version 1-A

## What it does

Load a local decoder and expose generation, activation reads and reversible edits. For example, point a run at an already cached checkpoint and keep its revision in the result.

## Use it

Inspect settings without loading weights:

```python
# tested
from agentic_model_editing.registry import get
print(get('hf').schema['required'])
```

```text
['model']
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
model | string | required |  | Local checkpoint path or cached model identifier.
model_name | string / null | none |  | Public identifier for portable records.
dtype | string | `bfloat16` |  | Precision used to load weights.
device | string | `auto` |  | Device name or auto.
revision | string / null | none |  | Pinned checkpoint revision, when known.
chat | boolean | `true` |  | Apply the tokenizer's chat template.
decoding | object / null | none |  | Generation settings; greedy decoding by default. The backend itself handles seed and presence_penalty.
chat_template_args | object / null | none |  | Template arguments such as a pinned date_string.
batch_size | integer | `16` |  | Positive maximum examples per internal batch.
local_files_only | boolean | `true` |  | Refuse downloads when true.

## Placebo

The adapter provides primitives; compare each committed policy with its declared placebo.

## When not to use it

Unsupported decoder layouts or head geometry must pass doctor checks before an experiment can be trusted.

## Implementation notes

1. Import optional model libraries only on construction (`backends/hf.py`, `libraries`).
2. Pass the supplied meter through to every public model call (`backends/__init__.py`, `hf_backend`).
3. With do_sample on, seed torch before each internal batch from the seed and that batch's rendered prompts; without a seed, use 0 (`backends/hf.py`, `batch_seed`, `HFSubject.effective_decoding`).
4. Subtract presence_penalty from the score of every token the reply has already produced, before temperature, top-k and top-p (`backends/hf.py`, `PresencePenalty`).
5. Edit weights in place in the MLP output matrix of a block and restore the saved values on undo (`backends/hf.py`, `find_mlp_output`, `remove_direction`).

## Reference

Hugging Face Transformers decoder interface

## Our numbers

See the model-check records for measured architecture support; adapter support is not evidence of an edit gain.

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
