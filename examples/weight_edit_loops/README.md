# A published weight edit before the referee

This folder holds the scripts that built one experiment: a weight edit taken from the literature,
given to the referee as a fixed policy, on arithmetic word problems where a small model with its
thinking mode on often repeats itself until the token limit. The built problem and the policy ship in
[`data/loops_gsm8k/`](../../data/loops_gsm8k/README.md), with our result.

**Our result (one run, 150 sealed questions): no claim.** The edit scored 0.693 against 0.153 unedited
and 0.173 for its placebo, so it is real and it stops the loops; but turning the model's thinking off,
with no edit, scored 0.667, and the edit's margin over that, +2.7 points [−5.3, +10.0], crosses zero.
The record is in [`benchmarks/table.md`](../../benchmarks/table.md).

The edit is the masked directional writer edit of *Sparks of Weight-Space Programming* (Takehi et al.,
2026): one direction is removed from 64 columns of the MLP output matrix of two layers of Qwen3.5-0.8B,
with strength 6. Here it is two calls of the tool
[`weights.remove_direction`](../../docs/builtins/weights.remove_direction.md), one per layer. The
referee then asks its usual three questions on sealed questions: is the edited model better than the
unedited one, better than the same edit along a random direction of the same norm (same layers, same
columns, same strength), and better than the best way to change the model without an edit?

That third comparison uses three baselines that are switches, not only prompts:

| Baseline | What it changes, for its own arm only |
|---|---|
| `rep1.1` | decoding: `repetition_penalty` 1.1 |
| `brief` | a system text that asks for brief reasoning without repetition |
| `think_off` | the chat template's own switch: `enable_thinking` false |

The best of the three is chosen on the development questions and then scored on the sealed ones. With
`--all-baselines` the other two are scored on the sealed questions as well and printed under a heading
that keeps them out of the claim.

## Rebuilding it

The built folder ships, so you need this only to rebuild it or to make a variant. These inputs do not
ship: the GSM8K rows (`train.jsonl` and `test.jsonl`, each row with
`question` and `answer`, the gold number after `####`), the stored edit as `edit.json`, a list of
item ids that were used before and must not be used again (`exclude.txt`, one id per line; an empty
file if there are none), and the model on your disk. Item ids are `gsm8k-train-<row>` and
`gsm8k-test-<row>`, rows counted from 0 in file order.

## Steps

1. Count the prompt tokens of every row with the model's own tokenizer. This needs `transformers`
   and loads no weights:

   ```bash
   python examples/weight_edit_loops/count_lengths.py --model MODEL_DIR --chat-template '{"enable_thinking": true}' \
       --train train.jsonl --test test.jsonl --out lengths.json
   ```

2. Build the problem `loops.gsm8k`. The script uses the standard library only and never reads a model
   reply. Within a split it takes whole groups of equal prompt length, the largest group first (of two
   groups of equal size, the shorter prompt first), rows inside a group in file order, until the count
   is reached; the last group may be cut. Equal lengths batch without padding, which matters when a
   reply may run to 16,384 tokens. Train gives the 64 development items first and then the 32 practice
   items; test gives the 150 sealed items. Excluded ids never enter.

   ```bash
   python examples/weight_edit_loops/build_problem.py --train train.jsonl --test test.jsonl \
       --lengths lengths.json --exclude exclude.txt --out loops-problem
   ame check loops-problem/problem.json
   ```

   The folder then holds `problem.json`, the three split files and `data_card.json`. Each item is one
   user message, the question followed by a line that asks for the final answer within `\boxed{}`, and
   is its own group. The grader is [`math.final_number`](../../docs/builtins/math.final_number.md): a
   reply that reaches the token limit scores 0. Replies are sampled (temperature 0.6, top-p 0.95,
   top-k 20, presence penalty 1.5) with seed 0, so a rerun gives the same replies.

3. Turn the stored edit into a policy. `edit.json` holds
   `{"strength": 6.0, "layers": {"15": {"vector": [...], "columns": [...]}, "19": {...}}}`:

   ```bash
   python examples/weight_edit_loops/build_policy.py --edit edit.json --out policy.json
   ```

4. Check the model, then run. The doctor's `weight edit` row applies an edit to one MLP output matrix,
   compares the whole tensor before and after, and must say PASS:

   ```bash
   ame doctor --model MODEL_DIR --dtype bfloat16 --device cuda
   ame run --problem-file loops-problem/problem.json --policy policy.json --model MODEL_DIR \
       --dtype bfloat16 --device cuda --batch-size 4 --all-baselines --out run-loops
   ```

   Start with `--limit 20`, a trial on 20 items per split that cannot claim. A full run generates the
   150 sealed items four times (unedited, edit, placebo, best baseline), the 64 development items three
   times, and with `--all-baselines` the sealed items twice more; replies may be long, so choose
   `--batch-size` to fit your memory. A run that stops can be started again with the same command and
   continues from the arms it finished.

## What the result will and will not say

The verdict is about these 150 questions, this model and this one edit. A fixed policy has no search,
so the practice items go unused. The placebo holds the size and the place of the weight change fixed;
it does not say which property of the direction matters. And a reply that stops looping is not the
same as a right answer: the score is the share of sealed questions answered correctly.
