"""Built-ins: docs/builtins/weights.remove_direction.md.

References are in each component docstring; next read catalogue.py.
"""
from ..registry import tool
from ..params import Param


@tool('weights.remove_direction', '1-A', kind='edit', placebo='random_direction', neutral={'strength': 0.0},
      example={'vector': [1.0] + [0.0] * 11, 'layer': 1, 'columns': [0]})
def remove_direction(subject, vector: list[float], layer: int = Param(ge=0, doc='Zero-based decoder layer whose MLP output matrix is edited.'), strength: float = Param(1.0, ge=-100, le=100, doc='1 removes the component along the direction; more than 1 writes against it; zero is neutral.'), columns: list[int] = None):
    r"""Remove one direction from what a layer's MLP writes into the residual stream, by changing the weights themselves. The edit acts on the MLP output matrix, in every column or in the chosen ones, and undo puts the original values back. For example, remove a fitted direction from 64 hidden units of one layer and compare the edited model with the same edit along a random direction.

    What it does
    ------------
    Remove one direction from what a layer's MLP writes into the residual stream, by changing the weights themselves. The edit acts on the MLP output matrix, in every column or in the chosen ones, and undo puts the original values back. For example, remove a fitted direction from 64 hidden units of one layer and compare the edited model with the same edit along a random direction.

    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend, whose layer 1 holds two hidden units that cancel until one of them is edited: the unedited reply is A, the edited reply is B.

    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    subject = FakeSubject()
    args = {'vector': [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 'layer': 1, 'strength': 1.0, 'columns': [0]}
    value = get('weights.remove_direction').call(subject, **args)
    print(subject.generate(['signal B strength 2 habit'])[0].text)
    with subject.edited(value):
        print(subject.generate(['signal B strength 2 habit'])[0].text)
    ```

    Parameters
    ----------
    vector: Direction with one finite entry per residual channel; only its orientation matters, and all zeros is refused.
    layer: Layer index; see Implementation notes for this component’s convention.
    strength: Multiple of the component along the direction that is subtracted; zero is neutral.
    columns: Hidden units (columns of the matrix) to edit; null edits every column, and an empty list is refused.

    Placebo
    -------
    A seeded random direction of the same norm, with the layer, the columns and the strength kept. This holds the size and the place of the weight change fixed and changes only which direction is removed.

    When not to use it
    ------------------
    Do not use it where the edit should reach only some inputs: the weights change for every prompt, at every position and for every later read, and the edit is gated only when a route selects the leaf that holds it. Do not read a mechanism from one weight edit without the random-direction placebo, since removing any direction from the same columns also moves the model. The edit lasts only while it is on the stack; it is not a way to save a changed checkpoint.

    Implementation notes
    --------------------
    1. The matrix is the linear map whose output is added to the residual stream, of shape [d_model, m]; layer is a zero-based decoder block (`backends/hf.py`, `find_mlp_output`).
    2. With u the unit vector in float32 and w = u @ W.float(), each chosen column j becomes W[:, j] - strength * u * w[j], cast back to the dtype of W (`backends/hf.py`, `remove_direction`).
    3. Columns are sorted and deduplicated; out-of-range or non-integer columns, a wrong vector length, an all-zero vector and an empty column list raise ValueError before anything is written, and strength 0 writes nothing at all (`subject.py`, `weight_arguments`; `backends/hf.py`, `HFSubject.edit_weights`).
    4. With columns left out, a bias b of the same module also loses its component: b - strength * u * (u @ b) (`backends/hf.py`, `remove_direction`).
    5. Undo writes the saved original values back and compares their bytes; an applied edit is listed in the fingerprint, so an unrestored matrix cannot pass for the baseline (`backends/hf.py`, `HFSubject.edit_weights`, `HFSubject._fingerprint_state`).
    6. GPT-2's Conv1D keeps the transpose and is edited through a transposed view; a block with no matrix of shape [d_model, m] is refused (`backends/hf.py`, `find_mlp_output`).
    7. The toy model has a two-column matrix per layer and no bias; its unedited columns cancel, so only a column subset has an effect there (`backends/fake.py`, `FakeSubject.edit_weights`).
    8. The placebo draws a random direction of the same norm and keeps layer, columns and strength (`policy.py`, `placebo_policy`).

    Reference
    ---------
    Takehi et al. 2026, Sparks of Weight-Space Programming (the masked directional writer edit); Arditi et al. 2024, Refusal in Language Models Is Mediated by a Single Direction, for directional ablation. The operation is implemented here; neither work's experiment is reproduced.

    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    return subject.edit_weights(layer, vector, strength, columns)
