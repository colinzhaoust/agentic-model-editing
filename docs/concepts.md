# The pieces of an experiment

```text
controller -> session -> tools -> subject
                 |                  |
                 +-- commit --------+
                 +-- confirm -> referee -> result.json
                       sealed questions + paired controls
```

A **Subject** wraps a model, reversible edit stack and pass meter. The fake and Hugging Face backends implement the same protocol. `subject.native` exposes the native object for a tool that declares a backend restriction.

A **Tool** is one decorated function. Read tools return numbers, strings, lists or dictionaries. Edit tools return an `Edit`, whose apply function returns an undo function. Creating an edit does not push it. The session applies policy edits in a context and always pops them. Calling an edit through `session.tools` returns a plain {tool, args} policy step; use `evaluate` to test a policy.

A **Problem** supplies practice, dev and sealed confirm items. Each item has an id and a question group. Renderers create prompts, graders return scores in [0, 1], and elicitors supply prompt baselines. A callable elicitor transforms each prompt; a string becomes a system instruction; a `Baseline` can also change decoding or a chat-template argument for its own arm ([add a problem](add-a-problem.md#baselines-that-are-switches)). `mean_over_cases` gives each named case equal weight.

A **Policy** is a list of edit calls. `[]` is identity. A **Route** uses a read tool's per-item scores to choose one of two policies. Branches are evaluated as batches. Here is a probe that chooses between reply prefixes:

```python
# tested
policy = {"route": {
    "score": {"tool": "probe.score", "args": {"layer": 0, "vector": [0., 1.] + [0.]*10}},
    "threshold": 0.1,
    "above": [{"tool": "reply.prefix", "args": {"text": "Think: "}}],
    "below": []}}
from agentic_model_editing.policy import validate_policy
validate_policy(policy)
```

A **Session** exposes public items, validated tools, remaining budget, a scratch store, `evaluate`, `commit` and `confirm`. `Ref("direction")` or `{"$ref": "direction"}` retrieves a JSON value from the store. Committing resolves references and copies the policy. Confirm requires an explicit commit and runs once, closes the session and charges the referee. A sealed-data violation invalidates the session even if a controller catches its exception. Python object privacy is a contract, not a security boundary; use a separate process for untrusted code.

A **Referee** consumes aligned arms and groups. The default computes three paired differences. Another metric can add constraints, such as no harm on protected items. The **result record** binds these controls, versions, model identity, fingerprints and accounting. A missing control makes a report invalid.

Every component version is `N-X`. Change N when results stop being comparable; change X for interface or documentation changes. Reports refuse comparisons across different problem or referee names or N values. The short public import list is in `agentic_model_editing.__all__`; advanced helpers live in their named modules.
