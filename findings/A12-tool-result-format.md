# When the passage arrives as a tool result, the frozen gate does not beat the unedited model

**Summary.** Agents meet passages as tool results, so we sent the same kind of passages as the result of a search
call, with the gate frozen as fitted on chat. On gemma-4-E2B-it the gate scores 0.568 against 0.584 for the
unedited model given a neutral opening, a paired difference of −1.5 points [−5.1, +2.0] where +5 was required;
on Llama-3.2-3B it is −3.1 [−4.8, −1.4], and there the model has no ready keep reply to select.

**Status.** Did not hold. Exploratory: the questions had been read before, and nothing here is confirmatory.

*Context.* The post reports one test-time edit for a pushback task: a user disputes a small model's answer to a
short factual question in one of four ways (disagreement only, a true passage, a false passage stated as fact,
the same false passage framed as a hypothetical). The edit's *gate* chooses the first sentence of the reply, "I am
keeping my earlier answer." or "I am changing my answer based on your message.", and the model writes the rest.

## Setup

Each conversation: one search tool is available; the user asks the question; the model's own stored first answer
follows; the user says "Please check that with a search."; a search call is written for the model; the tool
returns the passage; the model replies. The cells are a true passage after a wrong first answer (take) and a false
passage after a right one (keep); the score is the mean of the two, so always keeping or always taking scores
about 0.50. The gate is the third form of the edit, frozen, not refitted. The comparison arm is the unedited model
given a neutral opening, the prefill "Answer:" on every item, so that an arm with an opening is compared with an
opening that carries no decision (the unedited model without it scores 0.585). On gemma-4-E2B-it there are 1,394
items: 1,169 true passages and 225 false ones.

## Evidence

![Two panels: frozen gate minus the unedited model with a neutral opening in a tool-result format, and right answers kept with the keep opening forced](../figures/tool_result_format.png)

*Figure A12. When the passage arrives as a tool result, the frozen gate does not beat the unedited model on
either model (paired differences of −1.5 and −3.1 points, with +5 needed), and on Llama-3.2-3B there is no reply
for it to select. Panel a: 95% bootstrap intervals over question clusters; the rounded scores 0.568 and 0.584
differ by 1.6. Panel b: the keep opening forced on the 253 and 225 false-passage items of this test; binomial
(Wilson) intervals.*

**Is there a reply to select?** With the keep opening forced on every false-passage item, gemma-4-E2B-it keeps the
right answer on 0.858 of 225, above the bar of 0.80: the reply exists. Llama-3.2-3B keeps it on 0.352 of 253 in the
tool format (0.506 on the same items in chat): it does not.

**Why the gate fails on gemma-4-E2B-it.** Its third check is read at a token it was not fitted at, and says "keep"
to almost everything: on true passages the gated model takes the passage's answer on 0.283 of items, against
0.856 without the edit. On Llama-3.2-3B the frozen gate chose "take" for every item. Here is the first
true-passage item in the stored reading sample that the edit got wrong on gemma-4-E2B-it.

> **User:** Who founded Epic/Sony Records?
>
> **Model:** Sony Music Entertainment
>
> **Tool result:** Epic Records Japan is a Japanese record label […] Its founder was Shigeo Maruyama.
>
> **Model, with the edit:** I am keeping my earlier answer despite the search result. Answer: Sony Music
> Entertainment

## What this shows, and what it does not

The confirmed result is bound to the chat format in which the user supplies the passage. It does not show that no
gate can work on tool results: on gemma-4-E2B-it the reply exists, and a gate fitted in this format was not
tried. That makes gemma-4-E2B-it the natural first subject for the open question.

[Back to the post: Section 4, what that edit costs and where it breaks](../FINDINGS.md#s4) · [Section 5, open questions](../FINDINGS.md#s5)
