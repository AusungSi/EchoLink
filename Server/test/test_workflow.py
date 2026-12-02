import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from flask import Flask
from PIL import Image

from flask_server.workflow.api import cancel_job, read_job, workflow_bp
from flask_server.workflow.job_store import FileJobStore, JobStoreConflict
from flask_server.workflow.auth import WorkflowError
from flask_server.workflow.catalog import dataset_folder, image_catalog, mask_for, write_atomic
from flask_server.workflow.workers import basic_features, report


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.upload = self.root / 'images'
        self.dataset = dataset_folder(self.upload, '2748')
        self.app = Flask(__name__)
        self.app.config.update(UPLOAD_FOLDER=str(self.upload), config={'BASE_URL': 'http://127.0.0.1:18080', 'TEMP_FOLDER': str(self.root / 'tmp')})
        self.app.register_blueprint(workflow_bp)

    def dispatch(self, route, method='GET', **kwargs):
        with self.app.test_request_context('/workflow/datasets/2748/' + route, method=method, **kwargs):
            return self.app.full_dispatch_request()

    def test_unsigned_requests_cannot_query_or_submit(self):
        self.assertEqual(self.dispatch('images').status_code, 401)
        self.assertEqual(self.dispatch('jobs', 'POST', json={'kind': 'export'}).status_code, 401)
        self.assertEqual(self.dispatch('jobs/' + 'a' * 32 + '/files/features.csv').status_code, 401)

    @patch('flask_server.workflow.auth.java_call')
    def test_other_dataset_is_not_authorized(self, java):
        java.return_value = {'code': 200, 'data': [{'id': '2749'}]}
        self.assertEqual(self.dispatch('images', headers={'Authorization': 'Bearer test'}).status_code, 404)

    def test_per_image_mask_is_not_reused_for_adjacent_image(self):
        folder = self.dataset / 'A' / 'CASE_1' / 'US'
        folder.mkdir(parents=True)
        first, second = [folder / name for name in ('image_0.png','image_1.png')]
        for file in (first, second, folder / 'mask.png'):
            Image.new('L', (9, 9)).save(file)
        mask_for(first).parent.mkdir()
        Image.new('L', (9, 9), 255).save(mask_for(first))
        catalog = image_catalog(self.dataset, '2748')
        self.assertEqual(len(catalog), 2)
        self.assertEqual({row['filename']: row['has_mask'] for row in catalog.values()}, {'image_0.png': True, 'image_1.png': False})

    def test_known_pixel_values_and_empty_mask(self):
        image, mask = self.root / 'a.png', self.root / 'b.png'
        im = Image.new('L',(2,2)); im.putdata([2,4,8,25]); im.save(image)
        ma = Image.new('L',(2,2)); ma.putdata([0,255,255,0]); ma.save(mask)
        result = basic_features(image, mask)
        self.assertEqual(result['area_pixels'], 2)
        self.assertEqual(result['mean_intensity'], 6)
        Image.new('L',(2,2)).save(mask)
        with self.assertRaises(ValueError):
            basic_features(image, mask)

    def test_unfinished_disk_job_is_marked_failed_after_restart(self):
        job = self.root / 'job.json'
        write_atomic(job, json.dumps({'status':'running'}).encode())
        self.assertEqual(read_job(job)['status'],'failed')
        self.assertEqual(json.loads(job.read_text(encoding='utf-8'))['status'],'failed')

    def test_file_job_store_rejects_duplicate_create_and_recovers_orphan(self):
        store = FileJobStore()
        job = self.root / 'store-job.json'
        store.create(job, {'status': 'queued', 'id': 'job'})
        with self.assertRaises(JobStoreConflict):
            store.create(job, {'status': 'queued', 'id': 'job'})
        recovered = store.get(job)
        self.assertEqual(recovered['status'], 'failed')

    def test_cancel_job_is_idempotent(self):
        job = self.root / 'job.json'
        write_atomic(job, json.dumps({'status': 'queued', 'id': 'job'}).encode())
        first = cancel_job(job)
        second = cancel_job(job)
        self.assertEqual(first['status'], 'cancelled')
        self.assertEqual(second['status'], 'cancelled')

    def test_report_does_not_interpret_notes_or_cells_as_html(self):
        stats = self.root / 'stats.csv'
        with stats.open('w',newline='',encoding='utf-8') as f:
            csv.writer(f).writerows([['group','score'],['<b>group</b>',7]])
        report(self.root, stats, 'result', '<script>alert(1)</script>')
        result = (self.root / 'analysis-report.html').read_text(encoding='utf-8')
        self.assertNotIn('<script>', result)
        self.assertIn('&lt;b&gt;group', result)


if __name__ == '__main__':
    unittest.main()
