import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

from flask_server.workflow.catalog import image_catalog
from flask_server.workflow.job_store import FileJobStore


class CatalogScaleTest(unittest.TestCase):
    def test_catalog_handles_1000_images_and_keeps_unique_ids(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / 'images' / 'ABC'
            for index in range(1000):
                case = root / f'CASE_{index:04d}' / 'US'
                case.mkdir(parents=True, exist_ok=True)
                Image.new('L', (1, 1), index % 255).save(case / 'image_0.png')
            rows = image_catalog(Path(temp) / 'images', '2748')
            self.assertEqual(len(rows), 1000)
            self.assertEqual(len({row['image_id'] for row in rows.values()}), 1000)
            self.assertEqual(sum(row['modality'] == 'US' for row in rows.values()), 1000)

    def test_job_store_supports_concurrent_independent_creates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            store = FileJobStore()

            def create(index):
                path = root / f'{index:04d}' / 'job.json'
                store.create(path, {'id': str(index), 'status': 'completed'})
                return store.get(path)['id']

            with ThreadPoolExecutor(max_workers=8) as executor:
                ids = list(executor.map(create, range(64)))
            self.assertEqual(set(ids), {str(index) for index in range(64)})


if __name__ == '__main__':
    unittest.main()
