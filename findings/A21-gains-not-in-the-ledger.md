# Seven gains in the project's records are not ledger rows, and why

**Summary.** The post's ledger lists four gains from edits that did not hold up and two failed claims about
agents. Seven other gains appear in the post or its records and are left out: one is open, two stand, two are
exploratory and two are not gains from an edit.

**Status.** Given row by row below. Listing them lets a reader audit what the ledger leaves out.

*Context.* The post's main result is one test-time edit that held up on questions the model had never seen. Its
Section 1 keeps a ledger of other score gains from test-time edits of ours that did not hold up once checked. The
ledger was drawn up afterwards from the project's records, with rows chosen by us, so it is a list, not a rate.

## Evidence

| A gain that is not a row of the ledger | Status | Why it is not a row |
|---|---|---|
| A scripted steering recipe on decimal comparison, Llama-3.2-3B: 0.775 to 0.950 | open | In its own run it scored 0.955 and beat a placebo by 15.8 points [10.8, 21.2] and a step-by-step prompt by 8.5 [3.5, 14.0]. It was never tested on items outside its tuning distribution, the test that edits of its kind failed in ledger row 2 ([A16](A16-decimal-items-outside-tuning.md)), and it ran unmetered, once |
| Model cards against no cards when an agent merges models: +3.4 [1.1, 5.7] | stands | It is the smaller claim inside ledger row 5 ([A19](A19-model-cards-and-merging.md)) |
| One attention head of gemma-3-1b-it, scaled down, on decimal comparison | exploratory | A candidate exception: the gain carried to reworded items. It is small, from one run, with the dose chosen afterwards |
| The scripted grid on the four-case task: +17 to +21 points over the unedited model | exploratory | No best-prompt comparison; it lands on the same kind of edit as the confirmed one ([A24](A24-scripted-grid.md)) |
| A stronger controller: +5.1 [0.5, 11.2] over a 7B controller that read the same measurements | not an edit (exploratory) | It compares two controllers; it is not a gain from an edit ([A22](A22-controller-ignores-measurements.md)) |
| The earlier form of the confirmed edit, without the third check: 0.688 against 0.635 for the best prompt | stands (measured in the first run, on unseen questions) | An ancestor of the confirmed edit; it counts with the main result ([A2](A2-predictions.md)) |
| A gap between two inference engines in how often a model refuses | not an edit (did not hold) | Not an edit; a confound that a control caught ([A20](A20-date-line.md)) |

*Table A21. Seven gains in the post's records that are not in the ledger: 1 is open, 2 stand, 2 are exploratory
and 2 are not gains from an edit.*

## What this shows, and what it does not

The ledger does not say that test-time edits rarely work: it leaves out the confirmed edit, its ancestor, and an
open recipe that beat its placebo and a prompt once. The open recipe is the most useful next test, because the
check it lacks is exactly the one that its neighbours failed.

[Back to the post: Section 1, the referee and what it caught](../FINDINGS.md#s1) · [what we do not claim](../FINDINGS.md#not-claimed)
