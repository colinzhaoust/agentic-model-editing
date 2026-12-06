"""Optional adapter, imported only on request; next read clients.py."""
import contextlib
import io
import json
import logging
import os
import time
from .clients import normalized_openai, endpoint


class LitellmClient:
    """Use an installed optional adapter while suppressing SDK diagnostics."""
    def __init__(self, model, base_url=None, key_env='OPENAI_API_KEY'):
        try:
            import litellm
        except ImportError:
            raise ValueError('litellm provider requires the optional litellm package') from None
        self.module, self.model = litellm, model
        self.base_url, self.key_env = endpoint(base_url) if base_url else None, key_env

    def chat(self, messages, schemas, max_tokens):
        """Return a normalized reply for the supplied messages and typed tools."""
        names = {s['name'].replace('.','__'):s['name'] for s in schemas}
        tools = [dict(type='function',function=dict(name=s['name'].replace('.','__'),description=s['description'],parameters=s['input_schema'])) for s in schemas]
        wire = json.loads(json.dumps(messages))
        for message in wire:
            for call in message.get('tool_calls',[]):
                call['function']['name'] = call['function']['name'].replace('.','__')
        for attempt in range(3):
            previous = logging.root.manager.disable
            try:
                # SDK diagnostic output is not a supported credential-safe channel.
                logging.disable(logging.CRITICAL)
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    raw = self.module.completion(model=self.model,messages=wire,tools=tools,max_tokens=max_tokens,
                                                 api_base=self.base_url,api_key=os.environ.get(self.key_env),num_retries=0)
                reply = normalized_openai(raw.model_dump())
                for call in reply.tool_calls:
                    call['name'] = names.get(call['name'],call['name'])
                return reply
            except Exception as exc:
                code = getattr(exc,'status_code',0)
                if type(code) is int and (code == 429 or 500 <= code < 600) and attempt < 2:
                    time.sleep(.25*2**attempt)
                    continue
                raise RuntimeError('litellm request failed') from None
            finally:
                logging.disable(previous)
