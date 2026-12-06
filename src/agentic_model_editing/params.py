"""Small, strict JSON argument schemas. Validation follows JSON types without numeric-string coercion.

Next read reference.py for the public interface.
"""
import inspect
import math
import typing
import types
import re
from dataclasses import dataclass

MISSING = inspect.Parameter.empty


@dataclass
class Param:
    """A default, numeric bounds, choices and parameter help for JSON schemas."""
    default: object = MISSING
    ge: float = None
    le: float = None
    choices: object = None
    doc: str = ""


def type_schema(annotation):
    """Translate supported annotations into strict JSON schema types."""
    origin, args = typing.get_origin(annotation), typing.get_args(annotation)
    if annotation is typing.Any:
        return {}
    if origin is typing.Annotated:
        return type_schema(args[0])
    if origin in (typing.Union, getattr(types, 'UnionType', typing.Union)):
        return {"anyOf": [type_schema(a) for a in args]}
    if annotation is type(None):
        return {"type": "null"}
    if annotation in (str, int, float, bool):
        return {"type": {str: "string", int: "integer", float: "number", bool: "boolean"}[annotation]}
    if origin in (list, tuple) or annotation in (list, tuple):
        return {"type": "array", "items": type_schema(args[0]) if args else {}}
    if origin is dict or annotation is dict:
        return {"type": "object", "additionalProperties": type_schema(args[1]) if args else {}}
    raise ValueError(f"unsupported annotation {annotation!r}; use str, int, float, bool, list or dict")


def signature_schema(fn, skip=0):
    """Build a parameter schema and validate defaults at definition time."""
    hints = typing.get_type_hints(fn, include_extras=True)
    properties, required = {}, []
    for p in list(inspect.signature(fn).parameters.values())[skip:]:
        if p.kind not in (p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY):
            raise ValueError(f"{fn.__name__}: parameter '{p.name}' must be a named argument")
        if p.name not in hints:
            raise ValueError(f"{fn.__name__}: parameter '{p.name}' needs a type annotation; write {p.name}: float")
        annotation = hints[p.name]
        meta = p.default if isinstance(p.default, Param) else Param(p.default)
        if typing.get_origin(annotation) is typing.Annotated:
            meta = next((x for x in typing.get_args(annotation)[1:] if isinstance(x, Param)), meta)
            if meta.default is MISSING and p.default is not MISSING:
                meta = Param(p.default, meta.ge, meta.le, meta.choices, meta.doc)
        # Older Python adds Optional for a None default; normalize explicitly.
        schema = type_schema(annotation)
        if meta.default is None and 'anyOf' not in schema and schema.get('type') != 'null':
            schema = {'anyOf': [schema, {'type': 'null'}]}
        if meta.default is MISSING:
            required.append(p.name)
        else:
            schema['default'] = meta.default
        for key, value in [('minimum', meta.ge), ('maximum', meta.le), ('enum', meta.choices)]:
            if value is not None:
                schema[key] = value
        if meta.doc:
            schema['description'] = meta.doc
        if not meta.doc:
            match = re.search(r'^\s*' + re.escape(p.name) + r':\s*(.+)$', inspect.getdoc(fn) or '', re.M)
            if match:
                schema['description'] = match.group(1)
        if meta.default is not MISSING:
            coerce(meta.default, schema, f'{fn.__name__}.{p.name} default')
        properties[p.name] = schema
    return dict(type='object', properties=properties, required=required, additionalProperties=False)


def coerce(value, schema, path):
    """Validate a JSON value recursively without coercing numeric strings."""
    if 'anyOf' in schema:
        for choice in schema['anyOf']:
            try:
                return coerce(value, dict({k: v for k, v in schema.items() if k != 'anyOf'}, **choice), path)
            except ValueError:
                pass
        raise ValueError(f"{path}: value does not match any allowed type")
    kind = schema.get('type')
    expected = dict(string=str, integer=int, number=(int, float), boolean=bool, array=list, object=dict, null=type(None))
    if kind and (not isinstance(value, expected[kind]) or (kind in ('integer', 'number') and isinstance(value, bool))):
        raise ValueError(f"{path}: expected {kind}, got {type(value).__name__}; supply JSON type {kind}")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{path}: expected a finite number")
    if 'minimum' in schema and type(value) in (int, float) and value < schema['minimum']:
        raise ValueError(f"{path}: must be >= {schema['minimum']}")
    if 'maximum' in schema and type(value) in (int, float) and value > schema['maximum']:
        raise ValueError(f"{path}: must be <= {schema['maximum']}")
    if 'enum' in schema and value not in schema['enum']:
        raise ValueError(f"{path}: choose one of {schema['enum']}")
    if kind == 'array':
        value = [coerce(v, schema.get('items', {}), f'{path}[{i}]') for i, v in enumerate(value)]
    if kind == 'object':
        if any(not isinstance(k, str) for k in value):
            raise ValueError(f"{path}: JSON object keys must be strings")
        sub = schema.get('additionalProperties', {})
        if isinstance(sub, dict):
            value = {k: coerce(v, sub, f'{path}.{k}') for k, v in value.items()}
    return value


def validate_args(schema, args, name):
    """Reject unknown or missing arguments and validate provided values and defaults."""
    if not isinstance(args, dict):
        raise ValueError(f'{name}: arguments must be an object')
    props = schema['properties']
    unknown = set(args) - set(props)
    if unknown:
        raise ValueError(f"{name}: unknown arguments {sorted(unknown)}; allowed: {', '.join(props) or '(none)'}")
    out = {}
    for key, spec in props.items():
        if key in args:
            out[key] = coerce(args[key], spec, f'{name}.{key}')
        elif 'default' in spec:
            out[key] = coerce(spec['default'], spec, f'{name}.{key}')
        else:
            raise ValueError(f'{name}.{key}: required argument missing; supply {key}')
    return out
