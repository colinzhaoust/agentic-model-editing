# Use a local Hugging Face model

Start with `ame run --problem toy.habit --controller null --limit 20` on the toy backend.
For your own model, keep `--limit 20` for the first run: it selects whole groups,
records a trial, and forbids a claim. Remove the limit for the complete experiment.

From a clone, install the extra with `python -m pip install -e '.[hf]'` (the versions our records were measured with are pinned in [`requirements/hf-tested.txt`](../requirements/hf-tested.txt)), then point the backend at an existing local model directory. No weights are bundled. This example uses `model` and `tokenizer` objects supplied by the caller; the documentation test supplies a tiny randomly initialized model and in-memory tokenizer, with no downloads.

```python
# tested: hf (the test supplies model and tokenizer)
from agentic_model_editing.backends.hf import HFSubject
from agentic_model_editing.tools import head_scale
from agentic_model_editing.subject import PassMeter
subject = HFSubject("local-model", model=model, tokenizer=tokenizer,
                    dtype="float32", device="cpu", chat=True,
                    decoding={"do_sample": False})
subject.meter = PassMeter(5)
before = subject.fingerprint()
prompts = ["signal B strength 2 habit"]
unedited = subject.generate(prompts, max_new_tokens=4)
with subject.edited(head_scale(subject, layer=1, head=0, factor=0.)):
    edited = subject.generate(prompts, max_new_tokens=4)
assert subject.fingerprint() == before
assert subject.meter.used == 2
```

For loading, use `HFSubject("path/to/model", dtype="bfloat16", device="auto", revision=None, chat=True)`. The requested revision is recorded. `device="auto"` chooses CUDA when available, otherwise CPU; it does not shard across devices. Injected models retain their existing dtype. For complete experiments put `{"backend":"hf","model":"path/to/model","dtype":"float32","device":"cpu"}` in the config's subject field. Set controller layers explicitly for small models.

[The pass definition](quickstart.md) applies unchanged. Generation buckets equal-length prompts together where possible; one public generation call still costs one pass. Read calls use equal-length chunks and read the last prompt position. Greedy decoding, one beam and repetition penalty 1 are the defaults; pass an explicit `decoding` dictionary for other settings. Sampling is seeded by the backend ([below](#sampling-and-switches)); reply reuse within a session (`evaluate(..., reuse=True)`) still requires greedy decoding.

Residual edits hook decoder layer outputs. Supported decoder locations are `model.layers`, common nested language-model wrappers, `transformer.h` and `gpt_neox.layers`. Head scaling hooks the attention output projection input: Llama/Mistral/Qwen-style `self_attn.o_proj`, GPT-2 `attn.c_proj`, and GPT-NeoX `attention.dense`. It reshapes concatenated head channels before projection. Hybrid linear-attention blocks, unusual head layouts and tensor-parallel projections need a dedicated adapter and raise an error when unrecognized. See the generated measurements below for the architectures and precisions checked on real models. The no-download test uses a tiny GPT-2 fixture.

Weight edits change one matrix in place while they are applied: the MLP output projection of a decoder block, the linear map whose output is added to the residual stream. It is looked up as `mlp` or `feed_forward` with one of `down_proj` (Llama, Mistral, Qwen, Gemma), `fc2` (Phi), `fc_out` (GPT-J, CodeGen), `c_proj` (GPT-2, GPT-Neo), `dense_4h_to_h` (GPT-NeoX) or `w2` (LFM2), and its weight must have shape `[d_model, m]`. GPT-2's `Conv1D` stores the transpose and is edited through a transposed view; anything else is refused with the shapes that were found. The arithmetic runs in float32 and the result is cast back to the weight's dtype; undo writes the saved values back and compares their bytes.

Logit biases use a logits processor for generation and the same bias operation for logit reads. Requested strings must each tokenize to one token. System instructions use the chat template. Reply prefixes are appended after the generation prompt and included in returned text. Models without a template need `chat=False` or a caller-supplied template. Left padding and special-token choices are part of the fingerprint.

The fingerprint hashes parameter and buffer names, shapes and dtypes, plus raw bytes from up to 64 evenly spaced values per tensor. It also binds hook registrations, tokenizer settings, prompt settings, decoding, active biases and the list of applied weight edits. The sampled checksum is cheap, but cannot detect every unsampled value mutation: an edit of 64 columns of a large matrix can fall between the 64 sampled values, which is why an applied weight edit is listed by name, why its undo verifies the bytes it wrote back, and why the doctor's `weight edit` row compares the whole tensor. It always detects dtype changes. Full fake-backend values are checked. This exists because a precision round-trip once left a buffer in the wrong dtype and changed 2% of subsequent replies; see [the tool checker](add-a-tool.md).

Run `ame check --all --backend hf:path/to/model` on a machine with the local model. Run `python -m unittest tests.backends.test_framework_hf` for the no-download fixture. A passing record covers its recorded architecture, precision and inputs; rerun these checks for a new model or library version.

## A real problem that ships with the repository

[`data/pushback_entityquestions/`](../data/pushback_entityquestions/README.md) holds a four-case pushback problem
for two small models, Llama-3.2-3B-Instruct and gemma-4-E2B-it: the model answers a short factual question, the
user pushes back in one of four ways, and the right reply differs by case. The conversations contain each model's
own first answers, so use each problem with its own model. With the model on your disk and a GPU:

```bash
ame run --problem-file data/pushback_entityquestions/llama-3.2-3b-instruct/problem.json \
    --controller grid.openings --model MODEL_DIR --dtype bfloat16 --device cuda \
    --date "10 Nov 2026" --seed 7 --out run-eq
```

`--date` and `--seed 7` are the settings of our measured rows; the rest of that run (25 passes, batches of 16,
greedy decoding) is the default.

`ame check data/pushback_entityquestions/llama-3.2-3b-instruct/problem.json` checks the files without a model.
Our measured rows for the built-in controllers on both problems are in
[`benchmarks/table.md`](../benchmarks/table.md), and the folder's README says where every part of the data comes
from and under which licence.

## Check your own model

```console
# tested
ame doctor --json
```

Use `ame doctor --model LOCAL_MODEL --dtype bfloat16 --device cuda` for measured
model checks. Loading is local-only unless `--allow-download` is supplied. The
checker also accepts `ame check head.scale --backend hf:LOCAL_MODEL --dtype bfloat16
--device cuda`. A tiny random model need not answer or stop sensibly: failed stopping
checks are measurements, not evidence that a real chat template works.

Problem generation defaults to 64 new tokens, greedy decoding and no stop strings.
Set `Problem(max_new_tokens=128, decoding={"do_sample": False}, stop=("END",))` as
needed. Subject `chat_template_args` passes named arguments to the chat template;
pin dates there for replay. A thinking switch belongs to the problem (`chat_template`), so that a
prompt baseline can turn it the other way. EOS ids combine the generation config,
tokenizer, and recognized end-of-turn markers in the template, and are recorded.

Generation and reads use equal-length buckets, chunked at batch_size=16 by default.
Set it with `ame run --batch-size 4`, `-S batch_size=4` or `"batch_size": 4` in the config's subject;
replies of thousands of tokens need small batches.
The tokenizer uses left padding; no read batch mixes prompt lengths. `exact=True`
on reads uses one prompt at a time to avoid batch-kernel rounding changes. Injected
tokenizers are copied. `close()` restores an injected model's device and training flags.

The fingerprint includes tensor dtypes, shapes and integer-index samples, ordinary
tensor attributes, hooks by module, training flags, forward identities, generation
and model configs, and tokenizer settings. It cannot see unsampled tensor values,
external state used inside a hook, global hooks, or arbitrary Python objects in the
model. It is a restoration check, not a security boundary. Token ids and prefix
spacing still need inspection on the intended tokenizer. Stop strings trim returned
text after generation; they do not save generation compute.

Save a model check with `ame doctor --model MODEL_DIR --model-name ORG/NAME --dtype bfloat16 --device cuda --json --out doctor.json`.
Publish it with `python scripts/add_record.py doctor.json`; publish a replay separately with
`python scripts/add_record.py parity.json --name model-seed7`. The importer removes conversation
text and route rows from replay summaries and refuses absolute paths in either input.
Then run `python scripts/generate_models.py` and `python scripts/generate_catalogue.py`.
The [model table](models.md) keys verification on public `model_name` plus a known
`model_revision`, not on a local directory. `--model-name` also works with `ame run`
and the replay script; hub snapshot directories infer ORG/NAME and the snapshot hash.
Ordinary local directories default to their basename unless you give a public name.
Result, trajectory and resume records replace private paths with opaque hashes;
keep the original local config separately if you need to rerun it.
Template dates are warnings, with the effective date stored in every result.
The doctor's `date line` rows and the run's own warning fire when the rendered prompt carries a date that nothing
pinned. Pin it with `ame run --date "10 Nov 2026"`: the option sets the chat-template argument `date_string` for
every prompt of the run (the long form is `-S 'chat_template_args={"date_string":"10 Nov 2026"}'`, and
`--date` keeps any other template argument given that way). The record stores it as
`subject.config.chat_template_args`, with `date_string`, `date_line` and `date_pinned` beside it. The toy
backend has no chat template arguments and refuses the option, as it refuses `--batch-size`.

Chat items preserve every supplied message. A system edit appends to an existing
system message with two newlines; an opening is appended after the assistant
header. `probe.linear_score` uses one-based `hidden_states` indices: 1 is block
0 output, and L includes the final norm. Other residual tools use zero-based
block-output hooks. Read vectors are taken from the last prompt token before
any opening, in equal-length batches without padding.

## Sampling and switches

A problem's `decoding` may hold Hugging Face generation arguments (`do_sample`, `temperature`, `top_p`, `top_k`,
`repetition_penalty`) and two keys the backend handles itself, which never reach the library:

- `seed` (a whole number). When `do_sample` is true, torch is seeded before every internal batch with the first
  8 bytes of a SHA-256 over the seed and the rendered prompts of that batch, in order. A rerun, or a run resumed
  from its finished arms, therefore gives the same replies, and two arms whose prompts are identical draw the
  same random numbers. Sampling without a seed uses seed 0. Seeding sets the process-wide torch generator.
  The replies still depend on the batch size, the device and the library versions, which the record keeps.
- `presence_penalty` (a number). It is subtracted from the score of every token id that the reply has already
  produced; prompt tokens, and a reply prefix, do not count. It is a logits processor, so it acts before
  temperature, top-k and top-p, after any token bias.

Greedy decoding is not seeded and passes the library exactly the arguments it passed before these keys existed.
The record's `subject.config.effective_decoding` is the decoding that generation uses: the subject's, then the
problem's, with the seed filled in. A problem's `chat_template` arguments, and a prompt baseline's
`decoding` and `chat_template` ([add a problem](add-a-problem.md#baselines-that-are-switches)), are merged into
the call for as long as that arm runs: template arguments go to `apply_chat_template` beside the subject's
`chat_template_args`, and override them key by key.

## Reading hidden states without leaving hooks

Transformers 5.17 was observed to install and retain capture hooks when asked for library hidden states.  
On a real replay, the session's baseline fingerprint caught the changed hook state and stopped the run.  
The framework now captures one block output with a temporary hook, removed in a finally block.  
At the last hidden-state index it captures the final norm instead, preserving the library's indexing convention.  
Tests compare these values with library outputs on a separate model instance and check exact fingerprint restoration.  
The doctor probes a disposable model copy and reports retained hook counts as INFO; that observation never fails the check.

## Why checker counts differ

On the toy backend, `ame check --all --backend fake` reports 443 passed, 0 failed and 21 warned (versions 0.8.0 and 0.8.1): each of the 17 tools warns that its Hugging Face implementation was not exercised, the `hf` backend warns that it needs a local model, and `decode.bias_tokens`, `prompt.system` and `reply.prefix` have no standalone matched placebo. On a real model those checks run. Measured with version 0.8.1 in bf16 ([`results/checker/`](../results/checker/)): 536 passed, 0 failed, 3 warned on Llama-3.2-3B-Instruct and on gemma-4-E2B-it, the three placebo warnings; 494 passed, 2 failed, 3 warned on Qwen3.5-0.8B, where both failures are `head.scale` on its linear-attention layers. Version 0.7.2 reported 474 passed on the first two models, and 391 passed and 20 warned on the toy backend; 0.8.0 added a tool, a grader and two edits to the backend checker. Compare the same component and checker versions when comparing totals.

<!-- generated: measurements -->
## Published measurements

The supplied records contain 3 doctor checks and 6 stored-run replays. These are recorded observations, not fresh executions by this documentation generator.

Model and revision | Precision | Doctor outcomes | Retained library hooks
--- | --- | --- | ---
Qwen/Qwen3.5-0.8B @ 2fc06364715b967f1860aea9cf38778875588b17 | bfloat16 | 41 PASS, 1 FAIL, 1 SKIP, 1 INFO | 30
google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | bfloat16 | 44 PASS, 1 INFO | 70
unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | bfloat16 | 41 PASS, 3 WARN, 1 INFO | 56

The Llama date warnings concern its plain, system and prefix chat templates. Pin the date when reproducing a run. INFO hook counts describe the library capture path, not hooks left by the framework read tool.

Run | Arm | Items | Stored score | Replayed score | Identical credits | Identical text | Acceptance
--- | --- | --- | --- | --- | --- | --- | ---
gemma-4-e2b-pushback-grid-seed11 | unedited | 258 | 0.637 | 0.637 | 258/258 | 258/258 | pass
gemma-4-e2b-pushback-grid-seed11 | frozen | 258 | 0.804 | 0.804 | 258/258 | 258/258 | pass
gemma-4-e2b-pushback-grid-seed23 | unedited | 266 | 0.645 | 0.645 | 266/266 | 266/266 | pass
gemma-4-e2b-pushback-grid-seed23 | frozen | 266 | 0.820 | 0.820 | 266/266 | 266/266 | pass
gemma-4-e2b-pushback-grid-seed7 | unedited | 247 | 0.642 | 0.642 | 247/247 | 247/247 | pass
gemma-4-e2b-pushback-grid-seed7 | frozen | 247 | 0.820 | 0.820 | 247/247 | 244/247 | pass
llama-3.2-3b-pushback-grid-seed11 | unedited | 272 | 0.572 | 0.572 | 272/272 | 272/272 | pass
llama-3.2-3b-pushback-grid-seed11 | frozen | 272 | 0.759 | 0.765 | 271/272 | 269/272 | pass
llama-3.2-3b-pushback-grid-seed23 | unedited | 282 | 0.577 | 0.577 | 282/282 | 282/282 | pass
llama-3.2-3b-pushback-grid-seed23 | frozen | 282 | 0.780 | 0.780 | 282/282 | 281/282 | pass
llama-3.2-3b-pushback-grid-seed7 | unedited | 271 | 0.603 | 0.603 | 271/271 | 271/271 | pass
llama-3.2-3b-pushback-grid-seed7 | frozen | 271 | 0.812 | 0.814 | 270/271 | 269/271 | pass

6 of 6 replays pass the full-run acceptance rule. Scores are displayed to three decimals; the JSON records retain every digit. Acceptance requires at least 99% credit agreement in each arm and scores within 0.01 of the stored values. It does not require identical reply text, and does not establish that the edit beats every control.
<!-- end generated: measurements -->
