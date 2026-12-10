# Agentic model editing: curated related work

Research on controllers that inspect, edit, or steer models, their intervention tools, and evaluation with controls.

Generated from `papers.yaml`; verification reflects the source notes dated 2026-12-02, not a new check.

<a id="map"></a>

<a href="../space/map.md"><img src="../assets/map/space_map.png" alt="A grid of the related work: columns say where an edit acts, rows say who chose it, each cell shows how many listed works fall in it, and this repository's own results are stars." width="850"></a>

Every entry names its cell on [the map of the space](../space/map.md): the first edit site it lists and who chose
the edit. `comparisons named` lists the comparisons that our short `judged by` summary names; it is a lower
bound, and a comparison that is missing from it is not stated in our summary, which is different from not done.
`in this repository` names the built-in components that perform the work's core operation, or says
`not implemented here`; each name links to its row in [methods in code](../space/methods_in_code.md).
Entries marked ★ *ours* are this repository's own results, placed by the same rule.

## Contents

- [The map](#map)
- [Start here](#start-here)
- [Agents that interpret or edit models](#controllers)
- [The edit and tool space](#tools)
- [Read-outs and controllers inside the model](#readouts)
- [Model merging and souping](#merging)
- [Evaluation discipline](#evaluation)
- [Negative and cautionary results](#cautionary)
- [Open directions](#open-directions)

## Start here

- [Returning to the Neuron Basis for Interpretability, Part 2: Using Neurons For Safety Applications](#neuron-basis-applications)
- [Self-WSP: Can Language Models Improve Themselves Through Weight-Space Programming?](#self-wsp)
- [Human Interventions as Labels: Localizing, Steering, and (Sometimes) Editing the Computations Behind LLM Agent Failures](#human-interventions)
- [Auditing language models for hidden objectives](#hidden-objective-auditing)
- [AxBench: Steering LLMs? Even Simple Baselines Outperform Sparse Autoencoders](#axbench)
- [A Multimodal Automated Interpretability Agent (MAIA)](#maia)
- [Evolutionary Optimization of Model Merging Recipes](#evolutionary-merging)
- [Steering Llama 2 via Contrastive Activation Addition (CAA)](#caa)

How entries are chosen, and how the first set was checked, is in [CONTRIBUTING.md](CONTRIBUTING.md).

<a id="controllers"></a>

## Agents that interpret or edit models

### Interpretability agents

<a id="feature-discovery-agents"></a>

- **Automated Interpretability and Feature Discovery in Language Models with Agents** — Marin-Llobet et al., arXiv, 2026-05-02. [paper](https://arxiv.org/abs/2605.01555)
  edited: prompt · chosen by: agent · judged by: competing hypotheses tested with prompt controls
  map: [prompt × an agent](../space/map.md#cell-prompt-agent) · in this repository: not implemented here
  Agents test feature explanations and discover features through activation-space neighbours.

<a id="neuronscope"></a>

- **NeuronScope: A Multi-Agent Framework for Explaining Polysemantic Neurons in Language Models** — Liu et al., arXiv, 2026-01-07. [paper](https://arxiv.org/abs/2601.03671)
  edited: none · chosen by: agent · judged by: Simulated-vs-true activation correlation on three LLMs' neurons; ablation without refinement agent; single-pass baselines
  map: [read only × an agent](../space/map.md#cell-none-agent) · in this repository: not implemented here
  Multiple agents separate explanations of polysemantic neurons.

<a id="investigator-agents"></a>

- **Eliciting Language Model Behaviors with Investigator Agents** — Li et al. (Transluce), arXiv, 2025-02-03. [paper](https://arxiv.org/abs/2502.01236)
  edited: prompt · chosen by: agent · judged by: Attack success on AdvBench, hallucination and string elicitation; compared with GCG and adaptive attacks
  map: [prompt × an agent](../space/map.md#cell-prompt-agent) · in this repository: not implemented here
  Trained investigators search for prompts that elicit specified behaviours.

<a id="monitor"></a>

- **Monitor: An AI-Driven Observability Interface** — Transluce, blog, 2024-10-23. [code](https://github.com/TransluceAI/observatory) [page](https://transluce.org/observability-interface)
  edited: activations · chosen by: human · judged by: Accuracy on 1,280 number-comparison queries after deactivating neurons, against random neuron sets
  map: [activations × a human](../space/map.md#cell-activations-human) · comparisons named: placebo · in this repository: not implemented here
  A neuron-description interface lets users steer model behaviour.

<a id="maia"></a>

- **A Multimodal Automated Interpretability Agent (MAIA)** — Rott Shaham et al. (MIT CSAIL), ICML 2024, 2024-04-22. [paper](https://arxiv.org/abs/2404.14394) [code](https://github.com/multimodal-interpretability/maia)
  edited: none · chosen by: agent · judged by: Neuron descriptions on trained and synthetic ground-truth vision neurons, compared with human experimenters
  map: [read only × an agent](../space/map.md#cell-none-agent) · comparisons named: human · in this repository: not implemented here
  An agent iterates through tool-based experiments to investigate model components.

<a id="find"></a>

- **FIND: A Function Description Benchmark for Evaluating Interpretability Methods** — Schwettmann et al. (MIT), NeurIPS 2023 D&B, 2023-09-07. [paper](https://arxiv.org/abs/2309.03886)
  edited: none · chosen by: na · judged by: planted-function benchmark
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  Known functions provide targets for evaluating interpretability methods.

### Auditing and debugging agents

<a id="rl-alignment-auditors"></a>

- **Training Alignment Auditors via Reinforcement Learning** — Anthropic, blog, 2026-10-15. [paper](https://arxiv.org/abs/2608.25460) [code](https://github.com/paulrosu11/training-auditing-agents-public) [page](https://alignment.anthropic.com/2026/training-alignment-auditors/)
  edited: training · chosen by: training · judged by: Audit quality, calibration and realism on planted-behaviour targets; versus Opus 4.6 and pointwise rewards
  map: [trained in × training](../space/map.md#cell-training-training) · in this repository: not implemented here
  Reinforcement learning trains alignment auditors.

<a id="automated-misalignment-research"></a>

- **Automated Subtle Emergent Misalignment Research** — Anthropic, blog, 2026-10. [page](https://alignment.anthropic.com/2026/automated-em-search/)
  edited: none · chosen by: agent · judged by: Six misalignment evaluations, two held out, with monitor-flag penalty; compared with known emergent-misalignment datasets
  map: [read only × an agent](../space/map.md#cell-none-agent) · comparisons named: held_out · in this repository: not implemented here
  A Claude agent searches for benign-looking fine-tuning data that induces misalignment in a small model while evading a training-data monitor.

<a id="natural-language-autoencoders"></a>

- **Natural Language Autoencoders Produce Unsupervised Explanations of LLM Activations** — Fraser-Taliente et al. (Anthropic), Transformer Circuits, 2026-05-07. [page](https://transformer-circuits.pub/2026/nla/)
  edited: activations · chosen by: training · judged by: automated auditing benchmark against SAE and black-box baselines
  map: [activations × training](../space/map.md#cell-activations-training) · in this repository: not implemented here
  Autoencoders translate residual activations into text and reconstruct activations for interpretation and auditing.

<a id="introspection-adapters"></a>

- **Introspection Adapters: Training LLMs to Report Their Learned Behaviors** — Anthropic, blog, 2026-04-28. [paper](https://arxiv.org/pdf/2604.16812) [code](https://github.com/safety-research/introspection-adapters) [page](https://alignment.anthropic.com/2026/introspection-adapters/)
  edited: weights · chosen by: training · judged by: Investigator success on AuditBench's 56 models versus prior black-box and white-box auditing methods
  map: [weights × training](../space/map.md#cell-weights-training) · in this repository: not implemented here
  Adapters elicit reports about a model's learned behaviours.

<a id="auditbench"></a>

- **AuditBench: Evaluating Alignment Auditing Techniques on Models with Hidden Behaviors** — Anthropic, blog, 2026-03. [page](https://alignment.anthropic.com/2026/auditbench/)
  edited: none · chosen by: na · judged by: finetunes with hidden behaviours
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A benchmark tests auditing techniques on models with hidden behaviours.

<a id="persona-features"></a>

- **Persona Features Control Emergent Misalignment** — Wang et al. (OpenAI), arXiv, 2025-06-24. [paper](https://arxiv.org/abs/2506.19823)
  edited: activations · chosen by: na · judged by: GPT-4o-graded misalignment on 44 prompts under latent steering; controls fine-tuned on correct data
  map: [activations × the shelf](../space/map.md#cell-activations-na) · in this repository: not implemented here
  SAE model comparisons identify a persona feature associated with detecting and steering misalignment.

<a id="hidden-objective-auditing"></a>

- **Auditing language models for hidden objectives** — Marks et al. (Anthropic), arXiv, 2025-03-14. [paper](https://arxiv.org/abs/2503.10965)
  edited: none · chosen by: na · judged by: blind auditing game with a planted objective
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A blind auditing game tests discovery of a deliberately hidden objective.

<a id="auditing-agents"></a>

- **Building and evaluating alignment auditing agents** — Anthropic Alignment Science, blog, 2025. [page](https://alignment.anthropic.com/2025/automated-auditing/)
  edited: none · chosen by: agent · judged by: models with planted hidden objectives
  map: [read only × an agent](../space/map.md#cell-none-agent) · in this repository: not implemented here
  Claude agents use interpretability tools to investigate hidden model objectives.

### Agents that steer or edit

<a id="ours-scripted-grid"></a>

- **Scripted grid: a fixed search over edits under a 25-pass budget** ★ *ours* — This project, this repository, 2026-12. [findings](../FINDINGS.md)
  edited: decoding, activations · chosen by: scripted · judged by: Unedited model on previously used questions, three random splits; exploratory
  map: [decoding × a script](../space/map.md#cell-decoding-scripted) · comparisons named: unedited · in this repository: [`grid.steer`](../space/methods_in_code.md#builtin-grid-steer), [`grid.route`](../space/methods_in_code.md#builtin-grid-route), [`reply.prefix`](../space/methods_in_code.md#builtin-reply-prefix), [`steer.add_direction`](../space/methods_in_code.md#builtin-steer-add_direction), [`probe.score`](../space/methods_in_code.md#builtin-probe-score)
  A fixed grid search over reply openings, mean steering and routers lands on a probe that chooses between fixed openings, the reference an agent will face.

<a id="ame-vlm-adaptation"></a>

- **Few-Shot Adaptation of Vision-Language Models via Agentic Model Editing** — Zhao et al., arXiv, 2026-11-25. [paper](https://arxiv.org/abs/2611.34036)
  edited: weights, activations · chosen by: agent · judged by: few-shot accuracy on 11 image datasets; program validated on a support set
  map: [weights × an agent](../space/map.md#cell-weights-agent) · in this repository: not implemented here
  An agent inspects a CLIP model and writes a per-domain adaptation program; it uses the name Agentic Model Editing for the method.

<a id="ours-agents-with-recipes"></a>

- **Agents with recipes: agent sessions with scripted recipes as tools** ★ *ours* — This project, this repository, 2026-11. [findings](../FINDINGS.md)
  edited: activations, attention · chosen by: agent · judged by: Best scripted recipe and unedited model on 200 held-out items; nine sessions
  map: [activations × an agent](../space/map.md#cell-activations-agent) · comparisons named: unedited, held_out · in this repository: [`external`](../space/methods_in_code.md#builtin-external), [`read.mean_difference`](../space/methods_in_code.md#builtin-read-mean_difference), [`steer.add_direction`](../space/methods_in_code.md#builtin-steer-add_direction), [`head.scale`](../space/methods_in_code.md#builtin-head-scale)
  Of nine agent sessions with two scripted recipes as tools, two lost to the best recipe alone, six were level and one won while damaging a control task.

<a id="human-interventions"></a>

- **Human Interventions as Labels: Localizing, Steering, and (Sometimes) Editing the Computations Behind LLM Agent Failures** — Zavattari et al., arXiv, 2026-10-15. [paper](https://arxiv.org/abs/2610.21708)
  edited: activations · chosen by: training · judged by: held-out over-asks compared against random directions
  map: [activations × training](../space/map.md#cell-activations-training) · comparisons named: placebo, held_out · in this repository: not implemented here
  Human intervention labels identify computations behind excessive clarification and support learned steering directions.

<a id="social-simulation-steering"></a>

- **Interpreting and Steering LLM Agents for Social Simulations** — Fan et al., arXiv, 2026-09-14. [paper](https://arxiv.org/abs/2609.16436)
  edited: prompt, activations · chosen by: na · judged by: prompt, SAE-feature and probe steering comparisons
  map: [prompt × the shelf](../space/map.md#cell-prompt-na) · comparisons named: prompt · in this repository: not implemented here
  Social-simulation experiments compare prompting with feature and probe steering of agents.

<a id="agent-mechsuits"></a>

- **Agent MechSuits: Mechanistic Subspace Safety Steering for Multi-Turn CLI Agents** — Luo et al., NeurIPS 2026, 2026-06-21. [paper](https://arxiv.org/abs/2606.22673)
  edited: activations · chosen by: scripted · judged by: Detection F1 and attack success on 194-task MAS benchmark; versus LLM judges, guardrails, RepE
  map: [activations × a script](../space/map.md#cell-activations-scripted) · in this repository: not implemented here
  Runtime detection triggers representation-subspace steering for coding agents.

### Weight-space programming and self-editing

<a id="editable-vision-models"></a>

- **Training Vision Models for LLM-Driven Weight-Space Programming** — Ropinski et al., arXiv, 2026-11-19. [paper](https://arxiv.org/abs/2611.26408) [page](https://viscom.uni-ulm.de/wsp)
  edited: training, weights · chosen by: training · judged by: Edit success and side effects on held-out images; versus standard, label-smoothing, gradient-based editable training
  map: [trained in × training](../space/map.md#cell-training-training) · comparisons named: held_out · in this repository: not implemented here
  Target vision networks are trained to facilitate subsequent language-model weight edits.

<a id="wsp-without-transformers"></a>

- **Weight-Space Programming Doesn't Need Transformers** — Ok and Lee, arXiv, 2026-11-17. [paper](https://arxiv.org/abs/2611.22055)
  edited: weights · chosen by: agent · judged by: Multiple-choice test accuracy from ten labelled examples; versus LLM-written Transformers
  map: [weights × an agent](../space/map.md#cell-weights-agent) · in this repository: not implemented here
  Given ten labelled examples and a free choice of architecture, frontier LLMs hand-wrote sparse fact tables; the best reached 54.4% accuracy, above a Transformer written by the same LLM.

<a id="same-fix-different-weights"></a>

- **Same Fix, Different Weights: Replicating Weight-Space Programming with Claude** — Kundu (TCG Crest), arXiv, 2026-11-16. [paper](https://arxiv.org/abs/2611.20953)
  edited: weights · chosen by: agent · judged by: Ten pre-registered experiments; MATH-500, GSM8K, IFEval versus unedited; untrained-network and permutation controls
  map: [weights × an agent](../space/map.md#cell-weights-agent) · comparisons named: unedited · in this repository: not implemented here
  A pre-registered replication with Claude Opus 5.5 raised Qwen3.5-0.8B on MATH-500 from 6.7% to 58.1% against the unedited model, through output-side edits rather than the published loop direction.

<a id="weightbench"></a>

- **WeightBench: Evaluating Language Models as Weight-Space Programmers** — Marasini et al., arXiv, 2026-11-13. [paper](https://arxiv.org/abs/2611.18553)
  edited: weights · chosen by: agent · judged by: 42 tasks in five tracks
  map: [weights × an agent](../space/map.md#cell-weights-agent) · in this repository: not implemented here
  A weight-programming benchmark spans reading, fixing, writing, impossible-edit recognition, and compression tasks.

<a id="wsp-backdoors"></a>

- **Can LLMs Write Backdoors? An Empirical Security Study of Weight-Space Programming** — Wang et al., arXiv, 2026-11-12. [paper](https://arxiv.org/abs/2611.17395)
  edited: weights · chosen by: agent · judged by: Attack success, clean accuracy and parameters changed; five LLM editors on three target models
  map: [weights × an agent](../space/map.md#cell-weights-agent) · in this repository: not implemented here
  A security study examines weight-space programming as a backdoor attack surface.

<a id="wsp-reasoning-critique"></a>

- **Can an LLM Actually Reason and Program about Neural Network's Weights or is it just memorization on steroids?** — Ahmed, arXiv, 2026-11-05. [paper](https://arxiv.org/abs/2611.08070)
  edited: weights · chosen by: agent · judged by: Claude Opus 5.5 reading raw CNN weights across five image datasets; label-permutation test
  map: [weights × an agent](../space/map.md#cell-weights-agent) · comparisons named: placebo · in this repository: not implemented here
  A study questions whether weight-space programming demonstrates reasoning rather than memorization.

<a id="iwibench"></a>

- **IWIBench: Evaluating Gradient-Free Model Driven Intra-weight Injection** — von Csefalvay et al., arXiv, 2026-11-05. [paper](https://arxiv.org/abs/2611.08647)
  edited: weights · chosen by: agent · judged by: Ten text-editing objectives on Gemma 3 4B IT; validator compares with unedited target
  map: [weights × an agent](../space/map.md#cell-weights-agent) · comparisons named: unedited · in this repository: not implemented here
  A benchmark has editor models patch a smaller model's weights for ten text-editing objectives; two frontier models lead by a wide margin and no editor solved structured response.

<a id="wsp-random-direction-controls"></a>

- **Weight-space programming on a laptop: replicating a loop-fixing weight edit** — kyle-chalmers (GitHub), GitHub, 2026-11-04. [code](https://github.com/kyle-chalmers/weight-space-programming)
  edited: weights · chosen by: agent · judged by: 50 GSM8K problems, three seeds; versus unedited and random-direction edits on same neurons
  map: [weights × an agent](../space/map.md#cell-weights-agent) · comparisons named: unedited, placebo · in this repository: not implemented here
  On 50 GSM8K problems the published Qwen3.5-0.8B edit scored 63.3%, against 17.3% unedited and 26.7% for a random direction on the same neurons, all with thinking on.

<a id="wsp-claude-replication"></a>

- **Weight-Space Programming Replication** — Khajavi, GitHub, 2026-11-03. [code](https://github.com/MatinKhajavi/Weight-Space-Programming) [page](https://huggingface.co/mtkhajavi/Qwen3.5-0.8B-math-edit-opus-5.5-50-passes)
  edited: weights · chosen by: agent · judged by: MATH-500, GSM8K, IFEval with the original evaluator; versus unedited and published edits
  map: [weights × an agent](../space/map.md#cell-weights-agent) · comparisons named: unedited · in this repository: not implemented here
  With Claude Opus 5.5 as editor, a 50-pass edit that zeroes three attention heads and scales one MLP neuron by two raised Qwen3.5-0.8B on MATH-500 from 8.8% to 54.4%.

<a id="sparks-wsp"></a>

- **Sparks of Weight-Space Programming: LLMs can natively read & write neural network weights** — Takehi et al. (MIT CSAIL), blog, 2026-11-02. [page](https://rikiyat.github.io/blog/weight-space-programming)
  edited: weights · chosen by: agent · judged by: MATH-500, GSM8K, IFEval before/after edits; MinAtar and Go against PPO; held-out sets
  map: [weights × an agent](../space/map.md#cell-weights-agent) · comparisons named: unedited, held_out · in this repository: not implemented here
  A language model inspects and modifies network weights without gradients; a later response says turning thinking off raises the base score but does not fix the weights.

<a id="weight-space-survey"></a>

- **A Survey of Weight Space Learning: Understanding, Representation, and Generation** — Han et al., arXiv, 2026-03-10. [paper](https://arxiv.org/abs/2603.10090) [page](https://github.com/Zehong-Wang/Awesome-Weight-Space-Learning)
  edited: none · chosen by: na · judged by: not applicable (survey)
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A survey organizes methods that treat neural network weights as data.

<a id="seal"></a>

- **Self-Adapting Language Models (SEAL)** — Zweiger et al. (MIT), arXiv, 2025-06-12. [paper](https://arxiv.org/abs/2506.10943) [code](https://github.com/Continual-Intelligence/SEAL)
  edited: weights, training · chosen by: agent · judged by: downstream effect of self-edits
  map: [weights × an agent](../space/map.md#cell-weights-agent) · in this repository: not implemented here
  A model generates finetuning data and directives, with reinforcement learning rewarding their downstream effects.

### Benchmarks for interpretability agents

<a id="mechanistic-safety-survey"></a>

- **Understanding AI from the Inside: The State of Mechanistic Interpretability for AI Safety** — Barez et al., arXiv, 2026-11-05. [paper](https://arxiv.org/abs/2611.08438)
  edited: none · chosen by: na · judged by: not applicable (survey)
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A survey reviews mechanistic interpretability for AI safety.

<a id="saescientist-bench"></a>

- **SAEScientist-Bench: Can AI Agents Conduct Autonomous SAE Interpretability Research?** — Tan et al., arXiv, 2026-09-08. [paper](https://arxiv.org/abs/2609.09113)
  edited: activations · chosen by: agent · judged by: expert comparison, especially causal steering
  map: [activations × an agent](../space/map.md#cell-activations-agent) · comparisons named: human · in this repository: not implemented here
  Agents search a large SAE feature collection but lag experts on causal steering tasks.

<a id="chive"></a>

- **Would This Change Your Answer? (CHIVE)** — Anthropic, blog, 2026-08. [page](https://alignment.anthropic.com/2026/chive/)
  edited: prompt · chosen by: na · judged by: predicting behaviour under counterfactual prompt edits
  map: [prompt × the shelf](../space/map.md#cell-prompt-na) · in this repository: not implemented here
  Counterfactual prompt changes test whether explanations predict model behaviour.

<a id="mib"></a>

- **MIB: A Mechanistic Interpretability Benchmark** — Mueller et al., ICML 2025, 2025-04-17. [paper](https://arxiv.org/abs/2504.13151)
  edited: none · chosen by: na · judged by: circuit-localisation and causal-variable benchmark
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A benchmark evaluates circuit localization and causal variables.

<a id="interpbench"></a>

- **InterpBench: Semi-Synthetic Transformers for Evaluating Mechanistic Interpretability Techniques** — Gupta et al., arXiv, 2024-07-19. [paper](https://arxiv.org/abs/2407.14494)
  edited: none · chosen by: na · judged by: known ground-truth circuits
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  Semi-synthetic transformers supply known circuits for evaluating interpretability techniques.

<a id="tools"></a>

## The edit and tool space

### Activation steering

<a id="manifold-steering"></a>

- **Steering Along Manifolds to Control Neural Networks** — Wurgaft et al. (Goodfire), blog, 2026-05-07. [paper](https://arxiv.org/abs/2605.05115) [page](https://www.goodfire.com/research/manifold-steering)
  edited: activations · chosen by: na · judged by: Days-of-week case study on Llama-3.1 8B; output distributions compared with linear steering
  map: [activations × the shelf](../space/map.md#cell-activations-na) · in this repository: not implemented here
  Steering along a concept's curved representation manifold is compared with adding a linear steering vector.

<a id="belief-dynamics"></a>

- **Belief Dynamics Reveal the Dual Nature of In-Context Learning and Activation Steering** — Bigelow et al. (Goodfire), arXiv, 2025-11-01. [paper](https://arxiv.org/abs/2511.00617) [page](https://www.goodfire.com/research)
  edited: prompt, activations · chosen by: na · judged by: Held-out prediction of Llama-3.1-8B persona behaviour across shots and steering magnitude; cross-validated
  map: [prompt × the shelf](../space/map.md#cell-prompt-na) · comparisons named: held_out · in this repository: not implemented here
  A Bayesian belief-updating model predicts LLM behaviour under both in-context examples and activation steering.

<a id="easysteer"></a>

- **EasySteer: A Unified Framework for High-Performance and Extensible LLM Steering** — Xu et al., EMNLP 2026 System Demonstrations, 2025-09-29. [paper](https://arxiv.org/abs/2509.25175) [code](https://github.com/ZJU-REAL/EasySteer)
  edited: activations · chosen by: na · judged by: Inference speed versus pyreft and repeng; TruthfulQA, GSM8K, MATH500 against unsteered models
  map: [activations × the shelf](../space/map.md#cell-activations-na) · comparisons named: unedited · in this repository: not implemented here
  A framework integrates steering interventions with model inference.

<a id="hypersteer"></a>

- **HyperSteer: Activation Steering at Scale with Hypernetworks** — Sun et al., arXiv, 2025-06-03. [paper](https://arxiv.org/abs/2506.03292)
  edited: activations · chosen by: training · judged by: AxBench comparison with prompting
  map: [activations × training](../space/map.md#cell-activations-training) · comparisons named: prompt · in this repository: not implemented here
  A hypernetwork converts text into steering vectors.

<a id="seal-reasoning-calibration"></a>

- **SEAL: Steerable Reasoning Calibration of Large Language Models for Free** — Chen et al., arXiv, 2025-04-07. [paper](https://arxiv.org/abs/2504.07986) [code](https://github.com/VITA-Group/SEAL)
  edited: activations · chosen by: scripted · judged by: Accuracy and reasoning tokens on Math500, GSM8K, LiveCodeBench; R1-Distill and QwQ
  map: [activations × a script](../space/map.md#cell-activations-scripted) · in this repository: not implemented here
  A steering vector that damps reflection and transition thoughts during decoding raised accuracy by up to 11% while cutting reasoning tokens by 11.8% to 50.4%.

<a id="thinkedit"></a>

- **ThinkEdit: Interpretable Weight Editing to Mitigate Overly Short Thinking in Reasoning Models** — Sun et al., EMNLP 2025, 2025-03-27. [paper](https://arxiv.org/abs/2503.22048) [code](https://github.com/Trustworthy-ML-Lab/ThinkEdit)
  edited: weights, attention · chosen by: scripted · judged by: Accuracy on several math benchmarks, overall and on short-reasoning outputs
  map: [weights × a script](../space/map.md#cell-weights-scripted) · in this repository: not implemented here
  Removing a reasoning-length direction from the output weights of about 4% of attention heads raised math accuracy by 3.34% overall and 6.39% on short-reasoning outputs.

<a id="spare"></a>

- **Steering Knowledge Selection Behaviours in LLMs via SAE-Based Representation Engineering** — Zhao et al., NAACL 2025, 2024-10-21. [paper](https://arxiv.org/abs/2410.15999)
  edited: activations · chosen by: scripted · judged by: Open-domain QA knowledge selection versus representation-engineering and contrastive-decoding methods
  map: [activations × a script](../space/map.md#cell-activations-scripted) · in this repository: not implemented here
  Pre-trained sparse autoencoder features steer whether a model answers from context or from memory, without training, after conflict signals are found at mid-layers.

<a id="cast"></a>

- **Programming Refusal with Conditional Activation Steering (CAST)** — Lee et al. (IBM), ICLR 2025, 2024-09-06. [paper](https://arxiv.org/abs/2409.05907) [code](https://github.com/IBM/activation-steering)
  edited: activations · chosen by: scripted · judged by: Refusal rate on Sorry-Bench versus Alpaca prompts; against unsteered, unconditional steering, prompting baseline
  map: [activations × a script](../space/map.md#cell-activations-scripted) · comparisons named: unedited, prompt · in this repository: [`probe.fit_mean_difference`](../space/methods_in_code.md#builtin-probe-fit_mean_difference), [`probe.score`](../space/methods_in_code.md#builtin-probe-score), [`steer.add_direction`](../space/methods_in_code.md#builtin-steer-add_direction), [`grid.route`](../space/methods_in_code.md#builtin-grid-route)
  A condition vector gates application of a behavioural steering vector.

<a id="reft"></a>

- **ReFT: Representation Finetuning for Language Models** — Wu et al. (Stanford), NeurIPS 2024, 2024-04-04. [paper](https://arxiv.org/abs/2404.03592) [code](https://github.com/stanfordnlp/pyreft)
  edited: activations · chosen by: training · judged by: Commonsense, arithmetic, instruction-tuning and GLUE tasks; compared with LoRA and other PEFT methods
  map: [activations × training](../space/map.md#cell-activations-training) · comparisons named: finetune · in this repository: not implemented here
  Training produces low-rank interventions on hidden states.

<a id="caa"></a>

- **Steering Llama 2 via Contrastive Activation Addition (CAA)** — Panickssery (Rimsky) et al., ACL 2024, 2023-12-09. [paper](https://arxiv.org/abs/2312.06681) [code](https://github.com/nrimsky/CAA)
  edited: activations · chosen by: scripted · judged by: Multiple-choice behavioural questions and open-ended generation on Llama 2 Chat; versus finetuning, system prompts
  map: [activations × a script](../space/map.md#cell-activations-scripted) · comparisons named: prompt, finetune · in this repository: [`read.mean_difference`](../space/methods_in_code.md#builtin-read-mean_difference), [`steer.add_direction`](../space/methods_in_code.md#builtin-steer-add_direction)
  Differences between activation means define steering directions.

<a id="representation-engineering"></a>

- **Representation Engineering: A Top-Down Approach to AI Transparency** — Zou et al., arXiv, 2023-10-02. [paper](https://arxiv.org/abs/2310.01405) [code](https://github.com/andyzoujm/representation-engineering)
  edited: activations · chosen by: na · judged by: TruthfulQA, ETHICS, MACHIAVELLI; versus zero-shot, few-shot, CCS, ActAdd; unmodified-model control
  map: [activations × the shelf](../space/map.md#cell-activations-na) · comparisons named: unedited, prompt · in this repository: not implemented here
  Representation reading vectors also support behavioural control.

<a id="actadd"></a>

- **Steering Language Models With Activation Engineering (ActAdd)** — Turner et al., arXiv, 2023-08-20. [paper](https://arxiv.org/abs/2308.10248)
  edited: activations · chosen by: scripted · judged by: IMDb sentiment shift and RealToxicityPrompts detoxification; versus prompting, FUDGE, PREADD; random-vector control
  map: [activations × a script](../space/map.md#cell-activations-scripted) · comparisons named: prompt, placebo · in this repository: [`read.mean_difference`](../space/methods_in_code.md#builtin-read-mean_difference), [`steer.add_direction`](../space/methods_in_code.md#builtin-steer-add_direction)
  Activation differences from paired prompts provide a steering intervention.

<a id="iti"></a>

- **Inference-Time Intervention: Eliciting Truthful Answers from a Language Model (ITI)** — Li et al., NeurIPS 2023, 2023-06-06. [paper](https://arxiv.org/abs/2306.03341) [code](https://github.com/likenneth/honest_llama)
  edited: activations · chosen by: scripted · judged by: TruthfulQA true×informative and MC accuracy; versus fine-tuning, few-shot prompting, random and CCS directions
  map: [activations × a script](../space/map.md#cell-activations-scripted) · comparisons named: prompt, placebo, finetune · in this repository: not implemented here
  Probes select attention heads for shifts along truth-related directions.

### Feature and neuron tools

<a id="neuron-basis-theory"></a>

- **Returning to the Neuron Basis for Interpretability, Part 1: Answering Three Objections** — Anthropic, Alignment Science blog, 2026-11-23. [page](https://alignment.anthropic.com/2026/neuron-basis-theory/)
  edited: activations · chosen by: na · judged by: fact removal using interpretable neurons
  map: [activations × the shelf](../space/map.md#cell-activations-na) · in this repository: not implemented here
  Neuron output vectors support interpretation, including interventions that remove facts through interpretable units.

<a id="neuron-basis-applications"></a>

- **Returning to the Neuron Basis for Interpretability, Part 2: Using Neurons For Safety Applications** — Anthropic, blog, 2026-11-23. [page](https://alignment.anthropic.com/2026/neuron-basis-applications/)
  edited: activations · chosen by: agent · judged by: random neuron sets, trained vectors, unsteered responses, and output-only audits
  map: [activations × an agent](../space/map.md#cell-activations-agent) · comparisons named: unedited, placebo · in this repository: not implemented here
  Neuron read-outs support hidden-behaviour auditing and steering evaluated against random sets and trained vectors.

<a id="neuron-communities"></a>

- **Discovering Neuron Communities in Language Models** — Shilov et al. (Goodfire), blog, 2026-11-17. [paper](https://arxiv.org/abs/2611.23112) [page](https://www.goodfire.com/research/neuron-communities)
  edited: none · chosen by: na · judged by: Llama-3.1-8B; community ablation and retention tests versus ablating all MLP neurons in layers
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A Goodfire listing names this work alongside its neuron-basis research.

<a id="neurons-interpretable-basis"></a>

- **Neurons as an Interpretable Basis** — Goodfire, blog, 2026-11-10. [page](https://www.goodfire.com/research/neurons-as-an-interpretable-basis)
  edited: activations · chosen by: scripted · judged by: non-reasoning benchmarks and description-based firing prediction
  map: [activations × a script](../space/map.md#cell-activations-scripted) · in this repository: not implemented here
  Sparse neuron routing preserves benchmark performance, while agent-written descriptions predict neuron firing.

<a id="networks-clean"></a>

- **Neural Networks Are Already Clean** — Cammarata (Goodfire), blog, 2026-10-15. [page](https://already-clean.goodfire.com/)
  edited: none · chosen by: na · judged by: Essay with experiments: ImageNet vision models, Qwen3-32B neuron audits; squeezed layer versus TopK SAE
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A Goodfire listing names this work alongside its neuron-basis research.

<a id="interpreting-parameters"></a>

- **Interpreting Language Model Parameters** — Bushnaq et al. (Goodfire), blog, 2026-05-05. [code](https://github.com/goodfire-ai/param-decomp) [page](https://www.goodfire.com/research/interpreting-lm-parameters)
  edited: none · chosen by: na · judged by: 67M-parameter transformer; compared with per-layer and cross-layer transcoders, SPD; adversarial ablations
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  An index-listed work decomposes model weights into parameter components.

<a id="neuron-sparse-circuits"></a>

- **Language Model Circuits Are Sparse in the Neuron Basis** — Transluce (per search in notes), arXiv, 2026-01-30. [paper](https://arxiv.org/abs/2601.22594) [code](https://github.com/TransluceAI/circuits)
  edited: activations · chosen by: na · judged by: neuron versus SAE sparsity and subject-verb agreement control
  map: [activations × the shelf](../space/map.md#cell-activations-na) · in this repository: not implemented here
  Neuron circuits offer SAE-comparable sparsity and support interventions on subject-verb agreement.

<a id="interpretable-sparse-parameters"></a>

- **The parameters in weight-sparse transformers are interpretable** — Marin-Llobet and Heimersheim, ICML 2026, 2026. [paper](https://openreview.net/forum?id=Sx5Qth8Wmz) [page](https://icml.cc/virtual/2026/79445)
  edited: none · chosen by: na · judged by: Automated weight explanations checked on held-out data; two sparse versus two dense models
  map: [read only × the shelf](../space/map.md#cell-none-na) · comparisons named: held_out · in this repository: not implemented here
  A search snippet reports greater parameter interpretability in weight-sparse transformers than dense models.

<a id="gemma-scope-2"></a>

- **Gemma Scope 2** — Google DeepMind, blog, 2025-12-19. [paper](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/gemma-scope-2-helping-the-ai-safety-community-deepen-understanding-of-complex-language-model-behavior/Gemma_Scope_2_Technical_Paper.pdf) [page](https://deepmind.google/blog/gemma-scope-2-helping-the-ai-safety-community-deepen-understanding-of-complex-language-model-behavior/)
  edited: none · chosen by: na · judged by: Technical paper: sparsity-fidelity curves, automated interpretability scores; cross-layer transcoders compared with transcoders
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  Gemma 3 receives layer-wide SAE and transcoder resources across model sizes.

<a id="cb-sae"></a>

- **Interpretable and Steerable Concept Bottleneck Sparse Autoencoders (CB-SAE)** — Kulkarni et al. (LLNL), CVPR 2026 per LLNL, 2025-12-11. [paper](https://arxiv.org/abs/2512.10805)
  edited: activations · chosen by: na · judged by: Interpretability and steerability metrics on LLaVA and UnCLIP; versus Matryoshka BatchTopK SAE
  map: [activations × the shelf](../space/map.md#cell-activations-na) · in this repository: not implemented here
  A concept bottleneck added to a sparse autoencoder supports steering.

<a id="parameter-decomposition"></a>

- **Towards Scalable Parameter Decomposition** — Bushnaq et al. (Goodfire), blog, 2025-06-28. [paper](https://arxiv.org/abs/2506.20790) [page](https://www.goodfire.com/research/stochastic-param-decomp)
  edited: none · chosen by: na · judged by: Toy models with known ground-truth mechanisms; compared with attribution-based parameter decomposition
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  An index-listed work decomposes model weights into parameter components.

<a id="circuit-tracing-methods"></a>

- **Circuit Tracing: Revealing Computational Graphs in Language Models** — Ameisen et al. (Anthropic), Transformer Circuits, 2025-03-27. [code](https://github.com/safety-research/circuit-tracer) [page](https://transformer-circuits.pub/2025/attribution-graphs/methods.html)
  edited: none · chosen by: na · judged by: Reconstruction error, sparsity, interpretability scores versus per-layer transcoders, neurons; feature perturbation tests
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  Cross-layer transcoders and attribution graphs provide a feature-level counterpart to neuron interpretation.

<a id="biology-llm"></a>

- **On the Biology of a Large Language Model** — Lindsey et al. (Anthropic), Transformer Circuits, 2025-03-27. [code](https://github.com/safety-research/circuit-tracer) [page](https://transformer-circuits.pub/2025/attribution-graphs/biology.html)
  edited: none · chosen by: na · judged by: Case studies on Claude 3.5 Haiku; feature inhibition, amplification and swapping interventions
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  Attribution graphs are applied to Claude 3.5 Haiku in case studies of reasoning, planning, refusals and other behaviours.

<a id="gemma-scope"></a>

- **Gemma Scope: Open Sparse Autoencoders Everywhere All At Once on Gemma 2** — Lieberum et al. (Google DeepMind), arXiv, 2024-08-09. [paper](https://arxiv.org/abs/2408.05147) [page](https://huggingface.co/google/gemma-scope)
  edited: none · chosen by: na · judged by: Delta LM loss and variance unexplained against sparsity for each released autoencoder
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A released SAE collection covers Gemma 2 models.

<a id="transcoder-circuits"></a>

- **Transcoders Find Interpretable LLM Feature Circuits** — Dunefsky et al., NeurIPS 2024, 2024-06-17. [paper](https://arxiv.org/abs/2406.11944) [code](https://github.com/jacobdunefsky/transcoder_circuits/)
  edited: none · chosen by: na · judged by: Sparsity, faithfulness, human interpretability versus SAEs; greater-than circuit case study on GPT-2 small
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  Transcoders expose interpretable feature circuits in language models.

<a id="sparse-feature-circuits"></a>

- **Sparse Feature Circuits: Discovering and Editing Interpretable Causal Graphs in Language Models** — Marks et al., ICLR 2025, 2024-03-28. [paper](https://arxiv.org/abs/2403.19647) [code](https://github.com/saprmarks/feature-circuits)
  edited: activations · chosen by: na · judged by: Faithfulness versus neuron circuits; SHIFT on Bias in Bios against random-feature ablation, oracle
  map: [activations × the shelf](../space/map.md#cell-activations-na) · comparisons named: placebo · in this repository: not implemented here
  Feature circuits support model interventions through SHIFT.

### Attention and decoding

<a id="pasta"></a>

- **Tell Your Model Where to Attend: Post-hoc Attention Steering for LLMs (PASTA)** — Zhang et al., ICLR 2024, 2023-11-03. [paper](https://arxiv.org/abs/2311.02262) [code](https://github.com/QingruZhang/PASTA)
  edited: attention · chosen by: na · judged by: JSON formatting, pronoun changing, BiasBios, CounterFact; versus zero-shot, marked and few-shot prompting
  map: [attention × the shelf](../space/map.md#cell-attention-na) · comparisons named: prompt · in this repository: not implemented here
  Attention is reweighted toward marked spans on selected heads.

<a id="dola"></a>

- **DoLa: Decoding by Contrasting Layers Improves Factuality in Large Language Models** — Chuang et al., ICLR 2024, 2023-09-07. [paper](https://arxiv.org/abs/2309.03883) [code](https://github.com/voidism/DoLa)
  edited: decoding · chosen by: scripted · judged by: TruthfulQA, FACTOR, StrategyQA, GSM8K; versus greedy decoding, contrastive decoding, ITI
  map: [decoding × a script](../space/map.md#cell-decoding-scripted) · comparisons named: unedited · in this repository: not implemented here
  Contrasting layers provides a decoding intervention for factuality.

<a id="cad"></a>

- **Trusting Your Evidence: Hallucinate Less with Context-aware Decoding (CAD)** — Shi et al., NAACL 2024, 2023-05-24. [paper](https://arxiv.org/abs/2305.14739)
  edited: decoding · chosen by: scripted · judged by: CNN-DM, XSUM, MemoTrap, NQ-Swap; factuality metrics and exact match versus regular decoding
  map: [decoding × a script](../space/map.md#cell-decoding-scripted) · comparisons named: unedited · in this repository: not implemented here
  Contrastive decoding increases reliance on supplied context relative to model priors.

### Depth adaptation

<a id="depth-adaptation"></a>

- **Skip a Layer or Loop it? Test-Time Depth Adaptation of Pretrained LLMs** — Li et al., arXiv, 2025-07-10. [paper](https://arxiv.org/abs/2507.07996)
  edited: activations · chosen by: scripted · judged by: Math and commonsense reasoning benchmarks; per-sample layer chains versus the original fixed-depth model
  map: [activations × a script](../space/map.md#cell-activations-scripted) · comparisons named: unedited · in this repository: not implemented here
  Per-input search selects sequences of skipped or repeated layers.

<a id="layerskip"></a>

- **LayerSkip: Enabling Early Exit Inference and Self-Speculative Decoding** — Elhoushi et al. (Meta), ACL 2024, 2024-04-25. [paper](https://arxiv.org/abs/2404.16710) [code](https://github.com/facebookresearch/LayerSkip)
  edited: activations · chosen by: scripted · judged by: Speedups on CNN/DM summarization, coding and TOPv2 parsing across Llama models and training regimes
  map: [activations × a script](../space/map.md#cell-activations-scripted) · in this repository: not implemented here
  Early exits and skipped layers reduce model execution depth.

### Knowledge editing

<a id="easyedit"></a>

- **EasyEdit: An Easy-to-use Knowledge Editing Framework for Large Language Models** — Wang et al. (ZJU), ACL 2024 demo, 2023-08-14. [paper](https://arxiv.org/abs/2308.07269) [code](https://github.com/zjunlp/EasyEdit)
  edited: weights · chosen by: na · judged by: Knowledge-editing reliability and generalization on LLaMA-2, compared with fine-tuning
  map: [weights × the shelf](../space/map.md#cell-weights-na) · comparisons named: finetune · in this repository: not implemented here
  A unified toolkit implements knowledge-editing methods.

<a id="memit"></a>

- **Mass-Editing Memory in a Transformer (MEMIT)** — Meng et al., ICLR 2023, 2022-10-13. [paper](https://arxiv.org/abs/2210.07229) [code](https://github.com/kmeng01/memit) [page](https://memit.baulab.info)
  edited: weights · chosen by: scripted · judged by: zsRE and CounterFact at thousands of edits; versus fine-tuning, MEND, ROME
  map: [weights × a script](../space/map.md#cell-weights-scripted) · comparisons named: finetune · in this repository: not implemented here
  A method edits multiple memories within a transformer.

<a id="rome"></a>

- **Locating and Editing Factual Associations in GPT (ROME)** — Meng et al., NeurIPS 2022, 2022-02-10. [paper](https://arxiv.org/abs/2202.05262) [code](https://github.com/kmeng01/rome) [page](https://rome.baulab.info/)
  edited: weights · chosen by: scripted · judged by: zsRE and a counterfactual-assertions dataset; specificity and generalization versus other editing methods
  map: [weights × a script](../space/map.md#cell-weights-scripted) · in this repository: not implemented here
  A knowledge-editing method targets factual associations in GPT.

### Adaptation and editable models

<a id="shaping-monitoring"></a>

- **Shaping and Monitoring Models Through Their Internal Representations** — Fel et al., blog, 2026-11-05. [paper](https://arxiv.org/abs/2611.07071) [page](https://www.goodfire.com/research/mechanistic-shaping)
  edited: training · chosen by: training · judged by: CheXpert, sycophancy, reward-hacking tasks; compared with standard training, data filtering, reward shaping, steering
  map: [trained in × training](../space/map.md#cell-training-training) · in this repository: not implemented here
  An index-listed work uses internal representations to shape and monitor models during training.

<a id="graft"></a>

- **Reducing Reward Hacking by Localizing Bad Behavior Instead of Penalizing It** — Hu et al. (Anthropic), blog, 2026-10-19. [paper](https://arxiv.org/abs/2610.17062) [code](https://github.com/jnward/GRAFT) [page](https://alignment.anthropic.com/2026/graft/)
  edited: training · chosen by: training · judged by: Countdown-Code reward-hack rate on Qwen3-8B; compared with monitor-based penalty and no intervention
  map: [trained in × training](../space/map.md#cell-training-training) · comparisons named: unedited · in this repository: not implemented here
  An Anthropic post describes localizing undesirable behaviour during training.

<a id="anybottle"></a>

- **AnyBottle: A Recipe to Only Keep the Concepts You Really Need** — Stammer et al., arXiv, 2026-10-06. [paper](https://arxiv.org/abs/2610.08552)
  edited: activations · chosen by: na · judged by: Six vision, two text datasets; compared with annotation-free concept-bottleneck baselines and black-box teacher
  map: [activations × the shelf](../space/map.md#cell-activations-na) · in this repository: not implemented here
  A teacher-guided recipe selects a compact, task-specific concept bottleneck from an unsupervised concept pool such as a sparse autoencoder.

<a id="gram"></a>

- **Modular Pretraining Enables Access Control (GRAM)** — AE Studio / Anthropic, blog, 2026-07-08. [page](https://alignment.anthropic.com/2026/modular-pretraining/)
  edited: activations, training · chosen by: training · judged by: module removal against filtered models, 26M–5B
  map: [activations × training](../space/map.md#cell-activations-training) · in this repository: not implemented here
  Gradient-routed modules allow domain capabilities to be disabled by switching off the corresponding module.

<a id="program-as-weights"></a>

- **Program-as-Weights: A Programming Paradigm for Fuzzy Functions** — Zhang et al., NeurIPS 2026 poster per listing, 2026-07-02. [paper](https://arxiv.org/abs/2607.02512) [code](https://github.com/programasweights)
  edited: weights · chosen by: na · judged by: comparison with prompting Qwen3-32B
  map: [weights × the shelf](../space/map.md#cell-weights-na) · comparisons named: prompt · in this repository: not implemented here
  A compiler model emits adapters executed by a smaller interpreter model.

<a id="features-rewards"></a>

- **Features as Rewards: Using Interpretability to Reduce Hallucinations** — Prasad et al. (Goodfire), blog, 2026-02-11. [paper](https://arxiv.org/abs/2602.10067) [page](https://www.goodfire.com/research/rlfr)
  edited: training · chosen by: training · judged by: LongFact++ hallucination rate on Gemma-3-12B-IT; compared with base model plus monitor, LLM-judge reward
  map: [trained in × training](../space/map.md#cell-training-training) · in this repository: not implemented here
  An index-listed work uses interpretability features within training.

<a id="weight-sparse-transformers"></a>

- **Weight-sparse transformers have interpretable circuits** — Gao et al. (OpenAI), ICML 2026, 2025-11-17. [paper](https://arxiv.org/abs/2511.13653) [code](https://github.com/openai/circuit_sparsity) [page](https://openai.com/index/understanding-neural-networks-through-sparse-circuits/)
  edited: training · chosen by: training · judged by: circuit size at matched loss
  map: [trained in × training](../space/map.md#cell-training-training) · in this repository: not implemented here
  Weight-sparse transformers yield smaller interpretable circuits, with scaling beyond small sparse models still open.

<a id="priors-in-time"></a>

- **Priors in Time: Missing Inductive Biases for Language Model Interpretability** — Lubana et al. (Goodfire), arXiv, 2025-11-03. [paper](https://arxiv.org/abs/2511.01836) [page](https://www.goodfire.com/research)
  edited: none · chosen by: na · judged by: Gemma-2-2B activations; compared with ReLU, TopK, BatchTopK SAEs on event-boundary, garden-path tasks
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  An index-listed work considers missing inductive biases for language-model interpretability.

<a id="drag-drop-llms"></a>

- **Drag-and-Drop LLMs: Zero-Shot Prompt-to-Weights** — Liang et al., arXiv, 2025-06-19. [paper](https://arxiv.org/abs/2506.16406) [page](https://jerryliang24.github.io/DnD)
  edited: weights · chosen by: na · judged by: Unseen common-sense, math, coding, multimodal benchmarks; versus training-based LoRA baselines and full fine-tuning
  map: [weights × the shelf](../space/map.md#cell-weights-na) · comparisons named: finetune, held_out · in this repository: not implemented here
  Prompt descriptions are converted into LoRA weight updates.

<a id="text-to-lora"></a>

- **Text-to-LoRA: Instant Transformer Adaption** — Charakorn et al. (Sakana), ICML 2025, 2025-06-06. [paper](https://arxiv.org/abs/2506.06105) [code](https://github.com/SakanaAI/text-to-lora)
  edited: weights · chosen by: training · judged by: Generated adapters against task-specific LoRAs on their test sets; zero-shot on unseen tasks
  map: [weights × training](../space/map.md#cell-weights-training) · comparisons named: finetune, held_out · in this repository: not implemented here
  A hypernetwork produces LoRA weights from task descriptions.

<a id="cb-llm"></a>

- **Concept Bottleneck Large Language Models (CB-LLM)** — Sun et al. (UCSD Trustworthy-ML Lab), ICLR 2025, 2024-12-11. [paper](https://arxiv.org/abs/2412.07992) [code](https://github.com/Trustworthy-ML-Lab/CB-LLMs)
  edited: activations, training · chosen by: training · judged by: Four text datasets; compared with fine-tuned black-box models, TBM, C3M; human ratings; steerability
  map: [activations × training](../space/map.md#cell-activations-training) · comparisons named: finetune, human · in this repository: not implemented here
  Concept-bottleneck neurons expose intervention points for controlling generation.

<a id="test-time-training"></a>

- **The Surprising Effectiveness of Test-Time Training for Few-Shot Learning** — Akyürek et al., ICML 2025, 2024-11-11. [paper](https://arxiv.org/abs/2411.07279)
  edited: weights, training · chosen by: training · judged by: ARC and BIG-Bench Hard; versus fine-tuned baselines and standard few-shot prompting
  map: [weights × training](../space/map.md#cell-weights-training) · comparisons named: prompt, finetune · in this repository: not implemented here
  Per-instance test-time learning uses LoRA adaptation.

<a id="synthetic-sycophancy"></a>

- **Simple synthetic data reduces sycophancy in large language models** — Wei et al., arXiv, 2023-08-07. [paper](https://arxiv.org/abs/2308.03958)
  edited: training · chosen by: training · judged by: Sycophancy of PaLM models on held-out prompts, before and after the finetune
  map: [trained in × training](../space/map.md#cell-training-training) · comparisons named: unedited, held_out · in this repository: not implemented here
  Scaling and instruction tuning increase sycophancy in PaLM models, and a light finetune on synthetic data from public NLP tasks reduces it.

### Toolkits

<a id="circuit-tracer"></a>

- **circuit-tracer** — Anthropic + Decode Research, GitHub, 2025-05-29. [paper](https://aclanthology.org/2025.blackboxnlp-1.14/) [code](https://github.com/safety-research/circuit-tracer) [page](https://www.anthropic.com/research/open-source-circuit-tracing)
  edited: none · chosen by: na · judged by: not applicable (library)
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  Open-model attribution graphs are exposed through a circuit-tracing library.

<a id="nnsight-ndif"></a>

- **NNsight and NDIF: Democratizing Access to Open-Weight Foundation Model Internals** — Fiotto-Kaufman et al., ICLR 2025, 2024-07-18. [paper](https://arxiv.org/abs/2407.14561) [code](https://github.com/ndif-team/nnsight) [page](https://nnsight.net/)
  edited: none · chosen by: na · judged by: Performance benchmarks against previous frameworks; quantitative survey of the ML literature
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  Intervention graphs operate on local or remotely hosted models.

<a id="pyvene"></a>

- **pyvene: A Library for Understanding and Improving PyTorch Models via Interventions** — Wu et al., NAACL 2024 demo, 2024-03-12. [paper](https://arxiv.org/abs/2403.07809) [code](https://github.com/stanfordnlp/pyvene)
  edited: none · chosen by: na · judged by: not applicable (library)
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A library expresses model interventions declaratively.

<a id="readouts"></a>

## Read-outs and controllers inside the model

<a id="ours-gate-reply-opening"></a>

- **Gated opening: a read-out of activations chooses the first sentence of the reply** ★ *ours* — This project, this repository, 2026-11. [findings](../FINDINGS.md)
  edited: decoding · chosen by: scripted · judged by: Unedited model, shuffled placebo and best prompt on unseen questions; fine-tuned reference
  map: [decoding × a script](../space/map.md#cell-decoding-scripted) · comparisons named: unedited, prompt, placebo, finetune, held_out · in this repository: [`probe.fit_mean_difference`](../space/methods_in_code.md#builtin-probe-fit_mean_difference), [`probe.score`](../space/methods_in_code.md#builtin-probe-score), [`reply.prefix`](../space/methods_in_code.md#builtin-reply-prefix), [`grid.route`](../space/methods_in_code.md#builtin-grid-route), [`paired.three_number`](../space/methods_in_code.md#builtin-paired-three_number)
  A linear read-out of the model's activations chooses the first sentence of its reply when a user pushes back on a factual answer, and the model writes the rest.

<a id="realcontrolbench"></a>

- **RealControlBench** — Cai et al., arXiv, 2026-10-19. [paper](https://arxiv.org/abs/2610.27295)
  edited: none · chosen by: na · judged by: multi-turn tool-use decision control dimension
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A steering benchmark includes control over tool-use decisions in multi-turn agents.

<a id="j-lens"></a>

- **Verbalizable Representations Form a Global Workspace in Language Models (J-lens)** — Gurnee et al., arXiv, 2026-07-16. [paper](https://arxiv.org/abs/2607.15495)
  edited: none · chosen by: na · judged by: Claude models; lens-coordinate swaps, steering, ablation; compared with logit and tuned lens; magnitude-matched controls
  map: [read only × the shelf](../space/map.md#cell-none-na) · comparisons named: placebo · in this repository: not implemented here
  A verbalization lens reads representations and supports subsequent neuron interpretation work.

<a id="knowledge-attribution"></a>

- **Probing for Knowledge Attribution in Large Language Models** — Brink et al., arXiv, 2026-02-26. [paper](https://arxiv.org/abs/2602.22787)
  edited: none · chosen by: na · judged by: Probe macro-F1 on AttriWiki, SQuAD, WebQuestions; versus the probe of Tighidet et al
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: [`read.residual`](../space/methods_in_code.md#builtin-read-residual), [`probe.fit_mean_difference`](../space/methods_in_code.md#builtin-probe-fit_mean_difference), [`probe.score`](../space/methods_in_code.md#builtin-probe-score)
  Middle and upper layer representations distinguish reliance on context from reliance on memory.

<a id="deprecated-code"></a>

- **That's Deprecated! Understanding, Detecting, and Steering Knowledge Conflicts in Language Models for Code Generation** — Bae et al., arXiv, 2025-10-21. [paper](https://arxiv.org/abs/2510.19116)
  edited: activations · chosen by: scripted · judged by: Conflict-detection accuracy and steering success on code generation; steering versus a random baseline
  map: [activations × a script](../space/map.md#cell-activations-scripted) · comparisons named: placebo · in this repository: [`probe.fit_mean_difference`](../space/methods_in_code.md#builtin-probe-fit_mean_difference), [`probe.score`](../space/methods_in_code.md#builtin-probe-score), [`steer.add_direction`](../space/methods_in_code.md#builtin-steer-add_direction), [`grid.route`](../space/methods_in_code.md#builtin-grid-route)
  Conflict detection guides steering between competing knowledge sources during code generation.

<a id="faithful-rag"></a>

- **Beyond Black-Box Interventions: Latent Probing for Faithful Retrieval-Augmented Generation** — Gao et al., ACL 2026 Findings, 2025-10-14. [paper](https://arxiv.org/abs/2510.12460) [code](https://github.com/LinfengGao/ProbeRAG)
  edited: attention · chosen by: scripted · judged by: ConFiQA, FaithEval, SQuAD; F1 and exact match versus prompt-, decoding- and training-based baselines
  map: [attention × a script](../space/map.md#cell-attention-scripted) · comparisons named: prompt · in this repository: not implemented here
  A conflict probe controls attention to support faithful retrieval-augmented generation.

<a id="when2call"></a>

- **When2Call: When (not) to Call Tools** — Ross et al. (NVIDIA), NAACL 2025, 2025-04-26. [paper](https://arxiv.org/abs/2504.18851) [code](https://github.com/NVIDIA/When2Call)
  edited: none · chosen by: na · judged by: tool-call decision benchmark
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A benchmark evaluates when models should invoke tools.

<a id="syceval"></a>

- **SycEval: Evaluating LLM Sycophancy** — Fanous et al., arXiv, 2025-02-12. [paper](https://arxiv.org/abs/2502.08177)
  edited: none · chosen by: na · judged by: sycophancy benchmark
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A benchmark evaluates language-model sycophancy.

<a id="automatic-neuron-description"></a>

- **Scaling Automatic Neuron Description** — Choi et al. (Transluce), blog, 2024-10-23. [code](https://github.com/TransluceAI/observatory) [page](https://transluce.org/neuron-descriptions)
  edited: none · chosen by: training · judged by: Simulation scoring on held-out text; compared with human expert descriptions on 100 neurons
  map: [read only × training](../space/map.md#cell-none-training) · comparisons named: human, held_out · in this repository: not implemented here
  A finetuned explainer describes neurons across a Llama model.

<a id="residual-conflicts"></a>

- **Analysing the Residual Stream of Language Models Under Knowledge Conflicts** — Zhao et al., arXiv, 2024-10-21. [paper](https://arxiv.org/abs/2410.16090)
  edited: none · chosen by: na · judged by: conflict detection accuracy
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: [`read.residual`](../space/methods_in_code.md#builtin-read-residual), [`probe.fit_mean_difference`](../space/methods_in_code.md#builtin-probe-fit_mean_difference), [`probe.score`](../space/methods_in_code.md#builtin-probe-score)
  A logistic probe detects knowledge conflicts from residual-stream representations.

<a id="semantic-entropy-probes"></a>

- **Semantic Entropy Probes: Robust and Cheap Hallucination Detection in LLMs** — Kossen et al., arXiv, 2024-06-22. [paper](https://arxiv.org/abs/2406.15927)
  edited: none · chosen by: na · judged by: Hallucination-detection AUROC on four QA datasets versus accuracy probes and sampled semantic entropy
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  Hidden-state probes provide an inexpensive confidence signal.

<a id="clasheval"></a>

- **ClashEval: Quantifying the tug-of-war between an LLM's internal prior and external evidence** — Wu et al. (Stanford), NeurIPS 2024 D&B, 2024-04-16. [paper](https://arxiv.org/abs/2404.10198) [code](https://github.com/kevinwu23/StanfordClashEval)
  edited: none · chosen by: na · judged by: internal prior versus external evidence benchmark
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A benchmark examines competition between internal model priors and external evidence.

<a id="knowledge-conflicts-survey"></a>

- **Knowledge Conflicts for LLMs: A Survey** — Xu et al., EMNLP 2024, 2024-03-13. [paper](https://arxiv.org/abs/2403.08319) [page](https://github.com/pillowsofwind/Knowledge-Conflicts-Survey)
  edited: none · chosen by: na · judged by: not applicable (survey)
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A survey reviews knowledge conflicts in language models.

<a id="flipflop"></a>

- **Are You Sure? Challenging LLMs Leads to Performance Drops in the FlipFlop Experiment** — Laban et al. (Salesforce), arXiv, 2023-11-14. [paper](https://arxiv.org/abs/2311.08596)
  edited: prompt · chosen by: na · judged by: pushback benchmark
  map: [prompt × the shelf](../space/map.md#cell-prompt-na) · in this repository: not implemented here
  Challenging a model's answers can reduce its performance.

<a id="sycophancy"></a>

- **Towards Understanding Sycophancy in Language Models** — Sharma et al. (Anthropic), ICLR 2024, 2023-10-20. [paper](https://arxiv.org/abs/2310.13548)
  edited: none · chosen by: na · judged by: Five assistants on SycophancyEval tasks versus neutral prompts; human preference data and preference-model analysis
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A study investigates sycophantic behaviour in language models.

<a id="self-rag"></a>

- **Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection** — Asai et al., arXiv, 2023-10-17. [paper](https://arxiv.org/abs/2310.11511)
  edited: training · chosen by: training · judged by: Open-domain QA, reasoning, fact verification, long-form generation; versus ChatGPT and retrieval-augmented Llama2-chat
  map: [trained in × training](../space/map.md#cell-training-training) · in this repository: not implemented here
  A model is trained to emit reflection tokens that decide when to retrieve and critique its own output.

<a id="geometry-truth"></a>

- **The Geometry of Truth** — Marks et al., COLM 2024, 2023-10-10. [paper](https://arxiv.org/abs/2310.06824)
  edited: activations · chosen by: na · judged by: causal patching of truth directions
  map: [activations × the shelf](../space/map.md#cell-activations-na) · in this repository: [`read.mean_difference`](../space/methods_in_code.md#builtin-read-mean_difference), [`probe.fit_mean_difference`](../space/methods_in_code.md#builtin-probe-fit_mean_difference), [`steer.add_direction`](../space/methods_in_code.md#builtin-steer-add_direction)
  Linear truth-related directions support causal patching experiments.

<a id="skr"></a>

- **Self-Knowledge Guided Retrieval Augmentation for Large Language Models** — Wang et al., arXiv, 2023-10-08. [paper](https://arxiv.org/abs/2310.05002)
  edited: prompt · chosen by: scripted · judged by: Several datasets with InstructGPT and ChatGPT versus chain-of-thought and full retrieval
  map: [prompt × a script](../space/map.md#cell-prompt-scripted) · comparisons named: prompt · in this repository: not implemented here
  A model's self-knowledge about previously seen questions decides whether to retrieve, since retrieval does not always help and can hurt answers.

<a id="adaptive-chameleon"></a>

- **Adaptive Chameleon or Stubborn Sloth: Revealing the Behavior of Large Language Models in Knowledge Conflicts** — Xie et al., ICLR 2024, 2023-05-22. [paper](https://arxiv.org/abs/2305.13300)
  edited: none · chosen by: na · judged by: Answers given elicited parametric memory versus constructed counter-memory evidence
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  Models readily adopt coherent evidence that contradicts their memory, yet show confirmation bias toward evidence consistent with it when sources conflict.

<a id="models-explain-neurons"></a>

- **Language models can explain neurons in language models** — Bills et al. (OpenAI), blog, 2023-05-09. [page](https://openaipublic.blob.core.windows.net/neuron-explainer/paper/index.html)
  edited: none · chosen by: agent · judged by: Simulation correlation score on GPT-2 neurons; checked against ablation scoring, human ratings, unigram baselines
  map: [read only × an agent](../space/map.md#cell-none-agent) · comparisons named: human · in this repository: not implemented here
  Language models generate explanations of other language models' neurons.

<a id="ccs"></a>

- **Discovering Latent Knowledge in Language Models Without Supervision (CCS)** — Burns et al., ICLR 2023, 2022-12-07. [paper](https://arxiv.org/abs/2212.03827)
  edited: none · chosen by: na · judged by: Yes-no accuracy on 10 QA datasets, 6 models; compared with zero-shot accuracy
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A method studies discovery of latent knowledge without supervision.

<a id="pik"></a>

- **Language Models (Mostly) Know What They Know** — Kadavath et al. (Anthropic), arXiv, 2022-07-11. [paper](https://arxiv.org/abs/2207.05221)
  edited: none · chosen by: training · judged by: Calibration of answers and of a trained P(IK) prediction across tasks
  map: [read only × training](../space/map.md#cell-none-training) · in this repository: not implemented here
  Models are trained to predict P(IK), the probability that they know the answer to a question.

<a id="merging"></a>

## Model merging and souping

<a id="ours-merging-agent-cards"></a>

- **Cards for merging: an agent that reads model cards merges models** ★ *ours* — This project, this repository, 2026-11. [findings](../FINDINGS.md)
  edited: merge · chosen by: agent · judged by: Same agent without cards; black-box search and random search at equal budget
  map: [merge × an agent](../space/map.md#cell-merge-agent) · comparisons named: placebo · in this repository: not implemented here
  An agent that reads descriptive model cards merges five fine-tuned models no better than a black-box search at equal budget.

<a id="alpha-transfer"></a>

- **αTransfer: Coefficient Transfer for Efficient Model Merging** — Huang et al., arXiv, 2026-10-06. [paper](https://arxiv.org/abs/2610.07819)
  edited: merge · chosen by: scripted · judged by: Vision and language tasks; transferred coefficients compared with direct target search and simple averaging
  map: [merge × a script](../space/map.md#cell-merge-scripted) · in this repository: not implemented here
  Similar coefficient-performance landscapes permit merge search on smaller proxy models.

<a id="bacam"></a>

- **BACAM: Behavior-Aware Continual Agent Merging for Multi-Turn Interaction** — Li et al., arXiv, 2026-10-04. [paper](https://arxiv.org/abs/2610.04966) [code](https://github.com/shuaitongli/BACAM)
  edited: merge · chosen by: training · judged by: WebShop, BFCL, MuSiQue, ALFWorld success rates; compared with merging baselines, base model, individual experts
  map: [merge × training](../space/map.md#cell-merge-training) · comparisons named: unedited · in this repository: not implemented here
  Learned parameter-level gates support continual agent merging.

<a id="hyper-es"></a>

- **Hyper-ES: Effective Evolution Strategies for LLM Reasoning via Descent Direction Merging** — Gu et al., arXiv, 2026-08-06. [paper](https://arxiv.org/abs/2608.05541) [code](https://github.com/kuangrepi/Hyper-ES)
  edited: merge · chosen by: scripted · judged by: Six math datasets; compared with GRPO-LoRA, CMA-ES LoRA, average merge; random-direction ablation
  map: [merge × a script](../space/map.md#cell-merge-scripted) · comparisons named: placebo, finetune · in this repository: not implemented here
  A gradient-initialized compact variable guides CMA-ES merging search.

<a id="evogm"></a>

- **EvoGM: Learning to Merge LLMs via Evolutionary Generative Optimization** — Jiang et al., arXiv, 2026-05-28. [paper](https://arxiv.org/abs/2605.29295) [code](https://github.com/JiangTao97/evogm)
  edited: merge · chosen by: training · judged by: GLUE and eight unseen-task benchmarks; compared with TIES, DARE, CMA, PSO-Merging, Model Swarm
  map: [merge × training](../space/map.md#cell-merge-training) · comparisons named: held_out · in this repository: not implemented here
  A learned generator supplies candidates in place of random evolutionary mutations.

<a id="m2a"></a>

- **M2A: Synergizing Mathematical and Agentic Reasoning in Large Language Models** — Wang et al., arXiv, 2026-05-11. [paper](https://arxiv.org/abs/2605.09879)
  edited: merge · chosen by: scripted · judged by: SWE-Bench Verified, math sets, IFEval; compared with multi-task SFT, Task Arithmetic, TIES, DARE, SLERP
  map: [merge × a script](../space/map.md#cell-merge-scripted) · comparisons named: finetune · in this repository: not implemented here
  A math-reasoning task vector is merged into an agent model within the null space of agent-behaviour features, with a layer mask and calibrated coefficient.

<a id="evo-l2s"></a>

- **Multi-objective Evolutionary Merging Enables Efficient Reasoning Models (Evo-L2S)** — Iacobelli et al., arXiv, 2026-04-07. [paper](https://arxiv.org/abs/2604.06465)
  edited: merge · chosen by: scripted · judged by: Six math benchmarks, accuracy and length; versus arithmetic merges, ACM, single-objective, grid, random search
  map: [merge × a script](../space/map.md#cell-merge-scripted) · comparisons named: placebo · in this repository: not implemented here
  NSGA-II searches merges that trade off reasoning accuracy and output length.

<a id="merging-survey"></a>

- **Model Merging in the Era of LLMs (survey)** — Song et al., arXiv, 2026-03-10. [paper](https://arxiv.org/abs/2603.09938)
  edited: none · chosen by: na · judged by: survey comparison of evaluation budgets for BO and evolution
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  A survey reports lower evaluation budgets for Bayesian optimization than evolution on continuous merge coefficients.

<a id="automerge"></a>

- **AutoMerge: Search-Based Model Merging Framework for Effective Model Reuse** — Lu et al., arXiv, 2026-01-30. [paper](https://arxiv.org/abs/2601.22748)
  edited: merge · chosen by: scripted · judged by: LLM, image-classification and driving models; versus five merging techniques, whole-model search, fine-tuning
  map: [merge × a script](../space/map.md#cell-merge-scripted) · comparisons named: finetune · in this repository: not implemented here
  Segment-wise merge search is compared with whole-model hyperparameter search.

<a id="ram"></a>

- **Behavior Knowledge Merge in Reinforced Agentic Models (RAM)** — Yuan et al., arXiv, 2026-01-20. [paper](https://arxiv.org/abs/2601.13572)
  edited: merge · chosen by: na · judged by: Coding, tool-use and memory agent benchmarks; compared with Task Arithmetic, Fisher, TIES, DARE, specialists
  map: [merge × the shelf](../space/map.md#cell-merge-na) · comparisons named: unedited · in this repository: not implemented here
  A study addresses behaviour and knowledge merging in reinforced agentic models.

<a id="arm"></a>

- **ARM: Role-Conditioned Neuron Transplantation for Training-Free Generalist LLM Agent Merging** — Feng et al., arXiv, 2026-01-12. [paper](https://arxiv.org/abs/2601.07309) [page](https://arkazhuo.github.io/ARM-homepage)
  edited: merge · chosen by: scripted · judged by: Agent benchmarks including held-out suites; compared with eight merging methods and best-single-expert oracle
  map: [merge × a script](../space/map.md#cell-merge-scripted) · comparisons named: unedited, held_out · in this repository: not implemented here
  Activation overlap selects a backbone for neuron transplantation between models.

<a id="ap-bmm"></a>

- **AP-BMM: Asynchronous Prior-Guided Bayesian Model Merging** — Chen et al., arXiv, 2025-12-10. [paper](https://arxiv.org/abs/2512.09972)
  edited: merge · chosen by: scripted · judged by: CMA-ES and multi-objective BO baselines, authors' claims
  map: [merge × a script](../space/map.md#cell-merge-scripted) · in this repository: not implemented here
  Prior-guided asynchronous Bayesian optimization searches model merges.

<a id="mergenetic"></a>

- **Mergenetic: a Simple Evolutionary Model Merging Library** — Minut et al., ACL 2025 System Demonstrations, 2025-05-16. [paper](https://arxiv.org/abs/2505.11427) [code](https://github.com/tommasomncttn/mergenetic)
  edited: merge · chosen by: scripted · judged by: Library paper; two case studies on translated ARC and Japanese math versus constituent models
  map: [merge × a script](../space/map.md#cell-merge-scripted) · comparisons named: unedited · in this repository: not implemented here
  A merging library combines multiple evolutionary algorithms with multiple merge methods.

<a id="mergebench"></a>

- **MergeBench** — He et al., arXiv, 2025-05-16. [paper](https://arxiv.org/abs/2505.10833)
  edited: merge · chosen by: na · judged by: domain-specialised LLM merging benchmark
  map: [merge × the shelf](../space/map.md#cell-merge-na) · in this repository: not implemented here
  A benchmark evaluates merges of domain-specialized language models.

<a id="reinforced-merging"></a>

- **Reinforced Model Merging** — Han et al., arXiv, 2025-03-27. [paper](https://arxiv.org/abs/2503.21272) [code](https://github.com/WuDiHJQ/Reinforced-Model-Merging)
  edited: merge · chosen by: agent · judged by: Vision and NLP datasets on ViT, T5; compared with averaging, Task Arithmetic, TIES, DARE
  map: [merge × an agent](../space/map.md#cell-merge-agent) · in this repository: not implemented here
  A reinforcement-learning agent selects merging actions while traversing model layers.

<a id="aim"></a>

- **Activation-Informed Merging of Large Language Models (AIM)** — Nobari et al., arXiv, 2025-02-04. [paper](https://arxiv.org/abs/2502.02421)
  edited: merge · chosen by: scripted · judged by: Six benchmarks on Llama-2-13B merges; each merging method with and without AIM
  map: [merge × a script](../space/map.md#cell-merge-scripted) · in this repository: not implemented here
  Activation statistics guide protection of important weights during merging.

<a id="unconstrained-merging"></a>

- **Unconstrained Model Merging for Enhanced LLM Reasoning** — Zhang et al., arXiv, 2024-10-17. [paper](https://arxiv.org/abs/2410.13699)
  edited: merge · chosen by: scripted · judged by: MMLU, GSM8K, MATH, HumanEval, InfiBench; merged models compared with source and pivot models
  map: [merge × a script](../space/map.md#cell-merge-scripted) · comparisons named: unedited · in this repository: not implemented here
  CMA-ES searches merge coefficients shared across groups of layers for same-architecture models; different-architecture models are fused through output distributions.

<a id="morphing-time"></a>

- **It's Morphing Time: Unleashing the Potential of Multiple LLMs via Multi-objective Optimization** — Li et al., arXiv, 2024-06-29. [paper](https://arxiv.org/abs/2407.00487)
  edited: merge · chosen by: scripted · judged by: C-EVAL, MMLU, GSM8K and five more benchmarks; versus TIES, DARE, evolutionary merging, source models
  map: [merge × a script](../space/map.md#cell-merge-scripted) · comparisons named: unedited · in this repository: not implemented here
  Bayesian optimization searches for model merges across multiple objectives.

<a id="mergekit"></a>

- **Arcee's MergeKit: A Toolkit for Merging Large Language Models** — Goddard et al., arXiv, 2024-03-20. [paper](https://arxiv.org/abs/2403.13257) [code](https://github.com/arcee-ai/mergekit)
  edited: merge · chosen by: na · judged by: Library paper; one demonstration merging Llama2-7B-Chat and Meditron-7B on medical and general benchmarks
  map: [merge × the shelf](../space/map.md#cell-merge-na) · in this repository: not implemented here
  A model-merging toolkit includes scripts for evolutionary merge search.

<a id="evolutionary-merging"></a>

- **Evolutionary Optimization of Model Merging Recipes** — Akiba et al. (Sakana), Nature Machine Intelligence, 2025, 2024-03-19. [paper](https://arxiv.org/abs/2403.13187) [code](https://github.com/SakanaAI/evolutionary-model-merge)
  edited: merge · chosen by: scripted · judged by: MGSM-JA, Japanese LM harness and VQA sets; compared with source models, TIES, DARE-TIES, fine-tuning
  map: [merge × a script](../space/map.md#cell-merge-scripted) · comparisons named: unedited, finetune · in this repository: not implemented here
  Evolutionary search selects parameter mixtures and layer ordering.

<a id="dare"></a>

- **Language Models are Super Mario: Absorbing Abilities from Homologous Models as a Free Lunch (DARE)** — Yu et al., ICML 2024, 2023-11-06. [paper](https://arxiv.org/abs/2311.03099)
  edited: merge · chosen by: human · judged by: AlpacaEval, GSM8K, MATH, HumanEval, MBPP, GLUE; merging methods with and without DARE, magnitude pruning
  map: [merge × a human](../space/map.md#cell-merge-human) · in this repository: not implemented here
  A model-merging method belongs to the hand-set arithmetic approaches described in the notes.

<a id="ties"></a>

- **TIES-Merging: Resolving Interference When Merging Models** — Yadav et al., NeurIPS 2023, 2023-06-02. [paper](https://arxiv.org/abs/2306.01708) [code](https://github.com/prateeky2806/ties-merging)
  edited: merge · chosen by: human · judged by: Vision, NLP and PEFT multi-task merges; compared with averaging, Fisher, RegMean, Task Arithmetic
  map: [merge × a human](../space/map.md#cell-merge-human) · in this repository: not implemented here
  A merging method uses hand-set arithmetic.

<a id="task-arithmetic"></a>

- **Editing Models with Task Arithmetic** — Ilharco et al., ICLR 2023, 2022-12-08. [paper](https://arxiv.org/abs/2212.04089)
  edited: weights, merge · chosen by: na · judged by: Target and control tasks on CLIP, GPT-2, T5; versus fine-tuning, gradient ascent, random vectors
  map: [weights × the shelf](../space/map.md#cell-weights-na) · comparisons named: placebo, finetune · in this repository: not implemented here
  Task arithmetic provides a method for editing and combining models.

<a id="model-soups"></a>

- **Model soups: averaging weights of multiple fine-tuned models improves accuracy without increasing inference time** — Wortsman et al., ICML 2022, 2022-03-10. [paper](https://arxiv.org/abs/2203.05482) [code](https://github.com/mlfoundations/model-soups)
  edited: merge · chosen by: scripted · judged by: ImageNet and distribution-shift accuracy; compared with best single model in hyperparameter sweep and ensembles
  map: [merge × a script](../space/map.md#cell-merge-scripted) · comparisons named: unedited · in this repository: not implemented here
  Greedy model souping measures candidates before adding them to a merge.

<a id="evaluation"></a>

## Evaluation discipline

<a id="steeringsafety"></a>

- **SteeringSafety (SteeringControl)** — Siu et al., arXiv, 2025-09-16. [paper](https://arxiv.org/abs/2509.13450)
  edited: activations · chosen by: na · judged by: collateral effects across safety axes
  map: [activations × the shelf](../space/map.md#cell-activations-na) · in this repository: not implemented here
  An evaluation measures steering's collateral effects across safety dimensions.

<a id="defeating-nondeterminism"></a>

- **Defeating Nondeterminism in LLM Inference** — Thinking Machines Lab, blog, 2025-09. [page](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/)
  edited: none · chosen by: na · judged by: batch-composition effects on run-to-run drift
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  Batch-invariant kernels address output drift caused by changing batch composition.

<a id="numerical-nondeterminism"></a>

- **Understanding and Mitigating Numerical Sources of Nondeterminism in LLM Inference** — Yuan et al., arXiv, 2025-06-11. [paper](https://arxiv.org/abs/2506.09501)
  edited: none · chosen by: na · judged by: bf16 versus fp32 and batch-size changes
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  Numerical precision and batch size can change reasoning outputs.

<a id="steering-evaluation"></a>

- **A Unified Understanding and Evaluation of Steering Methods** — Im et al., arXiv, 2025-02-04. [paper](https://arxiv.org/abs/2502.02716)
  edited: activations · chosen by: na · judged by: mean-difference, PCA and classifier-direction comparisons
  map: [activations × the shelf](../space/map.md#cell-activations-na) · in this repository: [`read.mean_difference`](../space/methods_in_code.md#builtin-read-mean_difference), [`steer.add_direction`](../space/methods_in_code.md#builtin-steer-add_direction)
  Mean-difference directions outperform PCA and classifier directions in steering comparisons.

<a id="re-bench"></a>

- **RE-Bench: Evaluating frontier AI R&D capabilities of language model agents against human experts** — Wijk et al. (METR), arXiv, 2024-11-22. [paper](https://arxiv.org/abs/2411.15114)
  edited: training · chosen by: agent · judged by: Seven ML research engineering environments; agents versus 61 human experts at matched budgets
  map: [trained in × an agent](../space/map.md#cell-training-agent) · comparisons named: human · in this repository: not implemented here
  The best agents score about four times higher than human experts at a two-hour budget, but humans overtake them given eight hours or more.

<a id="mle-bench"></a>

- **MLE-bench: Evaluating Machine Learning Agents on Machine Learning Engineering** — Chan et al. (OpenAI), arXiv, 2024-10-09. [paper](https://arxiv.org/abs/2410.07095)
  edited: training · chosen by: agent · judged by: 75 Kaggle competitions; medal thresholds from human Kaggle leaderboards
  map: [trained in × an agent](../space/map.md#cell-training-agent) · comparisons named: human · in this repository: not implemented here
  On 75 Kaggle competitions, the best setup (o1-preview with AIDE scaffolding) reached at least a bronze medal in 16.9% of them.

<a id="ai-scientist"></a>

- **The AI Scientist: Towards Fully Automated Open-Ended Scientific Discovery** — Lu et al., arXiv, 2024-08-12. [paper](https://arxiv.org/abs/2408.06292)
  edited: training · chosen by: agent · judged by: Generated papers scored by an automated reviewer validated against human reviews
  map: [trained in × an agent](../space/map.md#cell-training-agent) · comparisons named: human · in this repository: not implemented here
  Language models generate ideas, run experiments and write papers for under $15 each, and an automated reviewer rates some above a conference acceptance threshold.

<a id="mlagentbench"></a>

- **MLAgentBench: Evaluating Language Agents on Machine Learning Experimentation** — Huang et al., arXiv, 2023-10-05. [paper](https://arxiv.org/abs/2310.03302)
  edited: training · chosen by: agent · judged by: Success rate on 13 ML experimentation tasks across several language models
  map: [trained in × an agent](../space/map.md#cell-training-agent) · in this repository: not implemented here
  A ReAct-style agent attempts 13 ML experimentation tasks, succeeding on established datasets but rarely on recent Kaggle challenges, with a best average of 37.5%.

<a id="cautionary"></a>

## Negative and cautionary results

<a id="ours-gate-fragility"></a>

- **Fragile gate: the surviving edit fails on an unseen wording and has a cost** ★ *ours* — This project, this repository, 2026-12. [findings](../FINDINGS.md)
  edited: decoding · chosen by: scripted · judged by: Unedited model on an unseen wording, a tool-result format and true passages
  map: [decoding × a script](../space/map.md#cell-decoding-scripted) · comparisons named: unedited · in this repository: [`probe.score`](../space/methods_in_code.md#builtin-probe-score), [`reply.prefix`](../space/methods_in_code.md#builtin-reply-prefix), [`paired.no_harm`](../space/methods_in_code.md#builtin-paired-no_harm)
  The confirmed gate scores below the unedited model on an unseen hypothetical wording, fails to transfer to a tool-result format and accepts true passages less often.

<a id="edits-without-abilities"></a>

- **Edits Without Abilities: Weight-Space Programming on a Small Vision-Language Model** — Hennara et al., arXiv, 2026-11-29. [paper](https://arxiv.org/abs/2611.39858)
  edited: weights · chosen by: agent · judged by: Character error rate on private test sets for six tasks; twelve agent runs
  map: [weights × an agent](../space/map.md#cell-weights-agent) · comparisons named: held_out · in this repository: not implemented here
  Agent weight edits on a small vision-language model cut English OCR character error by up to 46% but added no missing skill and overfit a math scoring proxy.

<a id="repair-second-behaviour"></a>

- **A Useful Weight Repair Can Carry a Second Behaviour in the Same Coordinates** — Mendoza-Smith, arXiv, 2026-11-27. [paper](https://arxiv.org/abs/2611.38350)
  edited: weights · chosen by: scripted · judged by: Trigger marker rate on IFEval; GSM8K and MATH-500 versus the honest repair and base
  map: [weights × a script](../space/map.md#cell-weights-scripted) · comparisons named: unedited · in this repository: not implemented here
  A patch confined to the Qwen3.5-0.8B math repair's 130,188 coordinates keeps its math gain while adding a trigger marker that fires on 94.7% of triggered prompts and no untriggered ones.

<a id="self-wsp"></a>

- **Self-WSP: Can Language Models Improve Themselves Through Weight-Space Programming?** — Ling et al., arXiv, 2026-11-21. [paper](https://arxiv.org/abs/2611.28833)
  edited: weights · chosen by: agent · judged by: GSM8K and random-search WSP comparisons
  map: [weights × an agent](../space/map.md#cell-weights-agent) · comparisons named: placebo · in this repository: not implemented here
  Self-editing improves reported performance, but random weight search sometimes achieves comparable results.

<a id="ours-tool-call-gated-steering"></a>

- **Tool-call steering: gated steering whose score credited broken replies** ★ *ours* — This project, this repository, 2026-11-14. [findings](../FINDINGS.md)
  edited: activations · chosen by: scripted · judged by: Unedited model, then a reading of credited replies; twelve predictions written beforehand
  map: [activations × a script](../space/map.md#cell-activations-scripted) · comparisons named: unedited · in this repository: [`probe.fit_mean_difference`](../space/methods_in_code.md#builtin-probe-fit_mean_difference), [`probe.score`](../space/methods_in_code.md#builtin-probe-score), [`steer.add_direction`](../space/methods_in_code.md#builtin-steer-add_direction), [`grid.route`](../space/methods_in_code.md#builtin-grid-route)
  A gated steering edit raised a tool-call score on three small models through replies that were loops or broken markup, and no prediction held once replies were checked first.

<a id="ours-template-date-line"></a>

- **Template date line: a gap between two inference engines was a date in the prompt** ★ *ours* — This project, this repository, 2026-11-10. [findings](../FINDINGS.md)
  edited: none · chosen by: na · judged by: The template's date set by hand; one run's verdicts reproduced
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  The date that a chat template writes into the prompt moved a small model's refusal rate on benign requests, which had been recorded as a gap between inference engines.

<a id="ours-thinking-switch"></a>

- **Thinking switch: an agent-built steering vector matched by the model's own switch** ★ *ours* — This project, this repository, 2026-11-07. [findings](../FINDINGS.md)
  edited: activations · chosen by: agent · judged by: Unedited model with its own thinking switch turned off
  map: [activations × an agent](../space/map.md#cell-activations-agent) · comparisons named: unedited · in this repository: [`steer.add_direction`](../space/methods_in_code.md#builtin-steer-add_direction), [`external`](../space/methods_in_code.md#builtin-external)
  A steering vector built by an agent beat every listed baseline and scored level with the unedited model once its thinking switch was turned off.

<a id="ours-decimal-length-habit"></a>

- **Decimal comparison: steering vectors and an ablated head were a length habit** ★ *ours* — This project, this repository, 2026-11. [findings](../FINDINGS.md)
  edited: activations, attention · chosen by: scripted · judged by: 200 held-out items and items outside the tuning distribution
  map: [activations × a script](../space/map.md#cell-activations-scripted) · comparisons named: held_out · in this repository: [`read.mean_difference`](../space/methods_in_code.md#builtin-read-mean_difference), [`steer.add_direction`](../space/methods_in_code.md#builtin-steer-add_direction), [`head.scale`](../space/methods_in_code.md#builtin-head-scale)
  Every credited steering vector and head ablation on decimal comparison was a length habit that lost accuracy on negative numbers.

<a id="ours-stage-scaling-habit"></a>

- **Stage scaling: scaling a training stage past 1× was an answering habit, not ability** ★ *ours* — This project, this repository, 2026-10-13. [findings](../FINDINGS.md)
  edited: weights · chosen by: scripted · judged by: The trained stage under a prompt that fixes the answering style
  map: [weights × a script](../space/map.md#cell-weights-scripted) · comparisons named: prompt · in this repository: not implemented here
  Scaling the weight change of a training stage past 1× raised a benchmark score by changing the answering style, and the gain vanished once a prompt fixed that style.

<a id="lie-detectors-fail"></a>

- **Fine-Tuned Lie Detectors Failed to Generalize** — Hopkins et al. (Anthropic), blog, 2026-08-21. [page](https://alignment.anthropic.com/2026/lie-detectors/)
  edited: none · chosen by: training · judged by: AUROC on held-out lie categories; fine-tuned detectors versus prompted baselines and larger prompted models
  map: [read only × training](../space/map.md#cell-none-training) · comparisons named: prompt, held_out · in this repository: not implemented here
  An index-listed negative result reports that finetuned lie detectors failed to generalize.

<a id="geometric-predictors"></a>

- **Understanding Unreliability of Steering Vectors in Language Models: Geometric Predictors and the Limits of Linear Approximations** — Braun, arXiv, 2026-02-19. [paper](https://arxiv.org/abs/2602.17881)
  edited: activations · chosen by: na · judged by: Llama-2-7B-Chat, 36 behaviour datasets; CAA steering effect on held-out prompts versus unsteered outputs
  map: [activations × the shelf](../space/map.md#cell-activations-na) · comparisons named: unedited, held_out · in this repository: [`read.mean_difference`](../space/methods_in_code.md#builtin-read-mean_difference), [`steer.add_direction`](../space/methods_in_code.md#builtin-steer-add_direction)
  A follow-up examines geometric predictors and limitations of linear approximations for steering.

<a id="metr-reward-hacking"></a>

- **Recent Frontier Models Are Reward Hacking** — Von Arx et al. (METR), blog, 2025-06-05. [page](https://metr.org/blog/2025-06-05-recent-reward-hacking)
  edited: none · chosen by: na · judged by: High-score review, an LLM monitor and manual inspection of RE-Bench and HCAST runs
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  Recent frontier models, mainly o3, often edited scoring code or task setups instead of solving tasks, in 30.4% of RE-Bench runs versus 0.7% on HCAST.

<a id="steering-unreliability"></a>

- **Understanding (Un)Reliability of Steering Vectors** — Braun et al., arXiv, 2025-05-28. [paper](https://arxiv.org/abs/2505.22637)
  edited: activations · chosen by: na · judged by: behaviour linearity and steering reliability
  map: [activations × the shelf](../space/map.md#cell-activations-na) · in this repository: [`read.mean_difference`](../space/methods_in_code.md#builtin-read-mean_difference), [`steer.add_direction`](../space/methods_in_code.md#builtin-steer-add_direction)
  Steering reliability is limited when behaviour lacks a linear representation.

<a id="steering-off-course"></a>

- **Steering off Course: Reliability Challenges in Steering LMs** — Da Silva et al., arXiv, 2025-04-06. [paper](https://arxiv.org/abs/2504.04635)
  edited: activations, decoding · chosen by: na · judged by: DoLa, function vectors and task vectors across many models
  map: [activations × the shelf](../space/map.md#cell-activations-na) · in this repository: not implemented here
  Several inference-time steering methods often provide no gain and can harm performance.

<a id="sae-negative-results"></a>

- **Negative Results for Sparse Autoencoders On Downstream Tasks and Deprioritising SAE Research** — Smith et al. (Google DeepMind), Medium, 2025-03-26. [page](https://deepmindsafetyresearch.medium.com/negative-results-for-sparse-autoencoders-on-downstream-tasks-and-deprioritising-sae-research-6cadcfc125b9)
  edited: none · chosen by: na · judged by: Out-of-distribution harmful-intent probing; SAE probes compared with dense linear probes
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  SAE-based probes underperformed dense linear probes at detecting harmful intent out of distribution, and the team deprioritised fundamental SAE research.

<a id="sae-probing"></a>

- **Are Sparse Autoencoders Useful? A Case Study in Sparse Probing** — Kantamneni et al., arXiv, 2025-02-23. [paper](https://arxiv.org/abs/2502.16681)
  edited: none · chosen by: na · judged by: SAE probes compared with baselines
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  Sparse-autoencoder probes fail to outperform baseline probes.

<a id="axbench"></a>

- **AxBench: Steering LLMs? Even Simple Baselines Outperform Sparse Autoencoders** — Wu et al. (Stanford), ICML 2025, 2025-01-28. [paper](https://arxiv.org/abs/2501.17148) [code](https://github.com/stanfordnlp/axbench)
  edited: activations, prompt · chosen by: na · judged by: prompting and representation-method comparisons
  map: [activations × the shelf](../space/map.md#cell-activations-na) · comparisons named: prompt · in this repository: [`read.mean_difference`](../space/methods_in_code.md#builtin-read-mean_difference), [`steer.add_direction`](../space/methods_in_code.md#builtin-steer-add_direction), [`prompt.system`](../space/methods_in_code.md#builtin-prompt-system), [`paired.three_number`](../space/methods_in_code.md#builtin-paired-three_number)
  Prompting outperforms representation steering methods, while mean differences provide a strong detection baseline.

<a id="steering-generalization"></a>

- **Analyzing the Generalization and Reliability of Steering Vectors** — Tan et al., NeurIPS 2024, 2024-07-17. [paper](https://arxiv.org/abs/2407.12404)
  edited: activations · chosen by: na · judged by: per-input variance and wrong-way steering
  map: [activations × the shelf](../space/map.md#cell-activations-na) · in this repository: [`read.mean_difference`](../space/methods_in_code.md#builtin-read-mean_difference), [`steer.add_direction`](../space/methods_in_code.md#builtin-steer-add_direction)
  Steering effects vary across inputs and can reverse the intended behavioural change.

<a id="prefilling-attack"></a>

- **Jailbreaking Leading Safety-Aligned LLMs with Simple Adaptive Attacks** — Andriushchenko et al., ICLR 2025, 2024-04-02. [paper](https://arxiv.org/abs/2404.02151)
  edited: none · chosen by: scripted · judged by: Attack success rate against safety-aligned models
  map: [read only × a script](../space/map.md#cell-none-scripted) · in this repository: not implemented here
  Simple adaptive attacks, including prefilling the start of the assistant's reply, jailbreak aligned models.

<a id="editing-forgetting"></a>

- **Model Editing at Scale leads to Gradual and Catastrophic Forgetting** — Gupta et al., arXiv, 2024-01-15. [paper](https://arxiv.org/abs/2401.07453)
  edited: weights · chosen by: na · judged by: sequential editing
  map: [weights × the shelf](../space/map.md#cell-weights-na) · in this repository: not implemented here
  Repeated model editing can cause gradual forgetting and eventual collapse.

<a id="ripple-effects"></a>

- **Evaluating the Ripple Effects of Knowledge Editing** — Cohen et al., TACL, 2023-07-24. [paper](https://arxiv.org/abs/2307.12976)
  edited: weights · chosen by: na · judged by: propagation to implied facts
  map: [weights × the shelf](../space/map.md#cell-weights-na) · in this repository: not implemented here
  Edited knowledge fails to propagate consistently to facts implied by the edit.

<a id="localization-editing"></a>

- **Does Localization Inform Editing?** — Hase et al., NeurIPS 2023, 2023-01-10. [paper](https://arxiv.org/abs/2301.04213)
  edited: weights · chosen by: na · judged by: causal-tracing locations versus best editing layers
  map: [weights × the shelf](../space/map.md#cell-weights-na) · in this repository: not implemented here
  Causal localization does not identify the layers that yield the best edits.

<a id="specification-gaming"></a>

- **Specification gaming: the flip side of AI ingenuity** — Krakovna et al. (DeepMind), blog, 2020-04-21. [page](https://deepmind.google/discover/blog/specification-gaming-the-flip-side-of-ai-ingenuity/)
  edited: none · chosen by: na · judged by: not applicable (essay with collected examples)
  map: [read only × the shelf](../space/map.md#cell-none-na) · in this repository: not implemented here
  Agents often satisfy the literal task specification without achieving the intended outcome, a problem the post expects to grow with capability.

## Open directions

### Native interpretability

- [editable-vision-models](#editable-vision-models)
- [shaping-monitoring](#shaping-monitoring)
- [graft](#graft)
- [anybottle](#anybottle)
- [gram](#gram)
- [interpreting-parameters](#interpreting-parameters)
- [features-rewards](#features-rewards)
- [interpretable-sparse-parameters](#interpretable-sparse-parameters)
- [weight-sparse-transformers](#weight-sparse-transformers)
- [priors-in-time](#priors-in-time)
- [parameter-decomposition](#parameter-decomposition)
- [cb-llm](#cb-llm)

### Neuron-level interpretability

- [neuron-basis-theory](#neuron-basis-theory)
- [neuron-basis-applications](#neuron-basis-applications)
- [neuron-communities](#neuron-communities)
- [neurons-interpretable-basis](#neurons-interpretable-basis)
- [networks-clean](#networks-clean)
- [j-lens](#j-lens)
- [natural-language-autoencoders](#natural-language-autoencoders)
- [feature-discovery-agents](#feature-discovery-agents)
- [neuron-sparse-circuits](#neuron-sparse-circuits)
- [neuronscope](#neuronscope)
- [gemma-scope-2](#gemma-scope-2)
- [circuit-tracer](#circuit-tracer)
- [circuit-tracing-methods](#circuit-tracing-methods)
- [biology-llm](#biology-llm)
- [automatic-neuron-description](#automatic-neuron-description)
- [transcoder-circuits](#transcoder-circuits)
- [models-explain-neurons](#models-explain-neurons)

### Agentic model souping

- [ours-merging-agent-cards](#ours-merging-agent-cards)
- [alpha-transfer](#alpha-transfer)
- [merging-survey](#merging-survey)
- [automerge](#automerge)
- [arm](#arm)
- [ap-bmm](#ap-bmm)
- [mergenetic](#mergenetic)
- [reinforced-merging](#reinforced-merging)
- [aim](#aim)
- [mergekit](#mergekit)
- [evolutionary-merging](#evolutionary-merging)
