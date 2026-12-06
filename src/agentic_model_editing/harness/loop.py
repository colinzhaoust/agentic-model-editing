"""A linear query, one-tool, observation loop; next read cli.py for run binding."""
from dataclasses import asdict
import json
import time
from .caps import Tracker
from .clients import safe_calls
from .protocol import schemas, execute
from .trajectory import digest


def run_agent(session, client, *, task_prompts, caps, price, log,
              confirm_on_cap=False, output=print, clock=time.monotonic):
    """Run one linear conversation; no subject access and no implicit confirmation.

    The caller writes a header before entering and a final record after return.
    Usage limits are checked between calls; an individual response can overshoot.
    Extra calls get error observations, so only one tool executes in a turn.
    """
    redact = log.redact
    tracker = Tracker(caps,price,clock)
    messages = [dict(role=role,content=text) for role,text in zip(('system','user'),task_prompts)]
    tools = schemas(session)
    reason = 'model_stop'
    while not session.closed:
        cap = tracker.hit()
        if cap:
            reason = 'cap:'+cap
            if confirm_on_cap:
                for name,args in [('commit',{'policy':[]}),('confirm',{})]:
                    call = dict(id='cap-'+name,name=name,args=args)
                    result = execute(session,call,redact)
                    log.tool(session,call,result,source='cap')
            break
        try:
            reply = client.chat(messages,tools,tracker.output_limit())
            reply.text = redact(reply.text)
            reply.tool_calls = safe_calls(redact(reply.tool_calls))
            # Discard arbitrary provider metadata: usage is numeric accounting only.
            usage = {key:reply.usage[key] for key in ('input_tokens','output_tokens','cost') if key in reply.usage}
            import math
            if any(type(v) not in (int,float) or not math.isfinite(v) or v < 0 for v in usage.values()):
                raise ValueError('invalid provider usage')
            reply.usage = usage
            cost, source = tracker.add(usage)
        except Exception:
            reason = 'provider_error'
            log.write('error',message='model request or reply failed')
            break
        log.write(
            'model', reply=asdict(reply), usage=reply.usage,
            cost=cost, cost_source=source,
            request_sha256=digest(messages),
            turn_started_seconds=tracker.elapsed,
        )
        calls = reply.tool_calls
        if not calls:
            reason = 'model_stop'
            output(f'turn {tracker.steps}: model stopped | passes left {session.remaining} | tokens {tracker.input+tracker.output}')
            break
        assistant_calls = []
        for index,call in enumerate(calls):
            if not isinstance(call,dict):
                call = {'name':'invalid','args':call}
                calls[index] = call
            call.setdefault('id',str(tracker.steps)+'-'+str(index))
            call.setdefault('name','invalid')
            args = call.get('args',{})
            # The next provider request must remain valid even after broken JSON.
            try:
                parsed = json.loads(args) if isinstance(args,str) else args
            except ValueError:
                parsed = {'invalid_arguments':str(args)}
            assistant_calls.append(dict(
                id=call['id'], type='function',
                function=dict(name=call['name'], arguments=json.dumps(parsed)),
            ))
        messages.append(dict(role='assistant',content=reply.text,tool_calls=assistant_calls))
        format_error = len(calls) != 1 or reply.stop_reason in ('length','max_tokens')
        for index,call in enumerate(calls):
            executed = index == 0 and reply.stop_reason not in ('length','max_tokens')
            if executed:
                result = execute(session,call,redact)
                format_error |= (
                    isinstance(result,dict) and result.get('error',{}).get('type')
                    in ('ValueError','TypeError','JSONDecodeError','FormatError')
                )
            else:
                message = 'reply truncated; retry shorter arguments' if index == 0 else 'one tool per turn; repeat this call'
                result = {'error':{'type':'FormatError','message':message}}
            log.tool(session,call,result,executed=executed)
            content = json.dumps(result,sort_keys=True,allow_nan=False)
            if len(content) > 12000:
                content = content[:5000]+'\n[tool output elided; full result in trajectory]\n'+content[-5000:]
            messages.append(dict(role='tool',tool_call_id=call['id'],content=content))
        tracker.errors = tracker.errors+1 if format_error else 0
        first = calls[0]
        cost_text = 'unknown' if tracker.unknown_cost else '$'+format(tracker.dollars,'.6f')
        short_args = json.dumps(first.get('args',{}),sort_keys=True)[:100]
        output(redact(
            f"turn {tracker.steps}: {first['name']} {short_args}"
            f" | passes left {session.remaining}"
            f" | tokens {tracker.input+tracker.output} | cost {cost_text}"
        ))
    if session.closed and not reason.startswith('cap:'):
        reason = 'confirmed'
    return dict(
        reason=reason, steps=tracker.steps,
        input_tokens=tracker.input, output_tokens=tracker.output,
        dollars=None if tracker.unknown_cost else tracker.dollars,
        confirmed=bool(session.confirm_count),
        elapsed_seconds=tracker.clock()-tracker.started,
    )
