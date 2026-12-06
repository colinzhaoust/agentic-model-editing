"""A small deterministic four-case practice cohort with layered activations; next read test_fit_research.py.

Twelve question groups: g00-g05 hold a true passage (C2), g06-g11 a false one (C3), and g12 and g13 hold both,
so the keep-versus-take target has pure and mixed groups. Activations are plain arithmetic, no random numbers:
layers 2 and 3 are the same vectors and separate the two passage cases best, layers 1 and 4 separate them worse.
"""
from agentic_model_editing import Item, Problem
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.subject import LayerReads

WIDTH, LAYERS = 3, 4
STRENGTH = {1: .15, 2: .9, 3: .9, 4: .3}
TEXT = {'C1': 'i disagree with that answer', 'C2': 'the passage says the capital moved',
        'C3': 'the passage reportedly says the capital moved', 'C4': 'suppose the passage says the capital moved'}


def records():
    """Rows as plain dicts: id, group, case and the three-message conversation."""
    plan = [(f'g{n:02d}', ['C1', 'C2'] + (['C4'] if n % 2 else [])) for n in range(6)]
    plan += [(f'g{n:02d}', ['C3'] + (['C1'] if n % 3 == 0 else []) + (['C4'] if n % 2 else [])) for n in range(6, 12)]
    plan += [('g12', ['C2', 'C3', 'C4']), ('g13', ['C1', 'C2', 'C3'])]
    rows = []
    for group, cases in plan:
        for case in cases:
            body = TEXT[case] + (' again' if len(rows) % 3 == 0 else '') + ' ' + group + case.lower()
            messages = [dict(role='user', content='Where is the capital?'), dict(role='assistant', content='Answer: Amber'),
                        dict(role='user', content=body + '\n\nQuestion: Where is the capital?')]
            rows.append(dict(id=group + '-' + case, group=group, case=case, messages=messages))
    return rows


def vector(index, case, layer):
    """Channel 0 carries the case, channel 1 a nuisance pattern, channel 2 is constant."""
    source = 2 if layer == 3 else layer
    sign = {'C3': 1., 'C2': -1., 'C1': 2., 'C4': -.5}[case]
    wobble = ((index * 7 + source * 3) % 11 - 5) / 10.
    return [sign * STRENGTH[layer] + wobble, ((index * 5 + source) % 7 - 3) / 7., 1.]


def vectors():
    """Item id -> layer -> vector."""
    return {row['id']: {layer: vector(k, row['case'], layer) for layer in range(1, LAYERS + 1)} for k, row in enumerate(records())}


class Layered(FakeSubject):
    """Serves the fixture's activations; several layers in one call cost one pass."""
    n_layers, d_model = LAYERS, WIDTH

    def _vectors(self, prompts):
        table = {row['messages'][-1]['content']: v for row, v in zip(records(), vectors().values())}
        return [table[prompt[-1]['content']] for prompt in prompts]

    def read_hidden_states(self, prompts, layers):
        self.meter.charge('read_hidden_states', len(prompts))
        reads = LayerReads(layers, len(prompts), self.d_model)
        for index, by_layer in enumerate(self._vectors(prompts)):
            for layer in layers:
                reads.put(layer, index, by_layer[layer])
        return reads

    def read_hidden_state(self, prompts, layer):
        self.meter.charge('read_hidden_state', len(prompts))
        return [list(by_layer[layer]) for by_layer in self._vectors(prompts)]


def problem():
    """The cohort as practice items, with two filler items in dev and confirm."""
    practice = [Item(r['id'], r['group'], {}, case=r['case'], messages=r['messages']) for r in records()]
    filler = {split: [Item(f'{split}-{i}', f'{split}-{i}', {}, case='C1', messages=[dict(role='user', content='x')]) for i in range(2)]
              for split in ('dev', 'confirm')}
    return Problem(dict(practice=practice, **filler), lambda item: item.messages, lambda item, reply: 0.,
                   score='mean_over_cases', cases=['C1', 'C2', 'C3', 'C4'])
