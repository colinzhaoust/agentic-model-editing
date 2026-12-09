"""analysis/render_post.py --site writes a static site of the post; next read analysis/render_post.py."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

from tests.framework_support import ROOT

HAS_MARKDOWN = importlib.util.find_spec('markdown') is not None


def load_renderer():
    spec = importlib.util.spec_from_file_location('render_post', ROOT/'analysis/render_post.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@unittest.skipUnless(HAS_MARKDOWN, 'the renderer needs the markdown package')
class RenderPostSiteTests(unittest.TestCase):
    def test_a_site_has_the_post_its_documents_image_files_and_links_to_the_repository(self):
        renderer = load_renderer()
        repo = 'https://github.com/USER/REPO'
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)/'post'
            renderer.main(['--site', str(site), '--repo-url', repo, '--back-url', '../', '--back-text', 'home'])
            index = (site/'index.html').read_text()
            title = next(line[2:] for line in (ROOT/'FINDINGS.md').read_text().splitlines() if line.startswith('# '))
            self.assertIn(f'<title>{title}</title>', index)     # the page takes its title from the post
            self.assertIn('agentic model editing', title.lower())
            self.assertIn('<meta name="description"', index)
            self.assertIn('href="../">home</a>', index)
            self.assertNotIn('data:image/png;base64', index)             # images are files, not embedded
            self.assertIn('src="img/figures-', index)
            for name in ('img/figures-hero_s4.png', 'img/assets-sketches-S02-three-checks.png'):
                self.assertTrue((site/name).is_file(), name)
            self.assertIn(f'href="{repo}/blob/main/FINDINGS_SOURCES.md"', index)
            self.assertIn('href="findings/A1-runs-and-revisions.html', index)
            appendix = (site/'findings'/'A17-thinking-switch.html').read_text()
            self.assertIn('href="../index.html">the post</a>', appendix)
            self.assertIn('src="../img/', appendix)

    def test_a_site_needs_the_repository_address(self):
        with self.assertRaises(SystemExit):
            load_renderer().main(['--site', 'anywhere'])


if __name__ == '__main__':
    unittest.main()
