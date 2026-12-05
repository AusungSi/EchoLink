import json
import tempfile
import time
import unittest
from pathlib import Path
from flask_server.workflow.job_store import FileJobStore
from flask_server.workflow.catalog import write_atomic

class JobCleanupTest(unittest.TestCase):
    def test_cleanup_removes_only_old_terminal_jobs(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); store=FileJobStore()
            old=root/'old'; old.mkdir(); write_atomic(old/'job.json', json.dumps({'status':'completed','finished_at':100}).encode()); write_atomic(old/'result.csv',b'x')
            fresh=root/'fresh'; fresh.mkdir(); write_atomic(fresh/'job.json', json.dumps({'status':'completed','finished_at':999}).encode())
            running=root/'running'; running.mkdir(); write_atomic(running/'job.json', json.dumps({'status':'running','finished_at':1}).encode())
            removed=store.cleanup(root, retention_seconds=100, now=1000)
            self.assertEqual(removed,1); self.assertFalse(old.exists()); self.assertTrue(fresh.exists()); self.assertTrue(running.exists())

if __name__ == '__main__': unittest.main()
