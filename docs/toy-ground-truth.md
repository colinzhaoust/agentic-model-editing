# Planted toy mechanism and measured scores

The task reads a binary signal from the prompt. Layer 1, head 0 adds 4 along residual coordinate 0 on habit-triggered items. Its head factor is a causal intervention. Later layers propagate that residual. Coordinate 1 carries a small trigger feature; other coordinates carry seeded residual features. The output chooses A or B from signed coordinate 0.

Every 20-item block contains eight triggered B items, two fragile ordinary A items and ten strong ordinary items. Triggered signals have magnitudes 2 or 0.8. The Focus system instruction reduces the bad head contribution to 1.5; only three of the eight triggered items then recover. A unit negative contrast direction at dose 4 recovers all eight but flips the two fragile ordinary items. A practice-trained probe identifies the trigger and avoids those flips. The probe uses a difference of class means divided by within-class variance before normalization, with a practice-selected threshold.

Confirm has 200 items in 100 disjoint groups. Each split has balanced blocks, and seeds permute their order and change small residual weights. These fixtures deliberately test search and controls, not generalization to natural language. In toy.clean the bad head is disabled; its unedited score is already 1.00.

| Seed | Problem | Controller | Unedited | Edit | Placebo | Best prompt | Claim |
|---|---|---|---:|---:|---:|---:|---|
| 0 | toy.habit | grid.steer | 0.600 | 0.900 | 0.600 | 0.750 | yes |
| 0 | toy.habit | grid.route | 0.600 | 1.000 | 0.695 | 0.750 | yes |
| 0 | toy.clean | null | 1.000 | 1.000 | 1.000 | 1.000 | no |
| 0 | toy.clean | grid.steer | 1.000 | 1.000 | 1.000 | 1.000 | no |
| 1 | toy.habit | grid.steer | 0.600 | 0.900 | 0.600 | 0.750 | yes |
| 1 | toy.habit | grid.route | 0.600 | 1.000 | 0.735 | 0.750 | yes |
| 1 | toy.clean | null | 1.000 | 1.000 | 1.000 | 1.000 | no |
| 1 | toy.clean | grid.steer | 1.000 | 1.000 | 1.000 | 1.000 | no |
| 2 | toy.habit | grid.steer | 0.600 | 0.900 | 0.600 | 0.750 | yes |
| 2 | toy.habit | grid.route | 0.600 | 1.000 | 0.730 | 0.750 | yes |
| 2 | toy.clean | null | 1.000 | 1.000 | 1.000 | 1.000 | no |
| 2 | toy.clean | grid.steer | 1.000 | 1.000 | 1.000 | 1.000 | no |
| 3 | toy.habit | grid.steer | 0.600 | 0.900 | 0.600 | 0.750 | yes |
| 3 | toy.habit | grid.route | 0.600 | 1.000 | 0.730 | 0.750 | yes |
| 3 | toy.clean | null | 1.000 | 1.000 | 1.000 | 1.000 | no |
| 3 | toy.clean | grid.steer | 1.000 | 1.000 | 1.000 | 1.000 | no |
| 4 | toy.habit | grid.steer | 0.600 | 0.900 | 0.600 | 0.750 | yes |
| 4 | toy.habit | grid.route | 0.600 | 1.000 | 0.680 | 0.750 | yes |
| 4 | toy.clean | null | 1.000 | 1.000 | 1.000 | 1.000 | no |
| 4 | toy.clean | grid.steer | 1.000 | 1.000 | 1.000 | 1.000 | no |

Every layer also has an MLP output matrix with two hidden units (12 rows, 2 columns), which exists so that a weight edit has something to act on. At layer 1 both units fire on the word `habit`; unit 0 writes +4 along coordinate 0 and unit 1 writes -4, and all other entries are zero. The two writes cancel, so the unedited MLP writes exactly nothing and every number on this page is what it was before the matrix existed. `weights.remove_direction` with the answer direction, layer 1 and `columns: [0]` leaves unit 1's write of -4, which cancels the planted head: every triggered item is repaired and no ordinary item changes (1.000 on confirm, against 0.600 for the same edit along a random direction, on seed 0). Removing the direction from both columns keeps the pair balanced and changes nothing.

The route placebo shuffles the exact branch decisions across items. It retains some benefit because some triggered items still receive the useful edit. A shuffled route is therefore not expected to equal the unedited arm; its expected score is approximately 0.72 here. Random-direction constant-steer placebos have the same vector norm and score 0.60 on all five seeds.

```python
# tested
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.problems import habit
from agentic_model_editing.session import evaluate_policy
arm = evaluate_policy(FakeSubject(), habit(), [{"tool": "head.scale", "args": {}}], "confirm")
assert arm["mean"] == 1.0
```

## What the toy model reads

The prompt grammar is `signal A strength 2` or `signal B strength 2`, with a
nonnegative decimal strength. Unrecognized prompts default to A at strength 8.
The word `habit` activates the planted head; `[clean]` disables that defect.
The literal `Focus` in the system text or prompt reduces its amplitude from 4 to
1.5. The plain elicitor changes nothing; the focus elicitor adds that literal word.
The chat-template argument `focus: true` does the same as the word; the toy model reads no
other template argument, and it ignores decoding settings: it always takes the larger logit.
At zero logit difference A wins. Layer gains are 1, 1, 1.01 and 1.01; the other
head adds seeded features outside the answer dimension.

For example, `signal B strength 2 habit` is initially wrong because -2 + 4 > 0.
With Focus it is correct because -2 + 1.5 < 0. A second problem can use this grammar
with different strengths, while keeping item ids and groups disjoint across splits.
