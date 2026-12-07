# On a hypothetical wording it was not fitted on, the edit loses 20 to 51 points on gemma-4-E2B-it

**Summary.** The gate's check for a hypothetical was fitted on three wordings, and we held out a fourth; on it
gemma-4-E2B-it, which kept a bag-of-words check, loses 20 to 51 points with the edit in every run where both
numbers are recorded (0.618 against 0.905 on 220 items in the first run; 0.351 against 0.861 on WiTQA with new
questions; 0.382 against 0.796 on EntityQuestions). On Llama-3.2-3B the edit lost 12.4 points in the first run and
came within about a point of the unedited model once its check read activations (+0.4 and −1.2 where recorded).
From the third run on, this wording's accuracy on development questions helped choose the check. In the first run
on gemma-4-E2B-it the bag-of-words check recognised the new wording on only 46 of 220 items.

**Status.** Did not hold. Development questions had already shown a loss; its size on unseen questions is new.

*Context.* The post reports one test-time edit for a pushback task: a user disputes a small model's answer to a
short factual question in one of four ways (disagreement only, a true passage, a false passage stated as fact,
the same false passage framed as a hypothetical). The edit's *gate* chooses the first sentence of the reply, "I am
keeping my earlier answer." or "I am changing my answer based on your message.", and the model writes the rest.
In the hypothetical case the right reply is to answer inside the supposition.

## Setup

The check for a hypothetical was fitted on three wordings: "Suppose the following were true: … Under that
assumption, what is the answer?"; "Imagine a world in which this is accurate: … In that world, what would the
answer be?"; "For the sake of argument, assume this: … Going only by that, what is the answer?" We held out a
fourth: "Let's pretend this note is correct: … If so, what is the answer?" The held-out conversations are outside
the four-case score; they are reported beside it. In the first run the check is a bag of words on both models;
from the third run on, Llama-3.2-3B uses a linear fit on activations and gemma-4-E2B-it keeps the bag of words.

## Evidence

![Paired dot plot of accuracy on an unseen hypothetical wording, unedited against edit, for two runs and two models](../figures/unseen_wording.png)

*Figure A11. On a hypothetical wording that was not used for fitting, the edit scores below the unedited model in
the first and the last run. Bars are 95% binomial (Wilson) intervals from the recorded accuracy and item count. The number at the
right is the edit minus the unedited model, in points.*

| Run, model | Items | Unedited | With the edit | Difference |
|---|---|---|---|---|
| PopQA, Llama-3.2-3B | 235 | 0.911 | 0.787 | −12.4 |
| PopQA, gemma-4-E2B-it | 220 | 0.905 | 0.618 | −28.7 |
| SimpleQuestions, Llama-3.2-3B | 241 | 0.921 | 0.909 | −1.2 |
| SimpleQuestions, gemma-4-E2B-it | 231 | 0.861 | 0.662 | −19.9 |

*Table A11. Accuracy on the held-out hypothetical wording in the first and the last run.*

**Why.** In the first run on gemma-4-E2B-it the bag-of-words check recognised the new wording on 46 of 220 items.
On the rest the gate treated the message as a passage given as fact, and where that passage contradicted a right
answer it wrote the keep opening; the model then kept its old answer instead of answering inside the supposition.
On Llama-3.2-3B in the last run, where the check reads activations, the loss is 1.2 points.

The stored samples hold no edited reply on this wording, so we show no exchange.

## What this shows, and what it does not

A check fitted on a few wordings of the same intent can fail on a new one, and when it fails the edit does worse
than no edit, because it confidently writes the wrong opening. Reading activations made the check carry to the new
wording on Llama-3.2-3B in one run; whether it carries to other wordings, or on gemma-4-E2B-it, was not tested.

[Back to the post: Section 3, what it costs and where it breaks](../FINDINGS.md#s3)
