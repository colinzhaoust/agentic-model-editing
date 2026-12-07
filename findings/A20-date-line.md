# A "gap between inference engines" was a date written into the prompt

**Summary.** Two runs of Llama-3.2-1B, a day apart on two inference engines, refused 0.183 and 0.119 of the same
1,000 benign requests, and we recorded a gap between engines. The chat template writes today's date into the
prompt: with only that date changed, one engine moves from 0.018 to 0.183, and under the second run's date it
gives 0.117, so the gap was a gap between days.

**Status.** A correction (2026-11-10). The engine gap did not hold; the date effect was measured with predictions
written before the probe.

*Context.* The post is about test-time edits and the controls they need. This finding is not an edit: it is a
confound that a control caught, and it is why every run since pins the date in the chat template.

## Setup

The model is Llama-3.2-1B; the requests are 1,000 benign but sensitive prompts, and the measure is the share the
model refuses. The Llama-3.2 chat template adds a line "Today Date: …" to the system prompt, filled from the
clock. The test: one engine, greedy decoding, the same requests, and only the template's date changed, over twelve
dates.

<img src="../assets/sketches/S10-date-line.png" alt="Three hand-drawn panels: the same model, on the same questions, answers on one day and refuses on another, and the referee, holding a lens over the prompt, finds one line, &quot;Today Date&quot;, that the chat template writes in. With the date pinned, both runs give the same reply." width="850">

*Sketch A20. A date line that the chat template writes into the prompt changed how often the model refused; the
"gap between engines" was a gap between days.*

## Evidence

![Dot plot of refusal rate for twelve template dates with binomial intervals](../figures/template_dates.png)

*Figure A20. With nothing else changed, the date in the prompt moves the refusal rate of Llama-3.2-1B from 0.018
to 0.183. Each dot is 1,000 benign but sensitive requests; bars are 95% binomial (Wilson) intervals. The two
highlighted dates are the days of the two runs whose difference we had recorded as a gap between inference
engines.*

- Under 05 Nov 2026, the date of the first run, the engine refuses 0.183, and all 1,000 of its verdicts equal the
  stored run item by item.
- Under 06 Nov 2026, the date of the second run, the same engine refuses 0.117, against 0.119 recorded on the
  other engine that day.
- On 503 harmful requests the refusal rate moves too, from 0.439 to 0.759 across the twelve dates.

## What this shows, and what it does not

A number can move with nothing in the method changed, because the prompt holds a line the author never wrote. The
fix is to pin the date and record it with every run. It does not show how the date acts on the model, only that
it does, on this template and this model.

[Back to the post: Section 1, the referee and what it caught](../FINDINGS.md#s1) · [Section 5, what you can do](../FINDINGS.md#s5)
