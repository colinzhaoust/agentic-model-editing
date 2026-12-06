"""The test package; next read docs/testing.md.

`scripts/check.py` ends with a count of the skipped tests for each reason. It learns the reasons from here: when
the environment names a file in AME_SKIP_REPORT, every skipped test appends its reason to that file, one JSON
string per line. Without the variable nothing is recorded and the unittest runner is untouched.
"""
import json
import os
import unittest

_REPORT = os.environ.get('AME_SKIP_REPORT')
if _REPORT and not getattr(unittest.TestResult.addSkip, 'records_reasons', False):
    _add_skip = unittest.TestResult.addSkip

    def _record_skip(self, test, reason):
        with open(_REPORT, 'a') as stream:
            stream.write(json.dumps(str(reason)) + '\n')
        return _add_skip(self, test, reason)

    _record_skip.records_reasons = True
    unittest.TestResult.addSkip = _record_skip
