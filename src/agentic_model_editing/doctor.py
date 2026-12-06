"""Measured local-model checks; read real-models.md for checks requiring human judgment.

Next read reference.py for the public interface.
"""
import re
import time
from .subject import PassMeter


def missing_folder(model):
    """Whether MODEL is written as a path (not a cached model id) and nothing is there."""
    from pathlib import Path
    return model.startswith(('/', '.', '~')) and not Path(model).expanduser().exists()


def environment_lines(libraries, plugins):
    """Python, the optional model libraries (looked up, never imported) and the plugin heading."""
    import platform
    found = [f'{name} {version}' for name, version in libraries.items() if version != 'unavailable']
    absent = [name for name, version in libraries.items() if version == 'unavailable']
    backend = ('hf backend libraries: ' + (', '.join(found) or 'none installed') +
               ('; not installed: ' + ', '.join(absent) + " (from a clone of this repository: pip install -e '.[hf]')" if absent else ''))
    return ['Python: ' + platform.python_version(), backend,
            'Plugins: ' + ('each line is one --plugin, AME_PLUGINS or entry-point source' if plugins else 'none loaded')]


def doctor(model, dtype='float32', device='cpu', allow_download=False):
    """Load a cached model and report measurements without downloading by default."""
    from .backends.hf import HFSubject
    try:
        subject = HFSubject(model, dtype=dtype, device=device, local_files_only=not allow_download)
    except Exception as exc:
        return [dict(status='FAIL', name='load', value=f'{type(exc).__name__}: {exc}')]
    try:
        return doctor_subject(subject)
    finally:
        subject.close()


def doctor_subject(subject):
    """Measure restoration, edits, prompt rendering, stopping, padding and accounting."""
    from .records import subject_identity
    checks = [dict(name='model identity', status='PASS', value=subject_identity(subject)),
              library_hidden_state_hooks(subject)]
    def add(name, ok, value):
        checks.append(dict(name=name, status='PASS' if ok else 'FAIL', value=value))
    def attempt(name, fn):
        try:
            fn()
        except Exception as exc:
            add(name, False, f'{type(exc).__name__}: {exc}')
    prompt = 'What is two plus two?'
    # Select valid vocabulary entries rather than assuming A and B are single tokens.
    tokens = [subject.tokenizer.decode([i]) for i in range(len(subject.tokenizer))
              if i not in subject.tokenizer.all_special_ids]
    tokens = [t for t in tokens if len(subject.tokenizer.encode(t, add_special_tokens=False)) == 1][:2]
    if len(tokens) < 2:
        return [dict(name='vocabulary', status='FAIL', value='need two readable single-token strings')]
    start = time.monotonic()
    baseline = subject.fingerprint()
    add('fingerprint stable', baseline == subject.fingerprint(), {'seconds': time.monotonic()-start})
    for name, fn in [('generate', lambda: subject.generate([prompt], max_new_tokens=16)),
                     ('read_residual', lambda: subject.read_residual([prompt], 0, exact=True)),
                     ('read_logits', lambda: subject.read_logits([prompt], tokens, exact=True)),
                     ('long prompt', lambda: subject.read_logits([prompt * 8], tokens, exact=True))]:
        def measurement(name=name, fn=fn):
            used = subject.meter.used
            fn()
            add(name + ' fingerprint', baseline == subject.fingerprint(), subject.fingerprint())
            add(name + ' cost', subject.meter.used-used == 1, {'expected': 1, 'measured': subject.meter.used-used})
        attempt(name, measurement)
    vector = [1.] + [0.] * (subject.d_model-1)
    edits = [('add', lambda: subject.edit_residual(0, 'add', vector, 3.)),
             ('project_out', lambda: subject.edit_residual(0, 'project_out', vector)),
             ('scale_along', lambda: subject.edit_residual(0, 'scale_along', vector, 0.)),
             ('clamp_along', lambda: subject.edit_residual(0, 'clamp_along', vector, [0., 0.])),
             ('relative short vector', lambda: subject.edit_residual(0, 'add', [v*1e-4 for v in vector], 1., True)),
             ('head', lambda: subject.scale_head(0, 0, 0.)),
             ('bias', lambda: subject.bias_logits({tokens[0]: 10.})),
             ('system', lambda: subject.set_system('Answer briefly.')),
             ('prefix', lambda: subject.set_reply_prefix('Answer: '))]
    for name, create in edits:
        def measurement(name=name, create=create):
            before = subject.read_logits([prompt], tokens, exact=True)
            with subject.edited(create()):
                during = subject.read_logits([prompt], tokens, exact=True)
            after = subject.read_logits([prompt], tokens, exact=True)
            delta = max(abs(during[0][t]-before[0][t]) for t in tokens)
            add(name + ' effect', delta > 0, {'max_logit_difference': delta})
            add(name + ' restoration', before == after and baseline == subject.fingerprint(), {'exact_logits': before == after, 'fingerprint': baseline == subject.fingerprint()})
        attempt(name, measurement)
    attempt('head layout', lambda: _head_layout(subject, prompt, tokens, add, checks))
    attempt('weight edit', lambda: _weight_edit(subject, prompt, tokens, baseline, checks))
    def stopping():
        reply = subject.generate([prompt], max_new_tokens=64)[0]
        add('end of turn', reply.finish_reason == 'eos' and reply.token_count <= 64,
            dict(finish_reason=reply.finish_reason, tokens=reply.token_count, eos_token_ids=subject.eos_ids()))
    attempt('end of turn', stopping)
    for label, system, prefix in [('plain', '', ''), ('system', 'Answer briefly.', ''), ('prefix', '', 'Answer: ')]:
        def render(label=label, system=system, prefix=prefix):
            with subject.edited(subject.set_system(system), subject.set_reply_prefix(prefix)):
                text = subject._prompt(prompt)
            add('render ' + label, True, text)
            bos = subject.tokenizer.bos_token
            add('single BOS ' + label, not bos or (bos+bos not in text and bos+' '+bos not in text), {'bos': bos})
            date = re.search(r'(?im)^.*(?:\d{4}-\d{2}-\d{2}|date:|today).*$', text)
            checks.append(dict(name='date line ' + label, status='WARN' if date else 'PASS',
                               value=dict(line=date.group(0) if date else None,
                                          fix='Pass --date "10 Nov 2026" to ame run, or set chat_template_args: {"date_string": "10 Nov 2026"} in subject configuration; an unpinned date has been seen to move behaviour from one day to the next.')))
        attempt('render ' + label, render)
    def padding():
        for kind in ('logits', 'residual'):
            read = (lambda ps: subject.read_logits(ps, tokens, exact=True)) if kind == 'logits' else (lambda ps: subject.read_residual(ps, 0, exact=True))
            alone, mixed = read([prompt])[0], read([prompt, 'Hi'])[0]
            av, bv = (list(alone.values()), list(mixed.values())) if isinstance(alone, dict) else (alone, mixed)
            delta = max(abs(x-y) for x, y in zip(av, bv))
            add(kind + ' padding invariance', alone == mixed, {'max_difference': delta})
    attempt('padding', padding)
    add('receipts', subject.meter.used == len(subject.meter.receipts), {'passes': subject.meter.used, 'receipts': len(subject.meter.receipts)})
    add('loaded dtypes', True, {kind: {name: str(t.dtype) for name, t in entries} for kind, entries in
                               [('parameters', subject.native.named_parameters()), ('buffers', subject.native.named_buffers())]})
    return checks


def _head_layout(subject, prompt, tokens, add, checks):
    block = subject.layers[0]
    projection = None
    for attention_name, projection_name in (('self_attn', 'o_proj'), ('attn', 'c_proj'), ('attention', 'dense')):
        attention = getattr(block, attention_name, None)
        if attention is not None and hasattr(attention, projection_name):
            projection = getattr(attention, projection_name)
            break
    if projection is None:
        checks.append(dict(name='head layout', status='SKIP', value='unsupported architecture ' + type(block).__name__))
        return
    with subject.edited(subject.scale_head(0, 0, 0.)):
        hooked = subject.read_logits([prompt], tokens, exact=True)
    def zero_slice(module, inputs):
        x = inputs[0].clone()
        x[..., :x.shape[-1]//subject.n_heads] = 0
        return (x,) + inputs[1:]
    handle = projection.register_forward_pre_hook(zero_slice)
    try:
        manual = subject.read_logits([prompt], tokens, exact=True)
    finally:
        handle.remove()
    add('head layout', manual == hooked, {'architecture': type(block).__name__, 'equal': manual == hooked})


def _weight_edit(subject, prompt, tokens, baseline, checks):
    """Edit up to 64 columns of one MLP output matrix, then compare the whole tensor before, during and after.

    PASS needs all of: the chosen columns changed, no other column and no bias value did, the fingerprint
    differed while the edit was applied, and after undo the full tensor, the fingerprint and the logits are
    exactly the original ones. SKIP names an architecture whose MLP output matrix is not recognised.
    """
    import math
    from .backends.hf import dependencies, find_mlp_output, same_bits
    torch, _ = dependencies()
    try:
        name, module, transposed = find_mlp_output(subject.layers[0], subject.d_model)
    except ValueError as exc:
        checks.append(dict(name='weight edit', status='SKIP', value=str(exc)))
        return
    matrix = module.weight.data.t() if transposed else module.weight.data
    width = matrix.shape[1]
    columns = list(range(0, width, max(1, width // 64)))[:64] if width > 1 else [0]
    others = sorted(set(range(width)) - set(columns))
    vector = [math.sin(i + 1.) for i in range(subject.d_model)]
    original = matrix.clone()
    bias = module.bias.data.clone() if getattr(module, 'bias', None) is not None else None
    before = subject.read_logits([prompt], tokens, exact=True)
    with subject.edited(subject.edit_weights(0, vector, 1., columns)):
        applied, fingerprint = matrix.clone(), subject.fingerprint()
        during = subject.read_logits([prompt], tokens, exact=True)
    after = subject.read_logits([prompt], tokens, exact=True)
    value = dict(module=name, layer=0, columns=len(columns), dtype=str(matrix.dtype),
                 columns_changed=not torch.equal(applied[:, columns], original[:, columns]),
                 other_columns_untouched=not others or same_bits(applied[:, others], original[:, others]),
                 bias_untouched=bias is None or same_bits(module.bias.data, bias),
                 fingerprint_changed_while_applied=fingerprint != baseline,
                 full_tensor_restored=same_bits(matrix, original), fingerprint_restored=baseline == subject.fingerprint(),
                 exact_logits=before == after,
                 max_logit_difference=max(abs(during[0][t] - before[0][t]) for t in tokens))
    ok = all(v for k, v in value.items() if type(v) is bool)
    checks.append(dict(name='weight edit', status='PASS' if ok else 'FAIL', value=value))


def check_record(model, dtype, checks, version, model_name=None):
    """Package measured checks for docs/models.md; see scripts/generate_models.py."""
    from datetime import datetime, timezone
    from importlib import metadata
    versions = {}
    for name in ('torch', 'transformers', 'tokenizers'):
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = 'unavailable'
    layout = next((c['value'] for c in checks if c['name'] == 'head layout'), {})
    from .records import model_identity, scrub
    identity = next((c['value'] for c in checks if c['name'] == 'model identity'),
                    model_identity(model, model_name, precision=dtype))
    if model_name:
        identity['model_name'] = model_name
    return scrub(dict(version=version, **identity, checked_at=datetime.now(timezone.utc).isoformat() if model else None,
                      library_versions=versions, checks=checks))


def library_hidden_state_hooks(subject):
    """Informational probe on a disposable copy; never mutate the checked model."""
    import copy
    from .backends.hf import dependencies
    torch, _ = dependencies()
    try:
        model = copy.deepcopy(subject.native)
        def count():
            return sum(len(getattr(m, attr)) for m in model.modules()
                       for attr in ('_forward_hooks', '_forward_pre_hooks', '_backward_hooks'))
        before = count()
        with torch.no_grad():
            model(**subject._encode(['Hello']), **{'output_hidden_states': True}, use_cache=False)
        after = count()
        return dict(name='library hidden-state hooks', status='INFO',
                    value=dict(before=before, after=after, retained=after-before))
    except Exception as exc:
        return dict(name='library hidden-state hooks', status='INFO',
                    value=dict(unavailable=type(exc).__name__))
