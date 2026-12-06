"""Chat rendering, date warnings and loader compatibility without model libraries."""
import copy
from types import SimpleNamespace
import unittest
import warnings
from tests.framework_support import ROOT
from agentic_model_editing.backends.hf import HFSubject, load_model


class ChatTests(unittest.TestCase):
    def subject(self):
        subject=HFSubject.__new__(HFSubject)
        subject.chat=True;subject.system='extra';subject.reply_prefix='Answer:'
        subject.chat_template_args={'date_string':'10 Nov 2026'}
        def render(messages,tokenize,add_generation_prompt,**args):
            self.assertFalse(tokenize);self.assertTrue(add_generation_prompt)
            return 'Today Date: '+args.get('date_string','02 Dec 2026')+'\n'+str(messages)+'<assistant>'
        subject.tokenizer=SimpleNamespace(apply_chat_template=render)
        return subject

    def test_messages_system_append_prefix_and_no_mutation(self):
        subject=self.subject()
        messages=[{'role':'system','content':'original'},{'role':'user','content':'first'},
                  {'role':'assistant','content':'reply'},{'role':'user','content':'second'}]
        before=copy.deepcopy(messages)
        text=subject._prompt(messages)
        self.assertIn('original\\n\\nextra',text)
        self.assertTrue(text.endswith('<assistant>Answer:'))
        self.assertEqual(messages,before)
        self.assertIn('10 Nov 2026',text)

    def test_date_is_warning_and_effective_string_is_recorded(self):
        subject=self.subject()
        self.assertEqual(subject.date_record()['date_string'],'10 Nov 2026')
        subject.chat_template_args={}
        with warnings.catch_warnings(record=True) as emitted:
            warnings.simplefilter('always')
            record=subject.date_record()
        self.assertEqual(record['date_string'],'02 Dec 2026')
        self.assertIn('chat_template_args',str(emitted[0].message))
        self.assertIn('day to the next',record['warning'])

    def test_dtype_new_and_legacy(self):
        seen=[]
        def modern(path,dtype=None,**kwargs):pass
        def legacy(path,torch_dtype=None,**kwargs):pass
        def load(path,**kwargs):seen.append(kwargs);return object()
        for method,key in ((modern,'dtype'),(legacy,'torch_dtype')):
            module=SimpleNamespace(PreTrainedModel=SimpleNamespace(from_pretrained=method),AutoModelForCausalLM=SimpleNamespace(from_pretrained=load))
            load_model(module,'local',None,'bf16',True)
            self.assertIn(key,seen[-1]);self.assertEqual(seen[-1][key],'bf16')

    def test_dtype_kwargs_fallback_is_narrow(self):
        def base(path,**kwargs):pass
        seen=[]
        def legacy(path,**kwargs):
            seen.append(kwargs)
            if 'dtype' in kwargs:
                raise TypeError("unexpected keyword argument 'dtype'")
            return 'loaded'
        module=SimpleNamespace(PreTrainedModel=SimpleNamespace(from_pretrained=base),AutoModelForCausalLM=SimpleNamespace(from_pretrained=legacy))
        self.assertEqual(load_model(module,'local',None,'bf16',True),'loaded')
        self.assertEqual(len(seen),2)
        self.assertIn('torch_dtype',seen[-1])

    def test_doctor_json_out_and_warning_exit(self):
        import json
        from pathlib import Path
        import tempfile
        from contextlib import redirect_stdout
        import io
        from unittest.mock import patch
        from agentic_model_editing.cli import main
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'check.json'
            with patch('agentic_model_editing.doctor.doctor',return_value=[dict(name='date line',status='WARN',value='pin date')]),redirect_stdout(io.StringIO()):
                code=main(['doctor','--model','synthetic','--json','--out',str(out)])
            self.assertEqual(code,0)
            self.assertEqual(json.loads(out.read_text())['checks'][0]['status'],'WARN')
