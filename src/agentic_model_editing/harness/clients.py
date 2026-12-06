"""Small urllib wire clients; next read loop.py for their normalized reply contract."""
from dataclasses import dataclass, field
import json
import os
import time
from urllib import request, error, parse


@dataclass
class Reply:
    """Provider-neutral text, calls, usage and termination reason."""
    text: str = ''
    tool_calls: list = field(default_factory=list)
    usage: dict = field(default_factory=dict)
    stop_reason: str = 'stop'


def safe_calls(calls):
    """Represent malformed arguments as replayable error calls, never non-JSON events."""
    if not isinstance(calls, list):
        calls = [dict(name='invalid',args='invalid tool-call list')]
    result = []
    for call in calls:
        call = dict(call) if isinstance(call,dict) else dict(name='invalid',args='invalid tool call')
        if not isinstance(call.get('name'),str):
            call['name'] = 'invalid'
        if not isinstance(call.get('id',''),str):
            call.pop('id',None)
        try:
            json.dumps(call.get('args',{}),allow_nan=False)
        except (TypeError,ValueError):
            call['args'] = 'invalid non-JSON arguments'
        result.append({k:v for k,v in call.items() if k in ('id','name','args')})
    return result


class Redactor:
    """Remove credential values before they reach any tool, output or file."""
    def __init__(self, key_env=None):
        names = {'OPENAI_API_KEY','ANTHROPIC_API_KEY',key_env}
        names.update(k for k in os.environ if 'API_KEY' in k or k.endswith('_TOKEN'))
        self.secrets = sorted({os.environ[k] for k in names if k and os.environ.get(k)}, key=len, reverse=True)

    def __call__(self, value):
        if isinstance(value, str):
            for secret in self.secrets:
                value = value.replace(secret, '[redacted]')
            return value
        if isinstance(value, dict):
            return {self(k): self(v) for k,v in value.items()}
        if isinstance(value, (list,tuple)):
            return [self(v) for v in value]
        return value


def endpoint(base_url):
    """Validate an endpoint without ever echoing embedded credentials."""
    parts = parse.urlsplit(base_url)
    if parts.scheme not in ('http','https') or not parts.hostname or parts.username or parts.password or parts.query or parts.fragment:
        raise ValueError('base URL must be HTTP(S), without credentials, query or fragment')
    return base_url.rstrip('/')


def post(url, payload, headers, attempts=3, timeout=60):
    """Retry only 429 and 5xx, never expose HTTP response bodies or credentials."""
    data = json.dumps(payload, allow_nan=False).encode()
    for attempt in range(attempts):
        req = request.Request(url, data=data, headers=dict(headers, **{'Content-Type':'application/json'}))
        try:
            with request.urlopen(req, timeout=timeout) as response:
                return json.loads(response.read())
        except error.HTTPError as exc:
            code = exc.code
            exc.close()
            if (code == 429 or 500 <= code < 600) and attempt+1 < attempts:
                time.sleep(.25 * 2**attempt)
                continue
            raise RuntimeError('provider HTTP error ' + str(code)) from None
        except Exception:
            raise RuntimeError('provider request failed') from None


def normalized_openai(raw):
    """Translate chat-completions JSON to the shared reply shape."""
    choice = raw['choices'][0]
    msg = choice['message']
    calls = [dict(id=c.get('id',str(i)), name=c['function']['name'], args=c['function'].get('arguments','{}'))
             for i,c in enumerate(msg.get('tool_calls') or [])]
    usage = raw.get('usage', {})
    return Reply(msg.get('content') or '', calls,
                 dict(input_tokens=usage.get('prompt_tokens',0), output_tokens=usage.get('completion_tokens',0),
                      **({'cost':usage['cost']} if usage.get('cost') is not None else {})),
                 choice.get('finish_reason','stop'))


class OpenAICompatClient:
    """Use the chat-completions wire protocol with an environment-only key."""
    def __init__(self, model, base_url='https://api.openai.com/v1', key_env='OPENAI_API_KEY'):
        self.model, self.base_url, self.key_env = model, endpoint(base_url), key_env

    def chat(self, messages, schemas, max_tokens):
        """Return a normalized reply for the supplied messages and typed tools."""
        key = os.environ.get(self.key_env)
        headers = {'Authorization':'Bearer ' + key} if key else {}
        tools = [dict(type='function',function=dict(name=s['name'],description=s['description'],parameters=s['input_schema'])) for s in schemas]
        # Native APIs disallow dots in function names. Encode reversibly on the wire only.
        names = {s['name'].replace('.', '__'):s['name'] for s in schemas}
        tools = [dict(t, function=dict(t['function'],name=t['function']['name'].replace('.','__'))) for t in tools]
        wire = json.loads(json.dumps(messages))
        for message in wire:
            for call in message.get('tool_calls',[]):
                call['function']['name'] = call['function']['name'].replace('.','__')
        raw = post(self.base_url+'/chat/completions', dict(model=self.model,messages=wire,tools=tools,
                   tool_choice='auto',max_tokens=max_tokens),headers)
        reply = normalized_openai(raw)
        for call in reply.tool_calls:
            call['name'] = names.get(call['name'],call['name'])
        return reply


class AnthropicClient:
    """Translate the linear conversation into Messages tool blocks."""
    def __init__(self, model, base_url='https://api.anthropic.com/v1', key_env='ANTHROPIC_API_KEY'):
        self.model, self.base_url, self.key_env = model, endpoint(base_url), key_env

    def chat(self, messages, schemas, max_tokens):
        """Return a normalized reply for the supplied messages and typed tools."""
        wire = []
        for msg in messages[1:]:
            role = 'user' if msg['role']=='tool' else msg['role']
            if msg['role']=='tool':
                blocks = [dict(type='tool_result',tool_use_id=msg['tool_call_id'],content=msg['content'])]
            else:
                blocks = [dict(type='text',text=msg['content'])] if msg.get('content') else []
                blocks += [dict(type='tool_use',id=c['id'],name=c['function']['name'].replace('.','__'),
                                input=json.loads(c['function']['arguments'])) for c in msg.get('tool_calls',[])]
            if wire and wire[-1]['role']==role:
                wire[-1]['content'].extend(blocks)
            else:
                wire.append(dict(role=role,content=blocks))
        names = {s['name'].replace('.','__'):s['name'] for s in schemas}
        tools = [dict(s,name=s['name'].replace('.','__')) for s in schemas]
        raw = post(self.base_url+'/messages', dict(model=self.model,system=messages[0]['content'],messages=wire,
                   tools=tools,max_tokens=max_tokens), {'x-api-key':os.environ.get(self.key_env,''),'anthropic-version':'2023-06-01'})
        calls = [dict(id=b['id'],name=names.get(b['name'],b['name']),args=b['input']) for b in raw['content'] if b['type']=='tool_use']
        text = ''.join(b['text'] for b in raw['content'] if b['type']=='text')
        usage = raw.get('usage',{})
        usage['input_tokens'] = sum(usage.get(k,0) for k in ('input_tokens','cache_read_input_tokens','cache_creation_input_tokens'))
        return Reply(text,calls,usage,raw.get('stop_reason','stop'))


class ScriptedClient:
    """Supply fixed calls or complete replies without credentials or network."""
    model, base_url = 'scripted', ''

    def __init__(self, replies):
        self.replies = iter(replies)

    def chat(self, messages, schemas, max_tokens):
        """Return a normalized reply for the supplied messages and typed tools."""
        value = next(self.replies, None)
        if value is None:
            return Reply()
        if 'name' in value:
            return Reply(tool_calls=[dict(value,id=value.get('id',str(len(messages))))])
        return Reply(**value)
