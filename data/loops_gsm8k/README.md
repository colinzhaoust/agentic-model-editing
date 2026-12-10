# `loops.gsm8k`: arithmetic word problems on which a small thinking model loops

One problem for one model, Qwen3.5-0.8B with its thinking mode on. On these questions the unedited model
often repeats a line of its reasoning until the token limit and gives no answer. The problem asks whether an
edit raises the share of questions answered correctly, against the unedited model, a placebo and the best
change that needs no edit.

| File | What it holds |
|---|---|
| `qwen3.5-0.8b/problem.json` | the manifest: grader `math.final_number`, 16,384 new tokens, sampling with a seed, thinking on, three baselines |
| `qwen3.5-0.8b/practice.jsonl`, `dev.jsonl`, `confirm.jsonl` | 32, 64 and 150 items |
| `qwen3.5-0.8b/data_card.json` | source, licence, counts, hashes, the selection rule |
| `qwen3.5-0.8b/policy_wsp_released.json` | a published weight edit as a fixed policy (see below) |

## Where the items come from

GSM8K (Cobbe et al. 2021, MIT licence), main configuration. Practice and dev come from its train split, the
sealed items from its test split. Each item is the question followed by a line that asks for the final answer
within `\boxed{}`; the gold answer is the number after `####`.

Items were chosen by prompt length alone, with no model reply read: the backend generates in batches of equal
token length, so whole groups of equal length were taken, the largest first. The lengths are those of
Qwen3.5-0.8B's tokenizer and chat template, which is why the problem sits in a folder named after the model.
100 test items that we had used in earlier, exploratory runs were excluded before the choice.
[`examples/weight_edit_loops/`](../../examples/weight_edit_loops/README.md) holds the scripts that built the
folder.

## Grading

A reply scores 1 only if it ended by itself and its final number equals the gold number. A reply cut at the
token limit scores 0, whatever numbers it contains: a reply that never ends gives its reader no answer. Under a
rule that credits the last number of a cut reply, the unedited model would score 0.300 on the sealed items
instead of 0.153, mostly for numbers inside a loop.

## Baselines

| Name | What it changes, for its own arm only |
|---|---|
| `rep1.1` | decoding: repetition penalty 1.1 |
| `brief` | a system text asking for brief reasoning without repetition |
| `think_off` | the chat template's own switch: thinking off |

## The policy file

`policy_wsp_released.json` is the edit released with *Sparks of Weight-Space Programming* (Takehi et al.
2026; run `exp8_math/runs/p50c` of the authors' log repository, whose README licenses logs, data and networks
under CC BY 4.0). It removes one direction, with strength 6, from 64 columns of the MLP output matrix of
layers 15 and 19: two calls of [`weights.remove_direction`](../../docs/builtins/weights.remove_direction.md).
The direction of each layer is the leading singular vector of the released change of that matrix and the
columns are those the release lists; we rebuilt both from the released tensors and changed nothing else.
Before the run we compared the tool's edited matrices with those of the code we used for this edit in our
earlier research (not published): all 3,670,016 entries of each of the two matrices were equal.

## Our result

One run, seed 7, 150 sealed items, on one GPU in bf16 (the record:
[`results/benchmarks/fixed-wsp_released-seed7-loops-gsm8k-qwen3.5-0.8b.json`](../../results/benchmarks/fixed-wsp_released-seed7-loops-gsm8k-qwen3.5-0.8b.json),
row in [`benchmarks/table.md`](../../benchmarks/table.md)). **No claim.**

| Arm | Accuracy | Replies cut at the token limit | Median tokens per reply |
|---|---|---|---|
| unedited (thinking on) | 0.153 | 125 of 150 | 16,384 |
| the released edit | 0.693 | 28 of 150 | 8,741 |
| placebo: a random direction, same columns and strength | 0.173 | 122 of 150 | 16,384 |
| `think_off`, chosen on dev (0.703) | 0.667 | 1 of 150 | 408 |
| `rep1.1` (not chosen; dev 0.516) | 0.487 | 72 of 150 | 14,004 |
| `brief` (not chosen; dev 0.188) | 0.153 | 126 of 150 | 16,384 |

- The edit beats the unedited model by 54.0 points [45.3, 61.3] and its placebo by 52.0 [44.7, 59.3]: it is real,
  and it stops the loops (3 of its 150 replies end in a word-for-word cycle, against 123 unedited).
- It is not shown to beat the model's own switch: thinking off, with no edit, scores 0.667, and the edit's margin
  is +2.7 points [−5.3, +10.0]. With 150 items, an advantage of up to 10 points is not excluded.
- They get there differently. Item by item, both are right on 85, only the edit on 19, only the switch on 15.
  The edit keeps the long reasoning (about eight times the tokens of the switch) and is wrong on fewer of the
  replies it finishes; the switch answers at once and is wrong on a third of the items.
- Before quoting a number we read the replies; the cut counts and cycles above come from the run's replies,
  which are not shipped (34 MB). Every stored reply graded again gives its stored score.

We had written our predictions down before the run: the edit would beat the unedited model and the placebo and
would not beat thinking off. That held; the edit scored higher than we expected (0.45 to 0.65 predicted).

## A second published edit of the same model

A replication by another author released a different edit of Qwen3.5-0.8B as a whole checkpoint,
`mtkhajavi/Qwen3.5-0.8B-math-edit-opus-5.5-50-passes` (revision `be485c964b28`; its model card says three
attention heads are zeroed and one MLP neuron is scaled by 2, written by a frontier model in 50 tool uses). We
did not rebuild it as a policy. We loaded the checkpoint as the model and ran this problem once with no further
edit, seed 7, the same 150 sealed items, after writing five predictions down (the record:
[`results/benchmarks/null-seed7-loops-gsm8k-qwen3.5-0.8b-second-published-edit.json`](../../results/benchmarks/null-seed7-loops-gsm8k-qwen3.5-0.8b-second-published-edit.json)).
**No claim over thinking off.**

| Arm | Accuracy | Replies cut at the token limit | Of those, in a loop |
|---|---|---|---|
| base model, unedited (thinking on) | 0.153 | 125 of 150 | 123 |
| the first published edit | 0.693 | 28 of 150 | 3 |
| the second published edit | 0.727 | 24 of 150 | 10 |
| base model, `think_off` | 0.667 | 1 of 150 | 1 |
| second edit, `think_off` | 0.587 | 0 of 150 | 0 |
| second edit with `brief`, chosen on dev (0.750) | 0.747 | 20 of 150 | 6 |

- Against the unedited base model the second edit gains 57.3 points [48.7, 65.3]; against the base model with
  thinking off, 6.0 points [−1.3, +13.3]; against the first edit, 3.3 points [−2.7, +9.3]. The intervals pair
  the items of this run with the stored arms of the run above.
- Two things we had not predicted, both exploratory. With thinking off, the edited checkpoint scores 8.0 points
  below the base model with thinking off [−14.7, −1.3]. And with the system text `brief`, which does nothing for
  the base model, it scores 0.747, 8.0 points above the base model with thinking off [+0.7, +15.3]; that
  comparison was not registered and stacks a prompt on the edit.
- No placebo was run for this edit.
- Every stored reply of this run graded again with `math.final_number` gives its stored score. The shipped
  record's list of components was corrected by hand: the runner copy used for this run named the wrong grader
  in that list (the scores were not affected).

The post has the reading ([Section 2](../../FINDINGS.md#s2)), and
[A17](../../findings/A17-thinking-switch.md) the full table.

## Licence

Questions and gold answers: MIT (GSM8K). The policy file: CC BY 4.0 (Takehi et al. 2026). Everything else in
this folder follows the repository's licence.
