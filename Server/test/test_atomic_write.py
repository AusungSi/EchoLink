import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from flask_server.workflow.catalog import write_atomic


class AtomicWriteTest(unittest.TestCase):
    def test_retries_transient_windows_permission_error(self):
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / 'job.json'
            original = __import__('os').replace
            calls = {'count': 0}

            def flaky(source, target):
                calls['count'] += 1
                if calls['count'] == 1:
                    raise PermissionError(5, 'locked')
                return original(source, target)

            with patch('flask_server.workflow.catalog.os.replace', side_effect=flaky):
                write_atomic(destination, b'ok')
            self.assertEqual(destination.read_bytes(), b'ok')
            self.assertEqual(calls['count'], 2)


if __name__ == '__main__':
    unittest.main()
