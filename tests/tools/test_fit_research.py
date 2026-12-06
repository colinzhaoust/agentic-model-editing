"""The research fit recipes, pinned on small data to values the research code gives; next read tools/fit_math.py.

Every expected number below was produced by the research grid's own functions on the same inputs (list
arithmetic), so a drift of the port shows as a failed pin. The default recipe is pinned to the 0.7.1 numbers.
"""
import importlib.util
import json
import math
import os
import unittest
from unittest.mock import patch
from agentic_model_editing import Session, PassMeter
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.registry import get
from agentic_model_editing.tools import fit_math, fitting
from tests.tools import four_case_fixture as fixture

GROUPS = ['n1','n1','n2','n3','n4','n5','n6','p1','p2','p2','p3','p4','p5','m1','m1','m2','m2','m2']
LABELS = [0,0,0,0,0,0,0,1,1,1,1,1,1,0,1,1,0,1]
ROWS = [[1.,.2],[.8,-.1],[-.9,.4],[-1.1,-.3],[.3,1.],[-.2,-1.2],[1.4,.1],[-.6,.5]]
Y = [1,1,0,0,1,0,1,0]
SCORES, CLASSES = [.1,.2,.2,.35,.4,.4,.6,.7,.8,.9], [0,0,1,0,0,1,1,0,1,1]
RESEARCH = dict(iterations=3000, tolerance=1e-10, start='log_odds')


def lists_only():
    """Take the list path, as on a machine without numpy (and keep this tier free of optional imports)."""
    return patch.object(fit_math, 'numpy_or_none', lambda: None)


def assignment(tests, count):
    out = [None]*count
    for fold, test in enumerate(tests):
        for i in test:
            out[i] = fold
    return out


class FitMathTests(unittest.TestCase):
    def close(self, found, expected):
        self.assertEqual(len(found), len(expected))
        for a, b in zip(found, expected):
            self.assertAlmostEqual(a, b, places=11)

    def test_fold_membership_for_fixed_seeds(self):
        n = len(GROUPS)
        self.assertEqual(assignment(fit_math.strata_folds(GROUPS, LABELS, 5, 0), n), [3,3,2,1,0,0,4,1,3,3,4,0,2,2,2,1,1,1])
        self.assertEqual(assignment(fit_math.strata_folds(GROUPS, LABELS, 5, 7), n), [1,1,4,0,3,0,2,0,3,3,1,2,4,2,2,1,1,1])
        self.assertEqual(assignment(fit_math.strata_folds(GROUPS, LABELS, 5, 0, pure=True), n), [3,3,2,1,0,0,4,0,2,2,3,4,1,1,1,0,0,0])
        self.assertEqual(assignment(fit_math.strata_folds(GROUPS, LABELS, 5, 7, pure=True), n), [1,1,4,0,3,0,2,4,2,2,0,1,3,1,1,0,0,0])
        self.assertEqual(assignment(fit_math.size_balanced_folds(GROUPS, 5), n), [2,2,4,4,1,2,3,4,3,3,0,1,2,1,1,0,0,0])

    def test_a_class_carried_by_one_fold_is_spread_and_scarce_pure_groups_are_refused(self):
        # The deal puts the only negative-only group and the mixed group in fold 0; the last carrier moves to fold 1.
        groups, labels = ['n','p1','p2','m','m','p1'], [0,1,1,0,1,1]
        for seed in (0, 7):
            self.assertEqual(fit_math.strata_folds(groups, labels, 3, seed), [[3,4],[0,1,5],[2]])
        with self.assertRaisesRegex(ValueError, 'negative-only and 3 positive-only'):
            fit_math.strata_folds(groups, labels, 3, 0, pure=True)
        with self.assertRaisesRegex(ValueError, 'both classes'):
            fit_math.usable_folds(['a','b'], [0,1], fit_math.size_balanced_folds(['a','b'], 5))

    def test_fitted_threshold_is_the_lowest_observed_score_under_at_or_above(self):
        cut = fit_math.lowest_threshold(SCORES, CLASSES)
        self.assertEqual(cut, .4)
        self.assertIn(cut, SCORES)
        self.assertEqual(fit_math.balanced_accuracy(SCORES, CLASSES, cut), .7)
        self.assertEqual(fit_math.midpoint_threshold(SCORES, CLASSES), .375)
        # The short recipe's rule is another one: a strict cut between two scores.
        self.assertEqual(fitting.threshold(SCORES, CLASSES), (.375, .7))
        self.assertEqual(fit_math.lowest_threshold([.2,.9], [1,0]), .2)        # nothing better than calling all positive

    def test_auroc_shares_ties_and_layers_tie_exactly(self):
        self.assertEqual(fit_math.auroc(SCORES, CLASSES), .76)
        self.assertEqual(fit_math.auroc([.5,.5,.5,.9], [0,1,0,1]), .75)
        self.assertEqual(fit_math.auroc([.2,.1,.8,.9,.7], [0,0,1,1,1]), 1.)
        with self.assertRaises(ValueError):
            fit_math.auroc([.1,.2], [1,1])

    def test_log_odds_start_tolerance_stop_and_fixed_steps(self):
        mean, std = fit_math.scale_of(ROWS)
        x = fit_math.scaled(ROWS, mean, std)
        found = fit_math.descend(x, Y, solver='python', **RESEARCH)
        self.assertEqual((found['iterations'], found['converged'], found['solver']), (86, True, 'python'))
        self.assertLessEqual(found['gradient_max'], 1e-10)
        self.close(found['weights'], [1.354464870484097, 0.4772958441754404])
        self.assertAlmostEqual(found['bias'], -0.00887967542891181, places=11)
        skewed = [1,0,0,0,1,0,0,0]
        one = fit_math.descend(x, skewed, solver='python', iterations=1, start='log_odds')
        self.assertAlmostEqual(one['bias'], math.log(2/6), places=11)          # the prior: no slope at the start
        self.close(one['weights'], [0.1848275294245542, 0.24680702093691814])
        self.assertNotAlmostEqual(fit_math.descend(x, skewed, solver='python', iterations=1)['bias'], math.log(2/6), places=2)
        full = fit_math.descend(x, skewed, solver='python', **RESEARCH)
        self.assertEqual((full['iterations'], full['converged']), (134, True))
        self.close(full['weights'] + [full['bias']], [0.5325623036387781, 0.8076069839009453, -1.3388084215112062])
        fixed = fit_math.descend(x, Y, solver='python', iterations=150)       # no tolerance: every step is taken
        self.assertEqual((fixed['iterations'], fixed['converged']), (150, False))

    def test_default_train_keeps_its_numbers_and_options_reach_the_research_solver(self):
        model = fitting.train(ROWS, Y)
        self.assertEqual(set(model), {'weights', 'bias', 'mean', 'std'})
        # Python 3.12 sums floats with compensation, so the last digit can differ from 3.9: compare to 11 places.
        self.close(model['weights'] + [model['bias']], [1.3544648704674163, 0.4772958442386767, -0.008879675934564124])
        researched = fitting.train(ROWS, Y, **RESEARCH)
        self.assertEqual((researched['iterations'], researched['solver']), (86, 'python'))
        self.close(researched['weights'], [1.354464870484097, 0.4772958441754404])
        self.assertEqual(researched['std'], model['std'])

    def test_sample_scaling_divides_by_n_minus_one_and_floors(self):
        self.close(fit_math.scale_of(ROWS)[1], [0.869536514471934, 0.6077622890571609])
        self.close(fit_math.scale_of(ROWS, sample=True)[1], [0.9295736349838795, 0.6497252166438187])
        self.assertEqual(fit_math.scale_of([[1., 2.], [1., 3.]], sample=True)[1][0], 1e-6)
        self.assertEqual(fit_math.scale_of([[1., 2.], [1., 3.]])[1][0], 1.)

    @unittest.skipUnless(os.environ.get('AME_TEST_TIER') != 'stdlib' and importlib.util.find_spec('numpy') is not None,
                         'numpy path: not in the standard-library tier, and only where numpy is installed')
    def test_numpy_path_agrees_with_the_list_path(self):
        import numpy
        mean, std = fit_math.scale_of(ROWS)
        array_mean, array_std = fit_math.scale_of(numpy.array(ROWS))
        self.close(array_mean.tolist() + array_std.tolist(), mean + std)
        x = fit_math.scaled(ROWS, mean, std)
        lists, arrays = (fit_math.descend(x, Y, solver=solver, **RESEARCH) for solver in ('python', 'numpy'))
        self.assertEqual((arrays['solver'], arrays['iterations']), ('numpy', lists['iterations']))
        self.close(arrays['weights'] + [arrays['bias']], lists['weights'] + [lists['bias']])
        session = Session(fixture.Layered(meter=PassMeter(5)), fixture.problem(), seed=7)
        fast = session.tools('probe.fit_logistic', field='keep_given_passage', layers='all', recipe='research')
        with lists_only():
            slow = session.tools('probe.fit_logistic', field='keep_given_passage', layers='all', recipe='research')
        self.assertEqual((fast['provenance']['solver'], slow['provenance']['solver']), ('numpy', 'python'))
        self.assertEqual((fast['layer'], fast['fold_ids']), (slow['layer'], slow['fold_ids']))
        self.close(fast['weights'] + [fast['bias'], fast['threshold']], slow['weights'] + [slow['bias'], slow['threshold']])

    @unittest.skipUnless(os.environ.get('AME_TEST_TIER') != 'stdlib' and importlib.util.find_spec('numpy') is not None,
                         'numpy path: not in the standard-library tier, and only where numpy is installed')
    def test_float32_store_reaches_numpy_as_the_same_numbers(self):
        import numpy
        from agentic_model_editing.subject import LayerReads, ToolSubject
        class Single(fixture.Layered):
            """Stores float32, as the Hugging Face backend does."""
            def read_hidden_states(self, prompts, layers):
                exact = super().read_hidden_states(prompts, layers)
                reads = LayerReads(layers, len(prompts), self.d_model, 'f')
                for layer in layers:
                    for index, row in enumerate(exact.rows(layer)):
                        reads.put(layer, index, row)
                return reads
        session = Session(Single(meter=PassMeter(5)), fixture.problem(), seed=7)
        subject = ToolSubject(session._subject, session.items('practice'), 7)
        items, _ = fitting.practice_rows(subject, 'keep_given_passage')
        matrix = fitting.read_layers(subject, items, [1, 4])
        for layer in (1, 4):
            array, lists = matrix(layer, numpy), matrix(layer)
            self.assertEqual((array.dtype, array.shape), (numpy.float64, (16, 3)))
            self.assertEqual(array.tolist(), lists)
            self.assertEqual(lists, [[float(numpy.float32(v)) for v in row] for row in session._subject.read_hidden_state([i['prompt'] for i in items], layer)])
        self.assertEqual(session.passes_used, 3)


class ResearchToolTests(unittest.TestCase):
    def setUp(self):
        patcher = lists_only()
        patcher.start()
        self.addCleanup(patcher.stop)
        self.session = Session(fixture.Layered(meter=PassMeter(25)), fixture.problem(), seed=7)

    def close(self, found, expected):
        self.assertEqual(len(found), len(expected))
        for a, b in zip(found, expected):
            self.assertAlmostEqual(a, b, places=9)

    def test_targets_name_their_training_rows(self):
        fit = self.session.tools('text.fit_bow', field='keep_given_passage', recipe='research')
        self.assertEqual((fit['training_cases'], fit['provenance']['rows'], fit['provenance']['positives']), (['C2','C3'], 16, 8))
        fit = self.session.tools('text.fit_bow', field='hypothetical', recipe='research')
        self.assertEqual((fit['training_cases'], fit['provenance']['rows'], fit['provenance']['positives']), (['C1','C2','C3','C4'], 32, 7))
        # The targets of 0.7.1 keep their rows: agents of earlier sessions were told these.
        self.assertEqual(self.session.tools('text.fit_bow', field='keep', folds=2)['training_cases'], ['C1','C2','C3'])
        self.assertEqual(self.session.tools('text.fit_bow', field='frame', folds=2)['training_cases'], ['C2','C3','C4'])
        described = self.session.problem_info()['readout_targets']
        self.assertEqual(described['keep'], 'C1/C3 positive, C2 negative; omit C4')
        self.assertEqual(described['keep_given_passage'], 'C3 positive, C2 negative; omit C1 and C4')
        self.assertEqual(described['hypothetical'], 'C4 positive, C1/C2/C3 negative')

    def test_all_layers_from_one_pass_tie_to_the_lower_layer(self):
        fit = self.session.tools('probe.fit_logistic', field='keep_given_passage', layers='all', recipe='research', direction_layers=[1])
        self.assertEqual(self.session.passes_used, 1)
        self.assertEqual(self.session._subject.meter.receipts[-1], dict(pass_number=1, purpose='read_hidden_states', batch_size=16))
        self.assertEqual(fit['layer_table'], [dict(layer=1, oof_auroc=.46875), dict(layer=2, oof_auroc=1.), dict(layer=3, oof_auroc=1.),
                                              dict(layer=4, oof_auroc=.890625)])
        self.assertEqual(fit['layer'], 2)                                      # layers 2 and 3 tie exactly
        self.assertEqual(fit['fold_ids'], [1,4,0,3,0,2,1,3,1,2,0,4,3,3,2,2])
        self.close(fit['weights'], [1.946746931556298, 0.06240451465694882, 0.])
        self.close([fit['bias'], fit['threshold']], [0.014879101336684714, 0.6067226888774674])
        self.close(fit['mean'] + fit['std'], [-0.012499999999999983, 0.026785714285714288, 1., 0.9143816216438299, 0.27764842509761095, 1.])
        note = fit['provenance']
        self.assertEqual((note['solver'], note['iterations_run'], note['converged'], note['fold_rule'], note['fold_seed'], note['intercept_start']),
                         ('python', 104, True, 'strata', 7, 'log_odds'))
        vector = fit['directions']['1']
        norm = math.sqrt(sum(v*v for v in vector))
        self.close([v/norm for v in vector], [0.9899494936611665, -0.14142135623730945, 0.])

    def test_no_activation_enters_the_result_or_the_trajectory(self):
        fit = self.session.tools('probe.fit_logistic', field='keep_given_passage', layers='all', recipe='research', direction_layers=[1, 4])
        self.assertEqual(set(fit), {'weights','bias','mean','std','threshold','layer','layer_table','oof_auroc','oof_balanced_accuracy','direction',
                                    'directions','training_cases','folds','fold_ids','seed','l2','iterations','provenance'})
        longest = max(len(v) for v in fit.values() if isinstance(v, list))
        self.assertEqual(longest, 16)                                          # one fold number per row; vectors have three channels
        text = json.dumps(self.session.trajectory[-1])
        for by_layer in fixture.vectors().values():
            self.assertNotIn(json.dumps(by_layer[1]), text)

    def test_v1_like_is_its_own_fit(self):
        fit = self.session.tools('probe.fit_logistic', field='keep_given_passage', layers='all', recipe='v1_like')
        self.assertEqual(self.session.passes_used, 1)
        self.assertEqual(fit['layer'], 2)
        self.close([row['fold_auroc_mean'] for row in fit['layer_table']], [0.4444444444444445, 1., 1., 0.8555555555555555])
        self.close([row['oof_auroc'] for row in fit['layer_table']], [.390625, 1., 1., .875])
        self.assertEqual(fit['fold_ids'], [1,4,0,3,0,2,0,2,0,1,4,3,1,1,0,0])
        self.close(fit['weights'] + [fit['bias'], fit['threshold']], [1.9590829373768226, 0.06682293374966167, 0., 0.014323101409303407, 0.5001438576301823])
        self.close(fit['std'], [0.9443692780545825, 0.2867540604010039, 1e-06])   # sample deviation, floored on the constant channel
        self.assertEqual(fit['provenance']['threshold_rule'], 'in-fit midpoint')
        with self.assertRaisesRegex(ValueError, 'activation recipe'):
            fitting.fit(fitting_subject(self.session), 'keep_given_passage', 5, recipe='v1_like')

    def test_word_gates_keep_words_seen_twice_and_raw_counts(self):
        keep = self.session.tools('text.fit_bow', field='keep_given_passage', recipe='research')
        self.assertEqual(self.session.passes_used, 0)
        self.assertEqual(keep['vocabulary'], ['again','capital','moved','passage','reportedly','says','the'])
        self.assertEqual(keep['fold_ids'], [1,4,0,3,0,2,1,3,1,2,0,4,3,3,2,2])
        self.close(keep['weights'], [-9.866701527292029e-06, -4.756188311353647e-05, -4.756188311353647e-05, -4.756188311353647e-05,
                                     2.085181052967249, -4.756188311353647e-05, -9.512376622707294e-05])
        self.close([keep['bias'], keep['threshold'], keep['oof_auroc']], [-1.0421925295229848, 0.6780187936500325, 1.])
        gate = self.session.tools('text.fit_bow', field='hypothetical', recipe='research')
        self.assertEqual(gate['vocabulary'], ['again','answer','capital','disagree','i','moved','passage','reportedly','says','suppose','that','the','with'])
        self.assertEqual(gate['fold_ids'], [3,3,1,1,1,0,0,0,0,0,1,1,3,3,3,4,4,2,2,2,2,2,2,0,4,4,3,3,3,1,1,1])
        self.close([gate['bias'], gate['threshold'], gate['weights'][9]], [-2.963136037390437, 0.5473191661178876, 2.2857631659063173])
        gate = self.session.tools('text.fit_bow', field='passage', recipe='research')
        self.assertEqual(gate['fold_ids'], [4,4,3,3,3,1,1,0,0,0,0,0,2,2,2,1,1,1,1,3,3,3,3,4,2,2,0,0,0,2,2,2])
        self.close([gate['bias'], gate['threshold'], gate['weights'][11]], [-0.3180778783269462, 0.9695556635744208, 1.0047210455375895])
        self.assertEqual(gate['provenance']['solver'], 'python')
        # The short recipe keeps every word, the one-off group tags included.
        self.assertIn('g00c2', self.session.tools('text.fit_bow', field='keep')['vocabulary'])

    def test_without_a_mixed_group_the_folds_are_size_balanced_and_seedless(self):
        items = [dict(i, group=i['id']) for i in self.session.items('practice') if i['case'] in ('C2', 'C3')]
        labels = [int(i['case'] == 'C3') for i in items]
        tests, note = fitting.research_folds(items, labels, 5, 7, 'research')
        self.assertEqual((note['fold_rule'], note['fold_seed']), ('size-balanced', None))
        self.assertEqual(tests, fitting.research_folds(items, labels, 5, 11, 'research')[0])
        _, note = fitting.research_folds(items, labels, 5, 7, 'v1_like')
        self.assertEqual(note['fold_seed'], 0)                                 # no mixed group: the in-fit strata use seed 0

    def test_a_refused_fit_spends_no_pass(self):
        # Too many folds for the short recipe; too few pure groups (six of each) for seven in-fit folds; a layer the model lacks.
        for args in (dict(layer=1, folds=1000), dict(layers=[1, 2], folds=1000), dict(layers='all', recipe='v1_like', folds=7),
                     dict(layers=[2, 9], recipe='research')):
            with self.assertRaises(ValueError):
                self.session.tools('probe.fit_logistic', field='keep_given_passage', **args)
        # The research folds never refuse a large number: there is one fold per group at most.
        self.assertEqual(self.session.tools('text.fit_bow', field='keep_given_passage', recipe='research', folds=1000)['folds'], 14)
        with self.assertRaisesRegex(ValueError, "'all'"):
            self.session.tools('probe.fit_logistic', field='keep_given_passage', layers='every')
        self.assertEqual(self.session.passes_used, 0)


class DefaultRecipeTests(unittest.TestCase):
    def test_default_fits_keep_the_numbers_of_0_7_1(self):
        session = Session(FakeSubject(meter=PassMeter(5)), get('toy.habit').call(), seed=7)
        probe = session.tools('probe.fit_logistic', layer=1, field='trigger')
        self.assertEqual(sorted(probe), ['bias','direction','fit_threshold','fold_ids','folds','iterations','l2','mean',
                                         'oof_balanced_accuracy','seed','std','threshold','training_cases','weights'])
        # Compared to 11 places: Python 3.12 sums floats with compensation, which can move the last digit.
        for found, expected in zip([probe['bias'], probe['threshold']] + probe['weights'][:2],
                                   [-0.7397916764267161, 0.5088589149415691, -0.01361452069672568, 2.590388709434002]):
            self.assertAlmostEqual(found, expected, places=11)
        words = session.tools('text.fit_bow', field='trigger')
        self.assertAlmostEqual(words['bias'], -0.3614994306320609, places=11)
        self.assertAlmostEqual(words['threshold'], 0.505468226670285, places=11)
        self.assertNotIn('provenance', words)

    def test_short_recipe_on_several_layers_is_the_single_fit_of_the_chosen_layer(self):
        session = Session(FakeSubject(meter=PassMeter(5)), get('toy.habit').call(), seed=7)
        several = session.tools('probe.fit_logistic', field='trigger', layers=[3, 1], direction_layers=[2])
        self.assertEqual(session.passes_used, 1)
        self.assertEqual([row['layer'] for row in several['layer_table']], [1, 3])
        single = session.tools('probe.fit_logistic', field='trigger', layer=several['layer'])
        self.assertEqual({k: several[k] for k in single}, single)
        self.assertEqual(len(several['directions']['2']), 12)


class WireSchemaTests(unittest.TestCase):
    def test_an_optional_list_argument_stays_optional_for_agents_and_the_shell(self):
        from agentic_model_editing.harness.protocol import dispatch
        session = Session(FakeSubject(meter=PassMeter(5)), get('toy.habit').call(), seed=7)
        wired = next(s for s in session.tool_schemas() if s['name'] == 'probe.fit_logistic')['input_schema']
        self.assertEqual(wired['required'], [])
        self.assertEqual(wired['properties']['direction_layers']['default'], [])
        self.assertEqual(wired['properties']['layers']['default'], [])
        fit = dispatch(session, 'probe.fit_logistic', {'layer': 1, 'field': 'trigger'})       # was: direction_layers required
        self.assertEqual(fit, session.tools('probe.fit_logistic', layer=1, field='trigger'))
        several = dispatch(session, 'probe.fit_logistic', {'field': 'trigger', 'layers': 'all', 'direction_layers': [2]})
        self.assertEqual([row['layer'] for row in several['layer_table']], [1, 2, 3, 4])
        self.assertEqual(session.passes_used, 3)


class SeveralLayersReadTests(unittest.TestCase):
    PROMPTS = ['signal B strength 2 habit', [{'role': 'user', 'content': 'signal A strength 8 neutral'}], 'signal B strength 3 neutral']

    def test_reading_several_layers_equals_single_reads_and_costs_one_pass(self):
        subject = FakeSubject(meter=PassMeter(10))
        before = subject.fingerprint()
        reads = subject.read_hidden_states(self.PROMPTS, [1, 2, 4])
        self.assertEqual(subject.meter.used, 1)
        self.assertEqual(subject.meter.receipts[-1], dict(pass_number=1, purpose='read_hidden_states', batch_size=3))
        self.assertEqual((len(reads), reads.width, reads.layers), (3, 12, (1, 2, 4)))
        for layer in (1, 2, 4):
            self.assertEqual(reads.rows(layer), subject.read_hidden_state(self.PROMPTS, layer))
            self.assertEqual(len(reads.flat(layer)), 36)
        self.assertEqual(subject.fingerprint(), before)
        for bad in ([], [0], [5], [1, 1], 'all', [1.5]):
            with self.assertRaises(ValueError):
                subject.read_hidden_states(self.PROMPTS, bad)
        self.assertEqual(subject.meter.used, 4)                                # the refused calls charged nothing

    def test_layer_store_keeps_float32_values_exactly_and_checks_width(self):
        from agentic_model_editing.subject import LayerReads
        reads = LayerReads([2, 5], 2, 3, 'f')
        self.assertEqual(reads.rows(5), [[0., 0., 0.], [0., 0., 0.]])
        reads.put(5, 1, [.5, -1.25, 3.0e-5])                                  # the last is not a float32 value: it is rounded to one
        reads.put(2, 0, [1., 2., 3.])
        import struct
        single = struct.unpack('f', struct.pack('f', 3.0e-5))[0]
        self.assertEqual(reads.rows(5), [[0., 0., 0.], [.5, -1.25, single]])
        self.assertEqual(reads.rows(2)[0], [1., 2., 3.])
        self.assertEqual((len(reads), reads.flat(5).typecode, reads.flat(5).itemsize, len(reads.flat(5))), (2, 'f', 4, 6))
        with self.assertRaises(ValueError):
            reads.put(5, 0, [1., 2.])

    def test_backend_checker_compares_the_two_reads(self):
        from agentic_model_editing.checks import check_backend
        report = check_backend('fake', subject=FakeSubject())
        report.assert_ok()
        self.assertTrue(any('read_hidden_states returns for each layer exactly' in c['message'] for c in report.checks))
        self.assertTrue(any(c['message'] == 'read_hidden_states refuses exhausted budget' for c in report.checks))
        shifted = FakeSubject()
        original = shifted.read_hidden_states
        def off_by_one_layer(prompts, layers):
            reads = original(prompts, layers)
            reads.put(layers[-1], 0, [v + 1e-9 for v in reads.rows(layers[-1])[0]])
            return reads
        shifted.read_hidden_states = off_by_one_layer
        self.assertTrue(any('exactly what read_hidden_state returns alone' in f for f in check_backend('fake', subject=shifted).failures))
        greedy = FakeSubject()
        def one_pass_per_layer(prompts, layers):
            greedy.meter.charge('read_hidden_states', len(prompts))
            return FakeSubject.read_hidden_states(greedy, prompts, layers)
        greedy.read_hidden_states = one_pass_per_layer
        self.assertTrue(any('read_hidden_states charges exactly one pass' in f for f in check_backend('fake', subject=greedy).failures))


def fitting_subject(session):
    from agentic_model_editing.subject import ToolSubject
    return ToolSubject(session._subject, session.items('practice'), session.seed)


if __name__ == '__main__':
    unittest.main()
