"""A stored result is summarised when saved and can be shown in full later (agents asked for this)."""
import io
import json
import tempfile
import unittest
from pathlib import Path

from agentic_model_editing.serve import serve, stored_summary


class StoredResults(unittest.TestCase):
    def test_summary_keeps_scalars_and_shortens_long_lists(self):
        s = stored_summary({'auroc': 0.9, 'threshold': 0.5, 'weights': list(range(3072)), 'name': 'probe'})
        self.assertEqual(s['auroc'], 0.9)
        self.assertEqual(s['weights'], {'list_length': 3072})
        self.assertEqual(s['name'], 'probe')

    def test_save_then_show_over_serve(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = {'out': str(Path(tmp) / 'run')}
            lines = [{'id': 1, 'action': 'call', 'name': 'read.residual',
                      'args': {'prompts': ['signal B strength 2 habit'], 'layer': 1}, 'save_as': 'r'},
                     {'id': 2, 'action': 'show', 'name': 'r'},
                     {'id': 3, 'action': 'show', 'name': 'missing'}]
            out = io.StringIO()
            serve(config, stdin=io.StringIO(''.join(json.dumps(l) + '\n' for l in lines)), stdout=out)
            r = [json.loads(x) for x in out.getvalue().splitlines()]
            self.assertEqual(r[0]['result']['$ref'], 'r')
            self.assertIn('summary', r[0]['result'])
            self.assertTrue(r[1]['ok'])
            self.assertNotIn('$ref', json.dumps(r[1]['result'])[:20])
            self.assertFalse(r[2]['ok'])
            self.assertIn('stored: r', r[2]['error']['message'])


if __name__ == '__main__':
    unittest.main()
