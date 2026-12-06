"""Mocked wire protocols and credential containment; next read harness/clients.py."""
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from tests.framework_support import ROOT
from agentic_model_editing.harness.clients import OpenAICompatClient, AnthropicClient, Reply, post, endpoint


class ClientTests(unittest.TestCase):
    def test_openai_wire_and_normalization(self):
        seen = []
        raw = dict(choices=[dict(message=dict(content='ok',tool_calls=[dict(id='a',function=dict(name='read__residual',arguments='{}'))]),finish_reason='tool_calls')],usage=dict(prompt_tokens=11,completion_tokens=7))
        def open_url(req,timeout):
            seen.append(req)
            return io.BytesIO(json.dumps(raw).encode())
        schemas = [dict(name='read.residual',description='Read',input_schema=dict(type='object',properties={}))]
        with patch.dict(os.environ,{'OPENAI_API_KEY':'test-credential'}), patch('urllib.request.urlopen',side_effect=open_url):
            reply = OpenAICompatClient('local','http://localhost:8123/v1').chat([dict(role='user',content='task')],schemas,9)
        payload = json.loads(seen[0].data)
        self.assertEqual(seen[0].full_url,'http://localhost:8123/v1/chat/completions')
        self.assertEqual(seen[0].get_header('Authorization'),'Bearer test-credential')
        self.assertEqual(payload['tools'][0]['function']['name'],'read__residual')
        self.assertEqual(payload['max_tokens'],9)
        self.assertEqual(reply.tool_calls[0]['name'],'read.residual')
        self.assertEqual(reply.usage,dict(input_tokens=11,output_tokens=7))

    def test_anthropic_wire_roundtrip(self):
        messages = [dict(role='system',content='system'),dict(role='user',content='task'),
                    dict(role='assistant',content='read',tool_calls=[dict(id='a',function=dict(name='text.fit_bow',arguments='{}'))]),
                    dict(role='tool',tool_call_id='a',content='{}')]
        raw = dict(content=[dict(type='text',text='done'),dict(type='tool_use',id='b',name='text__fit_bow',input={})],
                   usage=dict(input_tokens=5,output_tokens=3),stop_reason='tool_use')
        schemas = [dict(name='text.fit_bow',description='fit',input_schema=dict(type='object',properties={}))]
        with patch('agentic_model_editing.harness.clients.post',return_value=raw) as send:
            reply = AnthropicClient('model').chat(messages,schemas,12)
        url,payload,headers = send.call_args.args
        self.assertEqual(url,'https://api.anthropic.com/v1/messages')
        self.assertEqual(payload['system'],'system')
        self.assertEqual(payload['messages'][-1]['content'][0]['type'],'tool_result')
        self.assertEqual(payload['tools'][0]['name'],'text__fit_bow')
        self.assertEqual(reply.tool_calls[0]['name'],'text.fit_bow')
        self.assertEqual(reply.usage['input_tokens'],5)

    def test_only_retry_429_and_5xx_bounded(self):
        for code,count in [(429,3),(500,3),(503,3),(400,1),(401,1),(403,1)]:
            def fail(*args,**kwargs):
                raise HTTPError('https://example.invalid',code,'sensitive-body',{},io.BytesIO(b'sensitive-body'))
            with patch('urllib.request.urlopen',side_effect=fail) as send, patch('time.sleep') as sleep:
                with self.assertRaisesRegex(RuntimeError,'provider HTTP error') as exc:
                    post('https://example.invalid',{}, {})
                self.assertEqual(send.call_count,count)
                self.assertEqual(sleep.call_count,count-1)
                self.assertNotIn('sensitive-body',str(exc.exception))
        with patch('urllib.request.urlopen',side_effect=URLError('private')), patch('time.sleep') as sleep:
            with self.assertRaisesRegex(RuntimeError,'provider request failed'):
                post('https://example.invalid',{}, {})
            sleep.assert_not_called()

    def test_secret_scan_every_written_file_and_output(self):
        from agentic_model_editing.cli import main
        secret = 'fake-'+'credential-for-containment-7931'
        raw = dict(choices=[dict(message=dict(content=secret,tool_calls=[dict(id='a',function=dict(name='reply__prefix',arguments=json.dumps(dict(text=secret))))]),finish_reason='tool_calls')],usage=dict(prompt_tokens=5,completion_tokens=2))
        output,errors = io.StringIO(),io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{'CUSTOM_LLM_SECRET':secret}), \
             patch('agentic_model_editing.harness.clients.post',return_value=raw), contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            self.assertEqual(main(['agent','run','--provider','openai','--llm','local','--max-tokens','1',
                                  '--api-key-env','CUSTOM_LLM_SECRET','--out',tmp]),0)
            for path in Path(tmp).rglob('*'):
                if path.is_file():
                    self.assertNotIn(secret,path.read_text(),path.name)
            self.assertNotIn(secret,output.getvalue()+errors.getvalue())
            self.assertIn('[redacted]',(Path(tmp)/'traj.jsonl').read_text())

    def test_endpoint_credentials_refused_without_echo(self):
        with self.assertRaisesRegex(ValueError,'without credentials') as exc:
            endpoint('https://secret:password@example.invalid/v1')
        self.assertNotIn('password',str(exc.exception))

    def test_provider_failure_is_recorded_and_replays(self):
        from agentic_model_editing.cli import main
        output = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(output):
            with patch('agentic_model_editing.harness.clients.post',side_effect=RuntimeError('transport error')):
                self.assertEqual(main(['agent','run','--provider','openai','--llm','local',
                                      '--max-tokens','100','--out',tmp]),1)
            self.assertEqual(json.loads((Path(tmp)/'result.json').read_text())['status'],'not_confirmed')
            for mode in ([],['--fake-model']):
                self.assertEqual(main(['agent','replay',tmp,*mode]),0)

    def test_litellm_is_optional_and_uses_normalized_protocol(self):
        import sys
        import types
        from agentic_model_editing.harness.clients_litellm import LitellmClient
        raw = dict(choices=[dict(message=dict(content='done'),finish_reason='stop')],usage=dict(prompt_tokens=2,completion_tokens=1))
        fake = types.SimpleNamespace(completion=lambda **kwargs:types.SimpleNamespace(model_dump=lambda:raw))
        with patch.dict(sys.modules,{'litellm':fake}):
            reply = LitellmClient('local').chat([dict(role='user',content='task')],[],10)
        self.assertEqual(reply.text,'done')
        self.assertEqual(reply.usage['output_tokens'],1)
