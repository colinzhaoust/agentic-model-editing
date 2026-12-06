"""Portable model identities and private-path scrubbing; next read checkpoint.py."""
import hashlib
import os
from contextlib import contextmanager
from contextvars import ContextVar
import re
from pathlib import Path

# Catch absolute paths in values, exception messages and JSON-encoded map keys.
_CREDENTIALS = ContextVar('record_credentials', default=())


@contextmanager
def protect_credentials(key_env=None):
    """Redact environment-only API credentials from all framework record writers."""
    names = ('OPENAI_API_KEY', 'ANTHROPIC_API_KEY', key_env)
    values = tuple(os.environ[name] for name in names if name and os.environ.get(name))
    token = _CREDENTIALS.set(values)
    try:
        yield
    finally:
        _CREDENTIALS.reset(token)


# A slash after '<' starts a closing markup tag such as </think> in a model's reply, not a path.
_PATH = re.compile(r'(?<![\w/<])/(?!/)[^\s\"\'<>;,\]\[{}()]+')
_HOME = re.compile(r'(?:/(?:Users|home)/|~[/\\]|[A-Za-z]:\\(?:Users|home)\\)[^\s\"\']*')


def private_path(value):
    """Whether a string contains an absolute filesystem or home path."""
    return isinstance(value, str) and bool(value.startswith('/') or _PATH.search(value) or _HOME.search(value))


def scrub(value):
    """Replace paths with opaque stable hashes; never persist their basenames."""
    if isinstance(value, str):
        for secret in _CREDENTIALS.get():
            value = value.replace(secret, '[redacted]')
        def token(match):
            return 'path-sha256:' + hashlib.sha256(match.group().encode()).hexdigest()
        if value == '/':
            return 'path-sha256:' + hashlib.sha256(value.encode()).hexdigest()
        return _HOME.sub(token, _PATH.sub(token, value))
    if isinstance(value, dict):
        return {scrub(k): scrub(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [scrub(v) for v in value]
    return value


def require_portable(value):
    """Refuse private paths anywhere in a record, including mapping keys."""
    if isinstance(value, dict):
        for key, item in value.items():
            require_portable(key)
            require_portable(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            require_portable(item)
    elif private_path(value):
        raise ValueError('record contains an absolute or home path')


def model_identity(model, model_name=None, revision=None, architecture='unknown', precision='unknown'):
    """Resolve hub snapshots to ORG/NAME and their hash, never a local pathname."""
    value = str(model or 'unselected')
    match = re.search(r'(?:^|/)models--([^/]+)/snapshots/([^/]+)(?:/|$)', value)
    if match:
        name = match.group(1).replace('--', '/')
        revision = match.group(2)
    elif private_path(value) or Path(value).exists():
        name = Path(value).name
    else:
        name = value
    name = model_name or name
    require_portable(name)
    return dict(model_name=name, model_revision=revision, architecture=architecture, precision=precision)


def subject_identity(subject):
    """Describe the loaded architecture and effective precision."""
    native = getattr(subject, 'native', None)
    parameters = getattr(native, 'parameters', None)
    parameter = next(iter(parameters()), None) if callable(parameters) else None
    precision = str(parameter.dtype).removeprefix('torch.') if parameter is not None else str(getattr(subject, 'dtype', 'float64'))
    return model_identity(subject.name, getattr(subject, 'model_name', None), getattr(subject, 'revision', None),
                          type(native).__name__ if native is not None else type(subject).__name__, precision)


def portable_fingerprint(subject):
    """Hash model state without process addresses; live restoration retains exact identities."""
    from .subject import digest
    if not hasattr(subject, '_fingerprint_state'):
        return subject.fingerprint()
    value = subject._fingerprint_state()
    # Method and hook identities remain in the live baseline check. Export names
    # and all numerical/model state; source hashes bind the implementation separately.
    if isinstance(value.get('methods'), list):
        value['methods'] = [name for name, identity in value['methods']]
    if 'hooks' in value:
        value['hooks'] = [(name, kind, [key for key, identity in hooks]) for name,kind,hooks in value['hooks']]
    def clean(node):
        if isinstance(node, dict):
            return {key: ('process-local' if key in ('callable','identity') else clean(item)) for key,item in node.items()}
        if isinstance(node, (list,tuple)):
            return [clean(item) for item in node]
        return node
    return digest(clean(value))
