"""One public-session tool surface for API and shell drivers; next read loop.py."""
import json
from ..params import validate_args
from ..session import json_value
from .clients import Redactor


def schemas(session):
    """Combine compatible component tools with the five public session actions."""
    policy = {'anyOf':[{'type':'array'},{'type':'object'}]}
    definitions = {
        'problem': ({}, []),
        'evaluate': ({'policy':policy, 'reuse':{'type':'boolean','default':False}, 'split':{'type':'string','enum':['practice','dev'],'default':'dev'}}, ['policy']),
        'commit': ({'policy':policy}, ['policy']), 'confirm': ({}, []), 'status': ({}, []),
        'items': ({'split':{'type':'string','enum':['practice','dev'],'default':'practice'}}, [])}
    return session.tool_schemas() + [dict(name=name,description='Public session '+name,
        input_schema=dict(type='object',properties=props,required=required,additionalProperties=False))
        for name,(props,required) in definitions.items()]


def dispatch(session, name, args):
    """Use public session operations only; policies are JSON, never file paths."""
    if not isinstance(args, dict):
        raise ValueError('tool arguments must be an object')
    if name == 'status':
        if args:
            raise ValueError('status takes no arguments')
        return session.status()
    if name == 'show':
        # Not an advertised tool: a driver that can name results (save_as) reads one back in full.
        if set(args) != {'name'} or args['name'] not in session.store:
            raise ValueError('show needs the name of a stored result; stored: '+(', '.join(sorted(map(str,session.store))) or 'nothing yet'))
        return session.store[args['name']]
    choices = {s['name']:s['input_schema'] for s in schemas(session)}
    if name not in choices:
        import difflib
        near = difflib.get_close_matches(str(name),choices,n=3)
        raise ValueError(f"unknown tool '{name}'"+(f"; did you mean {', '.join(near)}?" if near else '; the task file lists every tool'))
    args = validate_args(choices[name],args,name)
    if name == 'problem':
        return session.problem_info()
    if name == 'items':
        return session.items(**args)
    if name == 'commit':
        session.commit(**args)
        return dict(committed=session.committed)
    if name in ('confirm','evaluate'):
        return getattr(session,name)(**args)
    return session.tools(name,**args)


def execute(session, call, redact=None):
    """Turn all tool errors into JSON observations without escaping the loop."""
    redact = redact or Redactor()
    try:
        args = call.get('args',{})
        args = json.loads(args) if isinstance(args,str) else args
        result = dispatch(session,call.get('name'),redact(args))
        if call.get('save_as'):
            from ..serve import stored_summary
            session.store[call['save_as']] = result
            result = {'$ref':call['save_as'],'summary':stored_summary(json_value(result))}
        return redact(json_value(result))
    except Exception as exc:
        return {'error': {'type':type(exc).__name__,'message':redact(str(exc))}}
