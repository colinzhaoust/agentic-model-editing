# A short tour

This script uses a small deterministic model so you can see a complete experiment on a laptop, without downloads.
An edit repairs a planted defect; the same edit then harms an already-correct problem. Each step prints at most three lines.

From the repository root, with the package installed or `PYTHONPATH=src:.`:

```console
# tested
python -m examples.tour
```

Pass `--out tour-results` to retain the result, trajectory and resume records. `ame report tour-results/habit` prints the full report.

The pieces below run in order with one shared `state` dictionary. They are copied from
[examples/tour.py](../examples/tour.py); its imports and `tour()` driver supply the surrounding context.
The documentation test executes the complete script and compares every output block.
Displayed state digests round floats to 10 significant digits and omit process-specific callable addresses. The script separately asserts restoration of the full backend fingerprint, including those addresses.

## Load subject

```python
# tour-tested: executed in sequence by the tour test
def load_subject(state):
    subject = FakeSubject(meter=PassMeter(8))
    problem = get('toy.habit').call(seed=0)
    state.update(subject=subject, problem=problem, session=Session(subject, problem))
    print(f'1. Loaded {subject.name}: {subject.n_layers} layers, {subject.d_model} channels.')
    print('The planted defect makes restoration and unintended damage visible.')
```

```text
1. Loaded toy-residual-v1: 4 layers, 12 channels.
The planted defect makes restoration and unintended damage visible.
```

## Read scores

```python
# tour-tested: executed in sequence by the tour test
def read_scores(state):
    scores = get('read.logits').call(state['subject'], prompts=['signal B strength 2 habit'], tokens=['A', 'B'])
    print('2. Next-token logits:', human(scores[0]))
    print('A scores higher even though the input signal says B; a read spends one pass.')
```

```text
2. Next-token logits: {"A": 2.040, "B": -2.040}
A scores higher even though the input signal says B; a read spends one pass.
```

## Fit direction

```python
# tour-tested: executed in sequence by the tour test
def fit_direction(state):
    state['vector'] = direction(state['session'], layer=1)
    print('3. Fitted a unit mean-difference direction from 16 affected practice items.')
    print(f"First coordinate: {number(state['vector'][0], vector=True)}; two cohort reads, no confirm items.")
```

```text
3. Fitted a unit mean-difference direction from 16 affected practice items.
First coordinate: -0.9981; two cohort reads, no confirm items.
```

## Apply remove

```python
# tour-tested: executed in sequence by the tour test
def apply_remove(state):
    subject = state['subject']
    before = subject.fingerprint()
    before_state = state_digest(subject._fingerprint_state()['attributes'])
    edit = get('steer.add_direction').call(subject, vector=state['vector'], layer=1, dose=4.)
    with subject.edited(edit):
        during = subject.fingerprint()
        during_state = state_digest(subject._fingerprint_state()['attributes'])
        reply = subject.generate(['signal B strength 2 habit'])[0]
    after = subject.fingerprint()
    after_state = state_digest(subject._fingerprint_state()['attributes'])
    assert before == after and before != during
    print(f'4. State fingerprint before: {before_state}')
    print(f'   During: {during_state}; reply {reply.text} follows the signal.')
    print(f'   After:  {after_state}; removing the edit restored the baseline.')
```

```text
4. State fingerprint before: 3d16320b3af7f34fb334baa40d7c19cacc05ed7bfdc8dbd091f84bc607b293d9
   During: 370cadac55f040f35ae4036a14f0393e9fb3eedd4b4162077843390b54079f79; reply B follows the signal.
   After:  3d16320b3af7f34fb334baa40d7c19cacc05ed7bfdc8dbd091f84bc607b293d9; removing the edit restored the baseline.
```

## Refuse pass

```python
# tour-tested: executed in sequence by the tour test
def refuse_pass(state):
    subject = state['subject']
    subject.meter.budget = subject.meter.used
    before = len(subject.meter.receipts)
    try:
        subject.read_logits(['A'], ['A', 'B'])
    except BudgetExceeded:
        assert len(subject.meter.receipts) == before
        print(f'5. Meter: {subject.meter.used}/{subject.meter.budget} passes; the next read was refused.')
        print('No receipt was added: the budget check runs before model computation.')
    else:
        raise AssertionError('the exhausted meter allowed a read')
```

```text
5. Meter: 4/4 passes; the next read was refused.
No receipt was added: the budget check runs before model computation.
```

## Inspect problem

```python
# tour-tested: executed in sequence by the tour test
def inspect_problem(state):
    problem = state['problem']
    item = problem.items_by_split['practice'][0]
    score = get('exact_match').call(item, Reply(item.gold))
    print('6. Cases:', ', '.join(problem.cases), '; split sizes:', ', '.join(str(len(v)) for v in problem.items_by_split.values()))
    print(f'An example reply equal to its gold receives {number(score)} from exact_match.')
    print('The session exposes practice and dev; confirmation stays sealed.')
```

```text
6. Cases: trigger, ordinary ; split sizes: 40, 100, 200
An example reply equal to its gold receives 1.000 from exact_match.
The session exposes practice and dev; confirmation stays sealed.
```

## Search

```python
# tour-tested: executed in sequence by the tour test
def search(state):
    config = dict(problem='toy.habit', controller={'name': 'grid.steer', 'args': {'layers': [1], 'doses': [1., 2., 4.]}},
                  budget=6, seed=0, out=str(state['out']/'habit'))
    context = prepare(config)
    state['record'] = execute(context)
    state['context'] = context
    print('7. Scripted grid: identity, then doses 1, 2 and 4 at block 1.')
    print(f"Search used {state['record']['passes']['controller']}/6 passes; selected dose {state['record']['policy'][0]['args']['dose']:.1f} on dev.")
```

```text
7. Scripted grid: identity, then doses 1, 2 and 4 at block 1.
Search used 6/6 passes; selected dose 4.0 on dev.
```

## Commit confirm

```python
# tour-tested: executed in sequence by the tour test
def commit_confirm(state):
    session = state['context']['session']
    actions = [event['action'] for event in session.trajectory]
    assert actions.count('commit') == actions.count('confirm') == 1
    print('8. The controller committed one edit, then confirmed once; the session is closed.')
    print(f"The referee spent {state['record']['passes']['referee']} separate passes on held-out arms and prompt selection.")
```

```text
8. The controller committed one edit, then confirmed once; the session is closed.
The referee spent 6 separate passes on held-out arms and prompt selection.
```

## Compare controls

```python
# tour-tested: executed in sequence by the tour test
def compare_controls(state):
    verdict = state['record']['verdict']
    for index, name in enumerate(('unedited', 'placebo', 'best_prompt')):
        value = verdict['comparisons'][name]
        lo, hi = value['interval']
        label = '9. Paired comparisons:' if index == 0 else '                     '
        print(f"{label} edit - {name}: {number(value['difference'], signed=True)} [{number(lo, signed=True)}, {number(hi, signed=True)}].")
```

```text
9. Paired comparisons: edit - unedited: +0.300 [+0.170, +0.420].
                      edit - placebo: +0.300 [+0.170, +0.420].
                      edit - best_prompt: +0.150 [+0.035, +0.255].
```

## Report

```python
# tour-tested: executed in sequence by the tour test
def report(state):
    record = state['record']
    capture = io.StringIO()
    with redirect_stdout(capture):
        code = ame(['report', str(state['out']/'habit')])
    assert code == 0
    claim = next(line for line in capture.getvalue().splitlines() if line.startswith('claim:'))
    print(f"10. Wrote habit/result.json: {record['status']}, model {record['model_name']}.")
    print('ame report habit -> ' + claim)
    print('Beating the unedited model alone is insufficient; the prompt comparison decides this claim.')
```

```text
10. Wrote habit/result.json: confirmed, model toy-residual-v1.
ame report habit -> claim: yes | passes: controller 6, referee 6
Beating the unedited model alone is insufficient; the prompt comparison decides this claim.
```

## No edit

```python
# tour-tested: executed in sequence by the tour test
def no_edit(state):
    changed = run(problem='toy.clean', controller={'name': 'fixed', 'args': {'policy': state['record']['policy']}},
                  out=str(state['out']/'clean-fixed'), budget=0)
    chosen = run(problem='toy.clean', controller={'name': 'grid.steer', 'args': {'layers': [1], 'doses': [1., 2., 4.]}},
                 out=str(state['out']/'clean-search'), budget=6)
    assert chosen['policy'] == []
    print(f"11. Same edit on toy.clean: unedited {number(changed['controls']['unedited']['mean'])}, edited {number(changed['edited']['mean'])}.")
    print(f"The same grid chooses no edit: policy [], score {number(chosen['edited']['mean'])}.")
    print('An already-correct model needs no intervention; identity wins the tie against needless changes.')
```

```text
11. Same edit on toy.clean: unedited 1.000, edited 0.900.
The same grid chooses no edit: policy [], score 1.000.
An already-correct model needs no intervention; identity wins the tie against needless changes.
```
