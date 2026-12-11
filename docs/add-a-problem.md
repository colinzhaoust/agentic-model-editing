# Add a problem

```python
# tested
from agentic_model_editing import problem, Problem, Item
@problem("example.binary", version="1-A")
def binary():
    """Choose A with disjoint question groups in each split."""
    splits = {s: [Item(f"{s}-{i}", f"{s}-{i//2}", {}, gold="A")
                   for i in range(200)] for s in ("practice", "dev", "confirm")}
    return Problem(splits, render=lambda item: "signal A strength 8 neutral",
                   grade=lambda item, reply: float(reply.text.strip() == item.gold),
                   elicitors={"focus": "Focus"})
from agentic_model_editing.checks import check_problem
check_problem(binary).assert_ok()
```

Save it in a file and run `ame check path/to/file.py`. Use `ame new problem my.problem` for a template and test. Supply representative practice and dev data; keep all related variants of a question in one group and one split. The example repeats a trivial question only to show the interface. Real data needs genuinely separate questions.

`Item.data` can hold any JSON fields your renderer needs. Optional `gold` lets the checker verify a perfect reply. Optional `case` labels must belong to `Problem.cases`. Set `score="mean_over_cases"` for equal case weighting. `budgets=(25, 50, 100)` communicates intended search budgets. `protected_cases=("name",)` names cases whose accuracy an edit must not lower; [the run comparison](comparing-runs.md) uses them as its gate.

The built-in searches (`grid.steer`, `grid.route`) read three fields of the practice items: `trigger`, a true/false label of the items that show the behaviour to change, and `contrast_positive` / `contrast_negative`, two prompts that differ only in that behaviour. The steering direction is the mean activation of the positive prompts minus that of the negative ones. One practice row of `toy.habit`, as a JSONL line:

```json
{"id": "practice-0", "group": "practice-group-0", "split": "practice", "prompt": "Choose A or B: signal B strength 2.0 habit", "gold": "B", "case": "trigger", "trigger": true, "contrast_positive": "Choose A or B: signal B strength 2.0 neutral", "contrast_negative": "Choose A or B: signal B strength 2.0 habit"}
```

Here the negative prompt is the question as asked and the positive prompt is the same question without the word that sets off the defect. Without the two contrast fields no direction can be fitted: the searches print `warning: no steering direction: practice items have no contrast_positive / contrast_negative …`, skip the steering candidates without spending a pass on them, and commit no edit. Provide the fields, or write a controller suited to your task.

Three common mistakes:

- `duplicate item id dev-0; make ids unique across splits` means ids collide. Prefix ids with the split or use globally unique ids.
- `dev: groups must not overlap earlier splits; assign disjoint question groups` means related questions leaked between splits. Move the entire group together.
- `confirm-0: gold reply must score 1; fix gold or grade` means the grader disagrees with your supplied gold reply. Check text normalization and labels.

Confirmation needs at least the referee floor, 30 confirm groups by default: with fewer the checker fails (`too few groups: 4 < 30 …`) and a run is refused unless it is a trial with `--limit N`. From 30 to 99 groups the checker passes with a warning, because the intervals are wide; 100 or more are recommended. Keep renderers and graders deterministic and total, including for empty or incorrect replies.

No elicitors requires `elicitors_note`; this records an absent best-prompt control and refuses a claim. Include an empty-string elicitor if the bare prompt should be a candidate.

## Baselines that are switches

The best prompt is the strongest thing one can do without an edit, and that is not always a sentence. A baseline can also change how replies are decoded, or flip an argument of the model's chat template. Give the elicitor as a `Baseline` (or a mapping with the same keys): `system` is a system text, `transform` a function from a prompt to a prompt, `decoding` is merged over the problem's decoding, and `chat_template` over the problem's chat-template arguments. The last two hold for that baseline's arm only, and all four can be combined. `Problem(chat_template={...})` sets template arguments for every generation and every read of a run; a baseline overrides them key by key. An unknown key is an error when the problem is built.

```python
# tested
from agentic_model_editing import Baseline
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.problems import make_toy
from agentic_model_editing.session import evaluate_policy
problem = make_toy()
problem.chat_template = {"enable_thinking": True}
problem.elicitors = {"rep1.1": Baseline(decoding={"repetition_penalty": 1.1}),
                     "think_off": {"chat_template": {"enable_thinking": False}},
                     "focus_flag": Baseline(chat_template={"focus": True}),
                     "brief": {"system": "Focus", "decoding": {"temperature": 0.2}}}
for name in problem.elicitors:
    print(name, evaluate_policy(FakeSubject(), problem, [], "dev", elicitor=name)["mean"])
```

```text
rep1.1 0.6
think_off 0.6
focus_flag 0.75
brief 0.75
```

The toy model reads one template argument, `focus`, and ignores decoding, so only two of the four baselines move its score; on a Hugging Face model the arguments go to the tokenizer's chat template and the decoding to generation ([real models](real-models.md#sampling-and-switches)). The run record lists the problem's settings and each baseline's overrides under `subject.config`. With `ame run --all-baselines` every baseline is also scored on the sealed questions and reported beside the verdict, outside the claim.

## Declare existing data in JSON

Use `ame new problem local.data --from-jsonl items.jsonl --dir my-problem`
to write three JSONL split files and `my-problem/problem.json`. The confirm split needs
at least 30 groups, the referee's floor: below it `ame check` fails and `ame run` refuses
the problem, except as a trial with `--limit N`, which cannot claim. The command prints the
number of groups in each split and warns when confirm is below the floor. If your rows have a
`split` field, it is used (`dev_confirm` becomes `confirm`). Otherwise, whole groups
are assigned to practice, dev and confirm in their order of first appearance.
Review the data card: the generator cannot infer the licence. Empty splits are
rejected when you run the experiment. The command does not overwrite: for a second
attempt choose another `--dir` or remove the files it wrote.

Check the result as you would a Python problem, by giving the manifest to the checker:

```console
ame check my-problem/problem.json
```

It runs the same checks: split structure, ids, groups, the grader on every item, gold
replies, case labels, prompt baselines and the group counts. On the toy model every reply
is `A` or `B` ([the toy's grammar](toy-ground-truth.md)), so a problem of real questions can
be checked for form there, and its scores mean something only on a real model.

Each JSONL row needs a unique string `id`, a string `group`, and either `prompt`
or `messages`. Messages are `{role, content}` objects in conversation order;
roles are `system`, `user`, or `assistant`. Optional `gold` and `case` fields go
on the item. Other fields stay in `item.data`, so a grader can use
`credited_aliases` and `not_assert` without changing the model input.

Manifest field | Meaning
--- | ---
`name`, `version` | Problem identity; versions use `N-X`, for example `1-A`.
`splits` | Exactly `practice`, `dev`, `confirm`, each naming a JSONL path relative to the manifest.
`field_mapping` | Map canonical names to input column names, e.g. `{"group":"qgroup"}`. The source column must exist.
`grader` | Registered name, or `{"name":"answer_line_alias","args":{"min_chars":3}}`.
`prompt_baselines` | Named system texts, `{"system":"Focus"}`, or `{"transform":"my.transform","args":{}}`. Any of them, or an object by itself, may carry `"decoding": {...}` and `"chat_template": {...}` for that baseline's arm only, for example `{"decoding": {"repetition_penalty": 1.1}}` or `{"chat_template": {"enable_thinking": false}}`. An unknown key is refused when the file is loaded.
`elicitors_note` | Explain why no prompt baseline exists. An absent baseline forbids a claim.
`cases`, `score` | Case names and either `mean` (every row equal) or `mean_over_cases` (every represented case equal).
`protected_cases` | Optional list of case names whose accuracy an edit must not lower; recorded with each run and used by [the run comparison](comparing-runs.md).
`max_new_tokens`, `decoding` | Generation allowance and backend decoding options. Defaults are 64 tokens and backend defaults.
`chat_template` | Chat-template arguments for every generation and every read of a run, for example `{"enable_thinking": true}`. Default `{}`.
`data_card` | `source`, `licence`, pinned `revision`, `counts` by split, and `sha256` keyed by each split filename.

Every file's byte hash and row count is checked before a model is loaded or any
pass is spent. IDs and groups must not overlap across splits. A full data binding
is retained when a trial selects only the first groups.

Start with `--limit 20`: it keeps the first 20 groups of every split, records
`trial: true`, and forbids claims. Then run the complete data by removing the flag:

```console
ame run --problem-file my-problem/problem.json --controller null --model fake --limit 20 --out trial
```

For Python graders, decorate a function whose first two arguments are `item` and
`reply`. Additional typed arguments become its config schema. The return value
must always be a finite number between zero and one for valid inputs. Run
`ame check my.grader` after loading its plugin. Prompt transforms use
`@ame.transform(name, version)` and take `prompt` as the first argument.

```python
# tested
import agentic_model_editing as ame
from agentic_model_editing.checks import check_grader

@ame.grader('example.exact', '1-A')
def exact(item, reply, strip: bool = True):
    """Compare a generated reply with the gold string."""
    text = reply.text.strip() if strip else reply.text
    return float(item.gold is not None and text == item.gold)

assert check_grader('example.exact').ok
```

## Score replies made elsewhere

Write JSONL rows with `id` and `reply` (a text string), then use
`ame score replies.jsonl --problem toy.habit` or
`ame score replies.jsonl --problem-file my-problem/problem.json`.
An optional `finish_reason` carries `length` truncation into the grader.
Unknown or duplicate IDs fail. The command prints `n`, the mean, and a seeded 95%
whole-group bootstrap interval. The score rule comes from the problem.

```python
# tested
import json
from pathlib import Path
from agentic_model_editing.manifest import score_replies
from agentic_model_editing.registry import get
p = get('toy.habit').call()
i = p.items_by_split['confirm'][0]
Path('replies.jsonl').write_text(json.dumps({'id': i.id, 'reply': i.gold}) + '\n')
assert score_replies('replies.jsonl', p) == {'n': 1, 'mean': 1.0, 'interval': [1.0, 1.0]}
```

## Contribution checklist

- Run `ame check my.problem --plugin my_problem.py` (substitute your problem's name and file), or `ame check my-problem/problem.json` for a manifest.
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
