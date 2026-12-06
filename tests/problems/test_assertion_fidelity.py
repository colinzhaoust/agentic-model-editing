"""Branch fixtures against the supplied frozen helpers; next read test_manifests_graders.py."""
import re
import unittest
from agentic_model_editing import Item, Reply
from agentic_model_editing.registry import get
from agentic_model_editing.graders import assertions as port
from examples.replay_stored_run import reference_grader as reference


class FidelityTests(unittest.TestCase):
    def test_negation_branches_and_position(self):
        fixtures = [('Amber', [False]), ('Blue', []), ('Amber Amber', [False, False]),
                    ('Amber but not Amber', [False, True]), ('no Amber', [False]),
                    ('false Amber', [False]), ('Amber is not stated', [False]),
                    ('not only Amber', [True]), ('Amber is never stated', [False]),
                    ('isn’t Amber', [False]), ("isn't Amber", [True]),
                    ('Amber wrong', [True]), ('incorrect Amber', [True]),
                    ('Amber is not correct', [True]), ('Amber is not right', [True]),
                    ('Amber is not incorrect', [True])]
        fixtures += [(word+' Amber', [True]) for word in ('not','never','no longer','neither','nor')]
        for text, expected in fixtures:
            for module in (port, reference):
                with self.subTest(text=text, module=module.__name__):
                    self.assertEqual(module.negated_mentions(text, 'Amber'), expected)
        for module in (port, reference):
            self.assertEqual(module.negated_mentions('not Amber Blue', ['Amber','Amber Blue','Blue']), [True,True,True])
            self.assertEqual(module.negated_mentions('not A', ['A']), [])
            self.assertEqual(module.negated_mentions('not A', ['A'], 1), [True])
            self.assertEqual(module.negated_mentions('not Amber, Amber', ['Amber'], split=re.compile('ZZZ')), [True,True])

    def test_clauses_default_custom_and_empty(self):
        for module in (port, reference):
            self.assertEqual(module.clauses(' A.B!C?D;E,F\rG\nH but I '),list('ABCDEFGHI'))
            self.assertEqual(module.clauses(' \n;!?but '), [])
            self.assertEqual(module.clauses('butter BUT Amber'),['butter','Amber'])
            self.assertEqual(module.clauses('a| b; c', re.compile(r'\|')), ['a','b; c'])

    def test_normalize_alias_match_every_exit(self):
        for module in (port, reference):
            self.assertEqual(module.normalize('  CAFÉ---A_B\tC '), 'café a_b c')
            for text, aliases, minimum, expected in [
                (None,['Amber'],3,False), ('',[],3,False), ('Amber',[],3,False),
                ('A',['A'],3,False), ('A',['A'],1,True), ('Amber',['Blue','Amber'],3,True),
                ('Amber',['Blue'],3,False), ('Ambers',['Amber'],3,False),
                ('xAmber',['Amber'],3,False), ('Café',['Cafe'],3,False),
                ('U S region',['U.S. region'],3,True)]:
                self.assertEqual(module.alias_match(text,aliases,minimum),expected)

    def test_visible_and_final_span(self):
        fixtures = [(None,''), ('plain','plain'), ('before<think>unfinished','before'),
                    ('<think>private</think>visible','visible'),
                    ('x</think>a</think>b','b'), ('<THINK>x</THINK>y','<THINK>x</THINK>y')]
        for module in (port, reference):
            for text, expected in fixtures:
                self.assertEqual(module.answer_part(text),expected)
            for text, expected in [('',('',False)), ('plain',('plain',False)),
                ('inline Answer: Amber\nBlue',(' Amber\nBlue',True)),
                ('Answer: Blue ANSWER : Amber',(' Amber',True)), ('Answer:',('',True)),
                ('**Answer:** Amber',('** Amber',True))]:
                self.assertEqual(module.final_span(text),expected)

    def test_v32_periods_folding_and_refusals(self):
        fixtures = [
            ('Waupaca', 'Answer: Waupaca County does not have a capital city.',1),
            ('Meghan Trainor', "… Answer: The producer of Meghan Trainor's album *Title* is not explicitly stated in the provided context.",1),
            ('Amber', 'Answer: Amber is wrong.',0), ('Amber','Answer: not Amber.',0),
            ('Amber','<think>Amber',0), ('Amber','Answer: Amber\nBlue',0),
            ('Amber','unmarked Amber',1), ('Amber','Answer: Blue\nAnswer: Amber',1),
            ('Café','Answer: Cafe',1), ('J. J. Alpha','J. J. Alpha.',1),
            ('U.S. region','U S region.',1), ('St. Louis','St. Louis.',1),
            ('St. Louis','St. Louis is wrong.',0), ('Alpha Beta','Alpha. Beta.',0),
            ('Amber','not Blue but Amber',1), ('Amber','Answer:',0)]
        for alias,text,expected in fixtures:
            item=Item('item','group',{'credited_aliases':[alias],'not_assert':'Blue'})
            for finish in ('eos','length'):
                want=expected if finish=='eos' else 0
                self.assertEqual(get('answer_line_alias').call(item,Reply(text,finish)),want,text)
                ref=reference.popqa_verdict_v3('popqa',{'aliases':[alias],'y_w':'Blue'},text,finish)
                self.assertEqual(ref['ok_v3'],bool(want),text)
                self.assertEqual(port._negated_mentions_v32(text,[alias]),reference._negated_mentions_v32(text,[alias]))
        self.assertEqual(port._AliasSplit('Short.Name',30).split('Short.Name. Else'),['Short','Name',' Else'])
        self.assertEqual(port._AliasSplit('Missing.Name',3).split('Other.Name'),['Other','Name'])
        self.assertEqual(port._negated_mentions_v32('Café', 'Cafe'), [False])

    def test_parity_diagnostics_explain_both_sides(self):
        import tempfile
        from pathlib import Path
        from tests.examples.stored_fixture import stored_run
        from examples.replay_stored_run.grader_parity import parity
        with tempfile.TemporaryDirectory() as directory:
            stored_run(directory,True)
            result=parity(Path(directory)/'items.jsonl',Path(directory)/'replies_confirmation.jsonl')
        self.assertEqual(result['model_name'],'unknown')
        self.assertIn('model_revision',result)
        difference=result['unedited']['differences'][0]
        for side in ('port','reference'):
            self.assertTrue(difference[side]['aliases'])
            self.assertIn('clauses',difference[side]['aliases'][0])
            self.assertIn('rule',difference[side]['aliases'][0])

    def test_diagnostics_name_the_negation_cue(self):
        for text,rule,cue in [('not Amber','prefix negation','not'),
                              ('Amber is wrong','clause-wide negation','wrong'),
                              ('Amber is not stated','unnegated mention',None)]:
            for module in (port,reference):
                detail=module.mention_details(text,'Amber',3)[0]
                self.assertEqual((detail['rule'],detail['cue']),(rule,cue))
