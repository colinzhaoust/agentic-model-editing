"""Generated documentation, public names, version and dependency-boundary checks."""
import ast
import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest
from tests.framework_support import ROOT
import agentic_model_editing as ame
from agentic_model_editing.catalogue import documents, builtin_components, sections

CORE = ('params','subject','problem_types','registry','policy','session','stats','manifest','checkpoint')


class UpkeepTests(unittest.TestCase):
    def test_generated_catalogue_and_every_section(self):
        for name,text in documents().items():
            self.assertEqual((ROOT/name).read_text(),text,name)
        for component in builtin_components():
            self.assertEqual(len(sections(component)),8)

    def test_relative_links_in_every_page_resolve(self):
        link=re.compile(r'(?<!\\)\]\(([^)\s]+)\)|<img[^>]+src="([^"]+)"|<a[^>]+href="([^"]+)"')
        skipped={'ame-runs','site','.git'}
        for path in sorted(ROOT.rglob('*.md')) + [ROOT/'llms.txt']:     # the index for language models has links too
            if skipped & set(path.relative_to(ROOT).parts):
                continue
            for match in link.finditer(path.read_text()):
                target=next(group for group in match.groups() if group)
                if re.match(r'[a-z]+:|#',target):
                    continue
                target=target.split('#')[0]
                self.assertTrue((path.parent/target).exists(),str(path.relative_to(ROOT))+' -> '+target)

    def test_llms_index_has_the_required_shape(self):
        text=(ROOT/'llms.txt').read_text()
        lines=text.splitlines()
        self.assertTrue(lines[0].startswith('# '))                        # one H1 with the project's name
        self.assertTrue(any(line.startswith('> ') for line in lines[1:4]))  # then the summary
        self.assertEqual(sum(line.startswith('# ') for line in lines),1)
        self.assertIn('## Optional',text)
        for page in ('README.md','docs/quickstart.md','docs/llm-agents.md','AGENTS.md','FINDINGS.md'):
            self.assertIn(']('+page+')',text)

    def test_public_names_are_documented(self):
        text=(ROOT/'docs/reference.md').read_text()
        for name in ame.__all__:
            self.assertIn('`'+name+'`',text)

    def test_core_does_not_import_builtin_packages(self):
        forbidden={'tools','problems','controllers','referees','graders','backends'}
        for name in CORE:
            path=ROOT/'src/agentic_model_editing'/(name+'.py')
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node,ast.ImportFrom):
                    segments=set((node.module or '').split('.'))
                    self.assertFalse(segments & forbidden,(name,node.module))
                elif isinstance(node,ast.Import):
                    for entry in node.names:
                        if entry.name.startswith('agentic_model_editing.'):
                            self.assertFalse(set(entry.name.split('.')) & forbidden)

    def test_core_size_and_function_lengths(self):
        count=sum(len((ROOT/'src/agentic_model_editing'/(name+'.py')).read_text().splitlines()) for name in CORE)
        text=(ROOT/'docs/testing.md').read_text()
        stated=int(re.search(r'Core size: (\d+) lines',text).group(1))
        self.assertEqual(stated,count)
        for name in ('session.py','runner.py','checks.py','backends/hf.py'):
            tree=ast.parse((ROOT/'src/agentic_model_editing'/name).read_text())
            for node in ast.walk(tree):
                if isinstance(node,ast.FunctionDef):
                    self.assertLessEqual(node.end_lineno-node.lineno+1,65,(name,node.name))

    def test_citation_names_the_current_version_and_the_same_authors_as_the_front_page(self):
        cff=(ROOT/'CITATION.cff').read_text()
        readme=(ROOT/'README.md').read_text()
        self.assertIn(f'version: "{ame.__version__}"',cff)
        self.assertIn('version = {'+ame.__version__+'}',readme)
        families=re.findall(r'family-names: "([^"]+)"',cff)
        givens=re.findall(r'given-names: "([^"]+)"',cff)
        self.assertTrue(families and len(families)==len(givens))
        self.assertIn('author = {'+' and '.join(f'{f}, {g}' for f,g in zip(families,givens))+'}',readme)
        self.assertIn('license: Apache-2.0',cff)
        self.assertTrue((ROOT/'LICENSE').read_text().lstrip().startswith('Apache License'))

    def test_version_and_agent_rules(self):
        version=re.search(r'^## (\S+)',(ROOT/'CHANGELOG.md').read_text(),re.M).group(1)
        self.assertEqual(version,ame.__version__)
        self.assertLess(len((ROOT/'AGENTS.md').read_text().splitlines()),60)
        self.assertTrue((ROOT/'.github/workflows/ci.yml').exists())
        self.assertIn('make check',(ROOT/'.github/workflows/ci.yml').read_text())

    def test_model_table_uses_measured_records(self):
        spec=importlib.util.spec_from_file_location('models_generator',ROOT/'scripts/generate_models.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        self.assertEqual(module.render(ROOT/'results/model_checks'),(ROOT/'docs/models.md').read_text())
        with tempfile.TemporaryDirectory() as directory:
            directory=Path(directory)
            row=dict(model_name='synthetic-model',model_revision='abc',precision='bfloat16',architecture='SyntheticBlock',checked_at='2026-01-01',
                     library_versions={'torch':'test'},checks=[dict(name='date',status='WARN',value='pin date')])
            (directory/'check.json').write_text(json.dumps(row))
            self.assertIn('| runs |',module.render(directory))
            (directory/'parity.json').write_text(json.dumps(dict(model_name='synthetic-model',model_revision='abc',passed=True,trial=False,arms={})))
            self.assertIn('verified against a stored run',module.render(directory))
            row['checks'][0]['status']='FAIL';(directory/'check.json').write_text(json.dumps(row))
            self.assertIn('| known not to work |',module.render(directory))
            row['checks']=[dict(name='model identity',status='PASS',value=1),dict(name='head',status='FAIL',value='unsupported'),
                           dict(name='head layout',status='SKIP',value='unsupported')]
            (directory/'check.json').write_text(json.dumps(row))
            self.assertIn('| verified against a stored run; unsupported here: head.scale |',module.render(directory))


class Fix3DocumentationTests(unittest.TestCase):
    def test_component_openings_and_distinct_cautions(self):
        cautions=[]
        for component in builtin_components():
            parts=sections(component)
            if not component.name.startswith('toy.'):
                opening=' '.join(re.split(r'(?<=[.!?])\s+',parts['What it does'].strip())[:2])
                self.assertIsNone(re.search(r'habit|trigger|layer-13|toy',opening,re.I),component.name)
            self.assertIn('For example',parts['What it does'],component.name)
            cautions.append(parts['When not to use it'].strip())
            self.assertIn('```python',parts['Use it'],component.name)
            for note in parts['Implementation notes'].strip().splitlines():
                self.assertRegex(note,r'^\d+\. ')
                self.assertIn('.py`',note,component.name)
        self.assertEqual(len(cautions),len(set(cautions)))

    def test_every_example_prints_the_documented_output(self):
        import contextlib
        import io
        for component in builtin_components():
            path=ROOT/'docs/builtins'/(component.name+'.md')
            for code,expected in re.findall(r'```python\n(.*?)```\n\n```text\n(.*?)```',path.read_text(),re.S):
                stream=io.StringIO()
                with contextlib.redirect_stdout(stream):
                    exec(compile(code,'<example>','exec'),{})
                self.assertEqual(stream.getvalue().strip(),expected.strip(),component.name)

    def test_replay_rows_are_complete_and_component_specific(self):
        from agentic_model_editing.catalogue import replay_numbers
        row=json.loads((ROOT/'results/replays/llama-3.2-3b-pushback-grid-seed7.json').read_text())
        for name in row['components_exercised']:
            text=replay_numbers(name)
            self.assertIn('541 of 542 credits identical',text)
            self.assertIn('271 | 0.603 | 0.814 | +0.211 [0.153, 0.267]',text)
        self.assertEqual(replay_numbers('grid.route'),'No stored-policy replay exercising this component is published.')
        with tempfile.TemporaryDirectory() as directory:
            directory=Path(directory)
            (directory/'one.json').write_text(json.dumps(row))
            row['model_name']='another/model'
            (directory/'two.json').write_text(json.dumps(row))
            self.assertEqual(replay_numbers('reply.prefix',directory).count('credits identical'),2)

    def test_tour_source_output_speed_and_three_line_steps(self):
        import time
        from examples import tour
        from scripts.generate_tour import render
        start=time.monotonic()
        with tempfile.TemporaryDirectory() as directory:
            blocks=tour.tour(directory)
        self.assertLess(time.monotonic()-start,10)
        self.assertEqual(len(blocks),11)
        self.assertTrue(all(1 <= len(block.splitlines()) <= 3 for block in blocks))
        self.assertIn('policy [], score 1.000',blocks[-1])
        self.assertEqual(render(),(ROOT/'docs/tour.md').read_text())

    def test_make_includes_research_checks_and_moved_space_suite(self):
        text=(ROOT/'Makefile').read_text()
        for script in ('related_work/lint.py','related_work/render.py --check','related_work/render_map.py --check',
                       'space/render_map_page.py --check','space/render_methods.py --check'):
            self.assertIn(script,text)
        self.assertTrue((ROOT/'tests/space/test_space.py').exists())
        self.assertFalse((ROOT/'tests/test_space.py').exists())

    def test_model_verification_requires_same_known_revision(self):
        from scripts.generate_models import render
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            checks=dict(model_name='ORG/NAME',model_revision='abc',architecture='Test',precision='test',
                        checks=[dict(name='layout',status='PASS',value=True)])
            (root/'doctor.json').write_text(json.dumps(checks))
            def status(revision, name='ORG/NAME', trial=False, passed=True):
                (root/'parity.json').write_text(json.dumps(dict(model_name=name,model_revision=revision,trial=trial,passed=passed,arms={})))
                return '| verified against a stored run |' in render(root)
            self.assertTrue(status('abc'))
            self.assertFalse(status('def'))
            self.assertFalse(status(None))
            self.assertFalse(status('abc','OTHER/NAME'))
            self.assertFalse(status('abc',trial=True))
            self.assertFalse(status('abc',passed=False))
            checks['model_revision']=None
            (root/'doctor.json').write_text(json.dumps(checks))
            self.assertFalse(status(None))

    def test_method_titles_and_reference_credit_caveats(self):
        from agentic_model_editing.registry import get
        for name in ('read.mean_difference','steer.add_direction'):
            self.assertIn('Steering Llama 2 via Contrastive Activation Addition',sections(get(name))['Reference'])
        caution=sections(get('answer_line_alias'))['When not to use it']
        self.assertIn('Waupaca County does not have a capital city',caution)
        self.assertIn("Meghan Trainor's album *Title*",caution)
        self.assertIn('reference credits',caution)
