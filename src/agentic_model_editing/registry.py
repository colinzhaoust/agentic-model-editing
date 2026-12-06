"""Function registration and isolated, transactional plugin discovery.

Next read reference.py for the public interface.
"""
import difflib
import hashlib
import functools
import importlib
import importlib.util
import inspect
import json
import os
import re
import sys
import traceback
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path
from .params import signature_schema, validate_args

ENTRY_POINT_GROUP = 'agentic_model_editing.components'
ENV_PREFIX = 'AME_'
COMPONENTS = {}
DISCOVERY = {}
_BUILTINS = False
_BUILTIN_LOADER = None
DEFAULT_BACKEND = 'fake'


@dataclass
class Component:
    """A decorated function with a validated schema and reproducibility metadata."""
    name: str
    category: str
    version: str
    fn: object
    schema: dict
    kind: str = ''
    cost: int = 0
    backends: tuple = ('fake', 'hf')
    placebo: object = None
    placebo_note: str = ''
    example: object = None
    neutral: object = None
    checker_setup: object = None
    practice_only: bool = False

    @property
    def location(self):
        """Return the definition file and line for diagnostic output."""
        return f'{inspect.getsourcefile(self.fn)}:{self.fn.__code__.co_firstlineno}'

    def call(self, *context, **args):
        """Validate arguments and invoke the registered function with its context."""
        if self.category == 'tool' and context:
            from .subject import ToolSubject
            context = (context[0] if isinstance(context[0], ToolSubject) else ToolSubject(context[0]),) + context[1:]
        return self.fn(*context, **validate_args(self.schema, args, self.name))

    def describe(self):
        """Return JSON-compatible component metadata and its input schema."""
        return dict(name=self.name, category=self.category, version=self.version,
                    description=inspect.getdoc(self.fn) or '', input_schema=self.schema,
                    kind=self.kind, cost=self.cost, backends=self.backends,
                    placebo=self.placebo if not callable(self.placebo) else self.placebo.__name__,
                    placebo_note=self.placebo_note, defined_at=self.location)


def _register(category, name, version, **meta):
    def decorate(fn):
        if not re.fullmatch(r'[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*', name):
            raise ValueError(f"invalid name '{name}'; use lowercase words separated by optional dots, such as my.tool or fixed")
        if not re.fullmatch(r'[1-9][0-9]*-[A-Za-z0-9]+', version):
            raise ValueError(f"{name}: invalid version '{version}'; use N-X, for example 1-A")
        if name in COMPONENTS and not (Path(inspect.getsourcefile(COMPONENTS[name].fn)).resolve() == Path(inspect.getsourcefile(fn)).resolve() and COMPONENTS[name].fn.__qualname__ == fn.__qualname__ and COMPONENTS[name].fn.__code__.co_firstlineno == fn.__code__.co_firstlineno):
            old = COMPONENTS[name]
            raise ValueError(f'{name}: duplicate name at {inspect.getsourcefile(fn)}:{fn.__code__.co_firstlineno}; already defined at {old.location}')
        skip = {'tool': 1, 'problem': 0, 'referee': 2, 'controller': 1, 'grader': 2, 'transform': 1, 'backend': 2}[category]
        params = list(inspect.signature(fn).parameters.values())
        expected = {'tool': ['subject'], 'controller': ['session'], 'referee': ['arms', 'groups'], 'problem': [], 'grader': ['item', 'reply'], 'transform': ['prompt'], 'backend': ['seed', 'meter']}[category]
        if [p.name for p in params[:skip]] != expected:
            raise ValueError(f'{name}: first parameters must be {expected}')
        schema = signature_schema(fn, skip)
        json.dumps(schema, allow_nan=False)
        c = Component(name, category, version, fn, schema, **meta)
        if category == 'tool':
            if not isinstance(c.backends, (tuple, list)) or not c.backends or any(not isinstance(b, str) or not re.fullmatch(r'[a-z][a-z0-9_.]*', b) for b in c.backends):
                raise ValueError(f'{name}: backends must be a tuple of backend names')
            if c.placebo == 'random_direction' and 'vector' not in schema['properties']:
                raise ValueError(f'{name}: random_direction requires a vector parameter')
            if c.neutral is not None:
                for key, value in c.neutral.items():
                    if key not in schema['properties']:
                        raise ValueError(f'{name}: unknown neutral parameter {key}')
                    from .params import coerce
                    coerce(value, schema['properties'][key], name+'.neutral.'+key)
            if c.kind not in ('read', 'edit'):
                raise ValueError(f'{name}: kind must be read or edit')
            if type(c.cost) is not int or c.cost < 0:
                raise ValueError(f'{name}: cost must be a nonnegative integer of passes')
            if c.kind == 'edit' and c.placebo is None and not c.placebo_note:
                raise ValueError(f'{name}: specify placebo or explain placebo_note')
            if callable(c.placebo):
                try:
                    inspect.signature(c.placebo).bind({}, None, {})
                except TypeError as exc:
                    raise ValueError(f'{name}: placebo must accept (args, rng, info)') from exc
            if c.placebo not in (None, 'random_direction', 'shuffle') and not callable(c.placebo):
                raise ValueError(f'{name}: unknown placebo recipe')
        COMPONENTS[name] = c
        @functools.wraps(fn)
        def wrapped(*args, **kwargs):
            bound = inspect.signature(fn).bind_partial(*args, **kwargs)
            names = list(inspect.signature(fn).parameters)[:skip]
            context = [bound.arguments.pop(key) for key in names]
            return c.call(*context, **bound.arguments)
        wrapped.component = c
        return wrapped
    return decorate


def tool(name, version, kind='read', cost=0, backends=('fake', 'hf'), placebo=None, placebo_note='', example=None, neutral=None, practice_only=False):
    """Register a typed read or edit function with cost, placebo and neutral metadata."""
    return _register('tool', name, version, kind=kind, cost=cost, backends=backends,
                     placebo=placebo, placebo_note=placebo_note, example=example, neutral=neutral, practice_only=practice_only)


def problem(name, version, example=None):
    """Register a problem factory with optional checker arguments."""
    return _register('problem', name, version, example=example)


def referee(name, version):
    """Register an arms-and-groups scoring function."""
    return _register('referee', name, version)


def controller(name, version, example=None, checker_setup=None):
    """Register a session controller with optional checker arguments or fixture setup."""
    return _register('controller', name, version, example=example, checker_setup=checker_setup)


def builtins():
    """Load bundled component modules once without numerical dependencies."""
    global _BUILTINS
    if not _BUILTINS:
        if _BUILTIN_LOADER is None:
            raise RuntimeError('component loader has not been configured by the package')
        _BUILTIN_LOADER()
        _BUILTINS = True


def get(name, category=None):
    """Find a registered component or report nearby names and plugin loading help."""
    builtins()
    if name not in COMPONENTS:
        near = difflib.get_close_matches(name, COMPONENTS, n=3)
        raise ValueError(f"unknown component '{name}'" + (f"; did you mean {', '.join(near)}?" if near else '; use ame list') + '; or load its plugin with --plugin / AME_PLUGINS')
    c = COMPONENTS[name]
    if category and c.category != category:
        raise ValueError(f'{name}: expected {category}, got {c.category}')
    return c


def discover(plugins=()):
    """Load file, module and entry-point plugins with per-plugin failure records."""
    builtins()
    candidates = [(p, None) for p in plugins]
    candidates += [(p.strip(), None) for p in os.environ.get(ENV_PREFIX + 'PLUGINS', '').split(',') if p.strip()]
    eps = metadata.entry_points()
    eps = eps.select(group=ENTRY_POINT_GROUP) if hasattr(eps, 'select') else eps.get(ENTRY_POINT_GROUP, [])
    candidates += [(f'entry-point:{ep.name}={ep.value}', ep) for ep in eps]
    for source, ep in candidates:
        source = str(source)
        canonical = str(Path(source).resolve()) if source.endswith('.py') else source
        if canonical in DISCOVERY:
            DISCOVERY[source] = DISCOVERY[canonical]
            continue
        if source in DISCOVERY:
            continue
        before = dict(COMPONENTS)
        previous_modules = set(sys.modules)
        try:
            if ep is not None:
                ep.load()
            elif source.endswith('.py'):
                path = Path(source).resolve()
                module_name = '_ame_plugin_' + hashlib.sha256(str(path).encode()).hexdigest()[:16]
                spec = importlib.util.spec_from_file_location(module_name, path)
                module = importlib.util.module_from_spec(spec)
                sys.modules[module_name] = module
                spec.loader.exec_module(module)
            else:
                importlib.import_module(source)
            DISCOVERY[source] = dict(ok=True, components=sorted(set(COMPONENTS) - set(before)))
        except (Exception, SystemExit) as exc:
            frames = traceback.extract_tb(exc.__traceback__)
            external = [f for f in frames if 'importlib' not in f.filename and 'agentic_model_editing' not in f.filename]
            filename = getattr(exc, 'filename', None) or (external[-1].filename if external else source)
            line = getattr(exc, 'lineno', None) or (external[-1].lineno if external else 0)
            # Keep successful dependencies; undo only definitions owned by the failing file.
            failed_files = {str(Path(filename).resolve()), canonical}
            for name, component in list(COMPONENTS.items()):
                owner = inspect.getsourcefile(component.fn)
                if owner and str(Path(owner).resolve()) in failed_files:
                    if name in before:
                        COMPONENTS[name] = before[name]
                    else:
                        COMPONENTS.pop(name)
            for name in set(sys.modules)-previous_modules:
                module_file = getattr(sys.modules[name], '__file__', None)
                if module_file and str(Path(module_file).resolve()) in failed_files:
                    sys.modules.pop(name, None)
            DISCOVERY[source] = dict(ok=False, error=f'{type(exc).__name__}: {exc}', file=filename, line=line)
        DISCOVERY[canonical] = DISCOVERY[source]
    return DISCOVERY


def plugin_warnings(reported=''):
    """Print each failed plugin once to stderr, unless the command's own error already said it."""
    seen = set()
    for info in DISCOVERY.values():
        if not info['ok']:
            text = f"{info['file']}:{info['line']}: {info['error']}"
            if text not in seen and text not in reported:
                print('warning: ' + text, file=sys.stderr)
            seen.add(text)


def grader(name, version, example=None):
    """Register an item-and-reply scoring function; see graders for examples."""
    return _register('grader', name, version, example=example)


def transform(name, version):
    """Register a prompt transform for data-file baselines; see manifest.py."""
    return _register('transform', name, version)


def backend(name, version='1-A', example=None):
    """Register a Subject factory receiving seed and meter before typed settings."""
    return _register('backend', name, version, example=example)


def backend_spec(spec):
    """Resolve and validate backend-specific settings before loading a model."""
    if not isinstance(spec, dict):
        raise ValueError('subject must be an object')
    c = get(spec.get('backend', DEFAULT_BACKEND), 'backend')
    args = validate_args(c.schema, {k: v for k, v in spec.items() if k != 'backend'}, 'subject.' + c.name)
    return c, args


def model_spec(value):
    """Parse a registered name, NAME:MODEL, or a bare local model path."""
    builtins()
    if value in COMPONENTS and COMPONENTS[value].category == 'backend':
        return {'backend': value}
    name, separator, model = value.partition(':')
    if separator and name in COMPONENTS and COMPONENTS[name].category == 'backend':
        return dict(backend=name, model=model)
    if separator and not value.startswith('/'):
        raise ValueError('unknown backend ' + name)
    return dict(backend='hf', model=value)


from contextlib import contextmanager


@contextmanager
def isolated_registry():
    """Snapshot registration/discovery and unload added plugin owners on exit."""
    builtins()
    components, discovery, modules = dict(COMPONENTS), dict(DISCOVERY), set(sys.modules)
    try:
        yield
    finally:
        owners = {c.fn.__module__ for name,c in COMPONENTS.items() if components.get(name) is not c}
        for name in set(sys.modules)-modules:
            if any(name == owner or name.startswith(owner+'.') or owner.startswith(name+'.') for owner in owners):
                sys.modules.pop(name,None)
        COMPONENTS.clear()
        COMPONENTS.update(components)
        DISCOVERY.clear()
        DISCOVERY.update(discovery)
