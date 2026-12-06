"""Built-ins: docs/builtins/fake.md, docs/builtins/hf.md.

Registered adapter factories with lazy model imports; next read docs/add-a-backend.md.
"""
from ..registry import backend


@backend('fake')
def fake_backend(seed, meter, model_name: str = None):
    """Construct the dependency-free deterministic residual subject.

    What it does
    ------------
    Construct a deterministic residual subject with a planted attention defect. For example, use it to check an edit's undo callback without loading weights.

    Use it
    ------
    ```python
    # tested
    from agentic_model_editing.runner import make_subject
    subject = make_subject({'backend': 'fake'}, 0, 25)
    print(subject.d_model)
    ```

    Parameters
    ----------
    model_name: Optional public identifier for records.

    Placebo
    -------
    A backend supplies primitives; each edit tool declares its placebo.

    When not to use it
    ------------------
    Its planted defect and twelve channels do not establish behavior on a language model.

    Implementation notes
    --------------------
    1. Forward the runner's seed and meter into the subject (`backends/__init__.py`, `fake_backend`).
    2. Construct weights in the standard library (`backends/fake.py`, `FakeSubject`).
    3. Record the fixed revision `v1`, the suffix of the name `toy-residual-v1`; it changes only with the toy's forward pass, so two toy runs can be compared (`backends/fake.py`, `FakeSubject.revision`).
    4. Each layer has a two-column MLP output matrix for weight edits; unedited, its columns cancel and it writes nothing, so the toy's numbers are those of the model without it (`backends/fake.py`, `FakeSubject._fresh_mlp`, `FakeSubject.edit_weights`).
    5. Decoding settings are accepted and ignored, and the one chat-template argument the toy reads is `focus` (`backends/fake.py`, `FakeSubject.generate`, `FakeSubject._forward`).

    Reference
    ---------
    ours

    Our numbers
    -----------
    Synthetic checks only; no language-model performance claim.
    """
    from .fake import FakeSubject
    subject = FakeSubject(seed, meter)
    if model_name:
        subject.model_name = model_name
    return subject


@backend('hf')
def hf_backend(seed, meter, model: str, model_name: str = None, dtype: str = 'bfloat16',
               device: str = 'auto', revision: str = None, chat: bool = True,
               decoding: dict = None, chat_template_args: dict = None,
               batch_size: int = 16, local_files_only: bool = True):
    """Construct a local decoder with metered reads and reversible activation hooks.

    What it does
    ------------
    Load a local decoder and expose generation, activation reads and reversible edits. For example, point a run at an already cached checkpoint and keep its revision in the result.

    Use it
    ------
    Inspect settings without loading weights:

    ```python
    # tested
    from agentic_model_editing.registry import get
    print(get('hf').schema['required'])
    ```

    Parameters
    ----------
    model: Local checkpoint path or cached model identifier.
    model_name: Public identifier for portable records.
    dtype: Precision used to load weights.
    device: Device name or auto.
    revision: Pinned checkpoint revision, when known.
    chat: Apply the tokenizer's chat template.
    decoding: Generation settings; greedy decoding by default. The backend itself handles seed and presence_penalty.
    chat_template_args: Template arguments such as a pinned date_string.
    batch_size: Positive maximum examples per internal batch.
    local_files_only: Refuse downloads when true.

    Placebo
    -------
    The adapter provides primitives; compare each committed policy with its declared placebo.

    When not to use it
    ------------------
    Unsupported decoder layouts or head geometry must pass doctor checks before an experiment can be trusted.

    Implementation notes
    --------------------
    1. Import optional model libraries only on construction (`backends/hf.py`, `libraries`).
    2. Pass the supplied meter through to every public model call (`backends/__init__.py`, `hf_backend`).
    3. With do_sample on, seed torch before each internal batch from the seed and that batch's rendered prompts; without a seed, use 0 (`backends/hf.py`, `batch_seed`, `HFSubject.effective_decoding`).
    4. Subtract presence_penalty from the score of every token the reply has already produced, before temperature, top-k and top-p (`backends/hf.py`, `PresencePenalty`).
    5. Edit weights in place in the MLP output matrix of a block and restore the saved values on undo (`backends/hf.py`, `find_mlp_output`, `remove_direction`).

    Reference
    ---------
    Hugging Face Transformers decoder interface

    Our numbers
    -----------
    See the model-check records for measured architecture support; adapter support is not evidence of an edit gain.
    """
    from .hf import HFSubject
    if batch_size < 1:
        raise ValueError('subject.batch_size must be positive')
    return HFSubject(model, meter=meter, model_name=model_name, dtype=dtype, device=device,
                     revision=revision, chat=chat, decoding=decoding, chat_template_args=chat_template_args,
                     batch_size=batch_size, local_files_only=local_files_only)
