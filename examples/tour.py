"""A laptop tour of reads, edits, budgets and controls; next read docs/tour.md."""
import argparse
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
from agentic_model_editing import BudgetExceeded, PassMeter, Reply, Session, run
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.controllers import direction
from agentic_model_editing.registry import get
from agentic_model_editing.runner import prepare, execute
from agentic_model_editing.cli import main as ame
from agentic_model_editing.display import state_digest, human, number


def load_subject(state):
    subject = FakeSubject(meter=PassMeter(8))
    problem = get('toy.habit').call(seed=0)
    state.update(subject=subject, problem=problem, session=Session(subject, problem))
    print(f'1. Loaded {subject.name}: {subject.n_layers} layers, {subject.d_model} channels.')
    print('The planted defect makes restoration and unintended damage visible.')


def read_scores(state):
    scores = get('read.logits').call(state['subject'], prompts=['signal B strength 2 habit'], tokens=['A', 'B'])
    print('2. Next-token logits:', human(scores[0]))
    print('A scores higher even though the input signal says B; a read spends one pass.')


def fit_direction(state):
    state['vector'] = direction(state['session'], layer=1)
    print('3. Fitted a unit mean-difference direction from 16 affected practice items.')
    print(f"First coordinate: {number(state['vector'][0], vector=True)}; two cohort reads, no confirm items.")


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


def inspect_problem(state):
    problem = state['problem']
    item = problem.items_by_split['practice'][0]
    score = get('exact_match').call(item, Reply(item.gold))
    print('6. Cases:', ', '.join(problem.cases), '; split sizes:', ', '.join(str(len(v)) for v in problem.items_by_split.values()))
    print(f'An example reply equal to its gold receives {number(score)} from exact_match.')
    print('The session exposes practice and dev; confirmation stays sealed.')


def search(state):
    config = dict(problem='toy.habit', controller={'name': 'grid.steer', 'args': {'layers': [1], 'doses': [1., 2., 4.]}},
                  budget=6, seed=0, out=str(state['out']/'habit'))
    context = prepare(config)
    state['record'] = execute(context)
    state['context'] = context
    print('7. Scripted grid: identity, then doses 1, 2 and 4 at block 1.')
    print(f"Search used {state['record']['passes']['controller']}/6 passes; selected dose {state['record']['policy'][0]['args']['dose']:.1f} on dev.")


def commit_confirm(state):
    session = state['context']['session']
    actions = [event['action'] for event in session.trajectory]
    assert actions.count('commit') == actions.count('confirm') == 1
    print('8. The controller committed one edit, then confirmed once; the session is closed.')
    print(f"The referee spent {state['record']['passes']['referee']} separate passes on held-out arms and prompt selection.")


def compare_controls(state):
    verdict = state['record']['verdict']
    for index, name in enumerate(('unedited', 'placebo', 'best_prompt')):
        value = verdict['comparisons'][name]
        lo, hi = value['interval']
        label = '9. Paired comparisons:' if index == 0 else '                     '
        print(f"{label} edit - {name}: {number(value['difference'], signed=True)} [{number(lo, signed=True)}, {number(hi, signed=True)}].")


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


def no_edit(state):
    changed = run(problem='toy.clean', controller={'name': 'fixed', 'args': {'policy': state['record']['policy']}},
                  out=str(state['out']/'clean-fixed'), budget=0)
    chosen = run(problem='toy.clean', controller={'name': 'grid.steer', 'args': {'layers': [1], 'doses': [1., 2., 4.]}},
                 out=str(state['out']/'clean-search'), budget=6)
    assert chosen['policy'] == []
    print(f"11. Same edit on toy.clean: unedited {number(changed['controls']['unedited']['mean'])}, edited {number(changed['edited']['mean'])}.")
    print(f"The same grid chooses no edit: policy [], score {number(chosen['edited']['mean'])}.")
    print('An already-correct model needs no intervention; identity wins the tie against needless changes.')


STEPS = (load_subject, read_scores, fit_direction, apply_remove, refuse_pass, inspect_problem,
         search, commit_confirm, compare_controls, report, no_edit)


def tour(out):
    """Run once in an output directory and return each step's real stdout."""
    state, blocks = {'out': Path(out)}, []
    for step in STEPS:
        stream = io.StringIO()
        with redirect_stdout(stream):
            step(state)
        blocks.append(stream.getvalue())
    return blocks


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='keep records here; otherwise use a temporary directory')
    args = parser.parse_args(argv)
    if args.out:
        blocks = tour(args.out)
    else:
        with tempfile.TemporaryDirectory() as directory:
            blocks = tour(directory)
    print('\n'.join(block.rstrip() for block in blocks))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
