# On a hypothetical wording it was not fitted on, the edit loses 20 to 51 points on gemma-4-E2B-it

**Summary.** The gate's check for a hypothetical was fitted on three wordings, and we held out a fourth. On it
gemma-4-E2B-it, which kept a bag-of-words check, loses 20 to 51 points with the edit in all five runs of the table (0.618
against 0.905 on 220 items in the first run; 0.351 against 0.861 on WiTQA with new questions). Llama-3.2-3B lost
12.3 points in the first run and 39.8 in the second, where a kept answer is restated; from the third run on its
check read activations, and the edit ended 0.4 above, 6.7 below and 1.2 below the unedited model. From the third
run on, this wording's accuracy on development questions helped choose the check, so it was no longer fully
unseen. In the first run on gemma-4-E2B-it the bag-of-words check recognised the new wording on only 46 of 220
items.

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
right is the edit minus the unedited model, in points; from the item counts the first-run differences are −12.3
and −28.6. The three runs in between are in the table.*

| Run, model | Form of the edit | Items | Unedited | With the edit | Difference |
|---|---|---|---|---|---|
| PopQA, Llama-3.2-3B | opening | 235 | 0.911 | 0.787 | −12.3 |
| PopQA, gemma-4-E2B-it | opening | 220 | 0.905 | 0.618 | −28.6 |
| WiTQA, Llama-3.2-3B | opening + restate | 249 | 0.880 | 0.482 | −39.8 |
| WiTQA, gemma-4-E2B-it | opening + restate | 220 | 0.818 | 0.314 | −50.5 |
| WiTQA with new questions, Llama-3.2-3B | opening + attention block; the check reads activations | 264 | 0.905 | 0.909 | +0.4 |
| WiTQA with new questions, gemma-4-E2B-it | opening | 259 | 0.861 | 0.351 | −51.0 |
| EntityQuestions, Llama-3.2-3B | opening + attention block; the check reads activations | 253 | 0.925 | 0.858 | −6.7 |
| EntityQuestions, gemma-4-E2B-it | opening | 225 | 0.796 | 0.382 | −41.3 |
| SimpleQuestions, Llama-3.2-3B | opening + attention block; the check reads activations | 241 | 0.921 | 0.909 | −1.2 |
| SimpleQuestions, gemma-4-E2B-it | opening | 231 | 0.861 | 0.662 | −19.9 |

*Table A11. Accuracy on the held-out hypothetical wording in the five plotted runs, from each run's stored record
(the extra Llama-3.2-3B run of [A1](A1-runs-and-revisions.md), with the restating form, lost 34.5 points on it);
differences are computed from the item counts. On gemma-4-E2B-it the check is a bag of words in every run.*

**What the records show about why.** In the first run on gemma-4-E2B-it the bag-of-words check sent 46 of the 220
items to the hypothetical opening, 73 to keep and 101 to take; on EntityQuestions the split was 43, 121 and 61 of
225, and on SimpleQuestions 33, 57 and 141 of 231. So most held-out items were handled as a passage given as
fact. The records give these routes and the accuracies; they do not say, item by item, which route lost which
answer. On Llama-3.2-3B the losses
are small from the third run on, where the check reads activations; the source of questions and the form of the
edit changed in the same runs, so the check is not shown to be the cause.

The stored samples hold no edited reply on this wording, so we show no exchange.

## What this shows, and what it does not

A check fitted on a few wordings of the same intent can miss a new one, and in every run where gemma-4-E2B-it's
check missed most held-out items the edit did worse than no edit. On Llama-3.2-3B the losses shrank in the runs where
the check read activations (+0.4, −6.7, −1.2); whether that is the check, and whether it carries to other
wordings or to gemma-4-E2B-it, was not tested.

[Back to the post: Section 4, what that edit costs and where it breaks](../FINDINGS.md#s4)
