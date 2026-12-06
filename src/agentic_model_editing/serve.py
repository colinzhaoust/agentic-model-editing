"""One JSON request and one JSON response per line, with no vendor dependencies.

Next read reference.py for the public interface.
"""
import json
import sys
from .runner import prepare, finish, strict_keys
from .session import json_value


def stored_summary(value, depth=0):
    """Describe a stored result briefly: scalars and short lists as they are, long lists by length."""
    if isinstance(value, dict):
        if depth >= 2:
            return {'keys': sorted(value)[:20]}
        return {k: stored_summary(v, depth + 1) for k, v in list(value.items())[:40]}
    if isinstance(value, (list, tuple)):
        if len(value) <= 8 and all(isinstance(v, (int, float, str, bool)) or v is None for v in value):
            return list(value)
        return {'list_length': len(value)}
    if isinstance(value, str) and len(value) > 200:
        return value[:200] + '…'
    return value


def serve(config, stdin=None, stdout=None):
    """Process JSON-line requests and preserve completed results through later errors."""
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    context = prepare(dict(config, controller='external'))
    session = context['session']
    saved = False
    for line in stdin:
        request = None
        try:
            request = json.loads(line)
            strict_keys(request, ('id', 'action', 'name', 'args', 'policy', 'split', 'save_as', 'reuse'), 'request')
            action = request.get('action')
            if action == 'status':
                result = dict(remaining=session.remaining, confirmed=bool(session.confirm_count), committed=session.committed, closed=session.closed, invalidated=bool(session.violations))
            elif action == 'problem':
                from .subject import PASS_DEFINITION
                session._active()
                result = session.problem_info()
            elif action == 'items':
                session._active()
                split = request.get('split', 'practice')
                if split not in ('practice', 'dev', 'confirm'):
                    raise ValueError('valid splits: practice, dev; confirm is sealed')
                result = []
                for item in session.problem.items_by_split[split]:
                    row = dict(id=item.id, group=item.group, prompt=session.problem.render(item))
                    row.update({k: getattr(item, k) for k in session.problem.public_fields})
                    result.append(row)
            elif action == 'list_tools':
                result = session.tool_schemas()
            elif action == 'call':
                if not request.get('name'):
                    raise ValueError('call needs name')
                result = session.tools(request['name'], **request.get('args', {}))
                if request.get('save_as'):
                    session.store[request['save_as']] = result
                    result = {'$ref': request['save_as'], 'summary': stored_summary(json_value(result))}
            elif action == 'show':
                name = request.get('name')
                if name not in session.store:
                    raise ValueError('nothing stored under that name; stored: ' + ', '.join(sorted(map(str, session.store))))
                result = session.store[name]
            elif action == 'evaluate':
                result = session.evaluate(request.get('policy', []), request.get('split', 'dev'), reuse=request.get('reuse', False))
            elif action == 'commit':
                session.commit(request.get('policy', []))
                result = {'committed': session.committed}
            elif action == 'confirm':
                session.confirm()
                from .public_view import public_confirmation
                result = public_confirmation(finish(context))
                saved = True
            else:
                raise ValueError('unknown action; choose problem, items, list_tools, call, show, evaluate, commit, confirm or status')
            response = dict(id=request.get('id'), ok=True, result=json_value(result))
        except Exception as exc:
            response = dict(id=request.get('id') if isinstance(request, dict) else None, ok=False,
                            error=dict(type=type(exc).__name__, message=str(exc)))
        stdout.write(json.dumps(response, allow_nan=False, sort_keys=True) + '\n')
        stdout.flush()
    # EOF never invents a confirmation for an incomplete external experiment.
    if not saved and not session.violations:
        finish(context)
        print('controller did not confirm; saved an unedited not_confirmed result', file=sys.stderr)
    if hasattr(context['subject'], 'close'):
        context['subject'].close()
    return 0 if saved else 1
