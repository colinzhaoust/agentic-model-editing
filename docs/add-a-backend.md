# Add a backend

A backend turns a model into a Subject: generation and reads cost passes, and every edit can be undone. This complete plugin wraps the deterministic model so you can check the interface before adding model-loading code.

```python
# tested
from agentic_model_editing import backend
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.checks import check_backend

@backend('example.adapter', version='1-A')
def adapter(seed, meter, model: str = ''):
    """Construct a subject; model is an optional local identifier."""
    return FakeSubject(seed=seed, meter=meter)

check_backend(adapter).assert_ok()
print('backend checked')
```

```text
backend checked
```

Save the plugin as `adapter.py`. Run `ame run --plugin adapter.py --model example.adapter --controller null` or use `subject: {"backend": "example.adapter"}` in JSON. `--model example.adapter:LOCAL_ID` passes `model="LOCAL_ID"` to the factory. All other settings come from typed parameters after `seed, meter`; unknown arguments are rejected before loading the model. No runner changes are needed.

`ame new backend my.backend` writes a working plugin and its unittest. Run `ame check my_backend.py`, then the generated test. For a backend requiring local weights, call `check_backend('my.backend', args={'model': 'LOCAL_ID'})` or pass a constructed `subject=`. Without required settings the checker reports a warning and does not load anything. `ame check --all --backend hf:MODEL` checks the selected local subject; the ordinary CPU suite downloads nothing.

Implement every method and attribute in [Subject](reference.md#subject). `check_backend` checks their presence, one pass per `generate`, `read_residual`, `read_hidden_state`, `read_hidden_states` and `read_logits`, finite shapes, repeatable greedy replies, and zero-cost edit construction. `read_hidden_states(prompts, layers)` reads several layers in one forward and returns a `LayerReads` (`from agentic_model_editing.subject import LayerReads`); the checker requires each layer of it to equal the single-layer read exactly, at the cost of one pass, with the fingerprint unchanged. It checks each edit factory with push/pop, the edited context and clear; the factories include `set_chat_template(args)`, which `EditStack` supplies (it merges the arguments into `chat_template_args` until popped; render with them if your model has a template), and `edit_weights(layer, vector, strength, columns=None)`, which removes a direction from the MLP output matrix of a layer and must restore the saved values on undo. A backend with no such matrix raises `ValueError` there and says why. A fingerprint must include every state that can affect a reply, and it must differ while a weight edit is applied even when the changed values are few. Optional `record_config()` and `runtime_libraries` attributes supply effective settings and library versions for results.

The three likeliest mistakes:

- Creating a fresh meter inside the backend loses the run's budget. Retain the meter passed to the factory and charge before forwarding.
- Returning token-by-channel activations changes the public shape. Return one last-token vector of `d_model` numbers per prompt; hidden-state reads use the documented one-based convention. For several layers, fill a `LayerReads` with `put(layer, index, vector)` instead of building nested lists: it keeps one flat typed array per layer, which is what makes a read of every layer of a real model fit in memory.
- Restoring weights but leaving a hook, dtype, buffer or prompt setting behind changes the next experiment. Include these in the fingerprint and restore them in the undo callback.

## Contribution checklist

- Run `ame check my.backend --plugin my_backend.py` (substitute your backend's name and file).
- Run `python -m unittest discover -s tests -t .` for regression evidence.
- Run `make check` for compilation, CPU tests, documentation and catalogue checks. It needs only the standard
  library. A check it cannot make is printed as a line starting with `SKIP`, with the reason, and listed again
  at the end beside the count of skipped tests for each reason.
- If you changed an image or what it is drawn from (its data, its script, the palette), install
  `assets/REQUIREMENTS-figures.txt` and draw it again with its script; that writes the image and its entry in
  `assets/drawn_record.json` together. `make check` hashes the recorded inputs and images
  (`python assets/drawn_record.py --check`, no plotting library), so a change without a redraw fails it. The
  redraw checks are `python related_work/render_map.py --check` (part of `make check`, printed as `SKIP` without
  the libraries), `python assets/make_overview.py --check`, `python analysis/make_figures.py --check` and
  `python assets/make_sketches.py --check` (which also needs the sketch font). They compare bytes only where
  the images were drawn; `docs/testing.md` gives their exit codes.
- Run `make test-torch` if the change affects model execution and the optional dependencies are installed.
- Run `python scripts/generate_catalogue.py --check` to verify component documentation.
- Run `python -m unittest tests.docs.test_upkeep` to verify version, boundaries and public API documentation.
- Run `ame report RUN_DIRECTORY` to validate any result you submit.
