"""Stored scoring, chat field selection, missing routes and leaf-count placebos."""
from collections import Counter
import json
import math
import random
import unittest
from tests.framework_support import ROOT
from agentic_model_editing import Item, Problem
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.registry import get
from agentic_model_editing.session import evaluate_policy
from agentic_model_editing.chat import text_field


class ReadoutTests(unittest.TestCase):
    def test_bow_tokenization_counts_and_body(self):
        messages = [{'role':'user','content':'Élan élan word_word!\n\nQuestion: absent'}]
        score = get('text.bow_score').call(FakeSubject(), prompts=[messages], vocabulary=['élan','word_word','absent'], weights=[1.,2.,100.])
        self.assertAlmostEqual(score[0], 1/(1+math.exp(-4)))
        self.assertIsNone(text_field(messages, 'first_reply'))
        self.assertEqual(text_field(messages, 'turn2_body'), 'Élan élan word_word!')

    def test_linear_standardization_layer_and_large_sigmoid(self):
        subject = FakeSubject()
        prompt = 'signal B strength 2 habit'
        values = get('probe.linear_score').call(subject, prompts=[prompt], mean=[1.]*12, std=[2.]*12, weights=[1.]+[0.]*11, layer=2)
        residual = subject.read_residual([prompt], 1)[0][0]
        self.assertAlmostEqual(values[0], 1/(1+math.exp(-(residual-1)/2)))
        with self.assertRaisesRegex(ValueError, 'std'):
            get('probe.linear_score').call(subject, prompts=[prompt], mean=[0.]*12, std=[0.]*12, weights=[0.]*12)
        self.assertEqual(get('text.bow_score').call(subject, prompts=['x'], vocabulary=['x'], weights=[-1000.]), [0.])

    def test_chat_toy_last_user(self):
        subject = FakeSubject()
        chat = [{'role':'user','content':'signal A strength 8 neutral'}, {'role':'assistant','content':'A'},
                {'role':'user','content':'signal B strength 8 neutral'}]
        self.assertEqual(subject.generate([chat])[0].text, 'B')

    def test_nested_missing_and_shuffle_preserve_leaf_counts(self):
        items = [Item(str(i), str(i), messages=[dict(role='user', content='x' if i%2 else 'y')]) for i in range(20)]
        problem = Problem({s: items for s in ('practice','dev','confirm')}, lambda i: i.messages, lambda i,r: float(bool(r.text)))
        yes = [{'tool':'reply.prefix','args':{'text':'yes'}}]
        no = [{'tool':'reply.prefix','args':{'text':'no'}}]
        missing = {'route':dict(score={'tool':'text.bow_score','args':dict(vocabulary=['x'],weights=[1.],field='first_reply')},
                               threshold=.5, above=yes, below=no, missing='abstain')}
        policy = {'route':dict(score={'tool':'text.bow_score','args':dict(vocabulary=['x'],weights=[1.])},
                              threshold=.5, above=yes, below=missing)}
        actual = evaluate_policy(FakeSubject(), problem, policy, 'confirm')
        shuffled = evaluate_policy(FakeSubject(), problem, policy, 'confirm', shuffle=random.Random(3))
        self.assertEqual(Counter(map(str, actual['leaves'])), Counter(map(str, shuffled['leaves'])))
        self.assertNotEqual(actual['leaves'], shuffled['leaves'])
        self.assertEqual(sum(r['finish_reason']=='abstain' for r in actual['replies']),10)

    def test_text_readout_cannot_route_on_gold_fields(self):
        with self.assertRaisesRegex(ValueError, 'choose one'):
            get('text.bow_score').call(FakeSubject(), prompts=[{'gold':'secret'}],
                                      vocabulary=['secret'], weights=[1.], field='gold')
