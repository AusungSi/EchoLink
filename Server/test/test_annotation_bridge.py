import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests
from flask import Flask

from flask_server.slicer_comm.annotation_save_api import parse_mask_absolute_path
from flask_server.slicer_comm.compat_routes import annotation_compat_bp


class AnnotationBridgeTest(unittest.TestCase):
    def setUp(self):
        self.workspace = tempfile.TemporaryDirectory()
        self.addCleanup(self.workspace.cleanup)
        self.root = Path(self.workspace.name) / 'image'
        self.app = Flask(__name__)
        self.app.config['UPLOAD_FOLDER'] = str(self.root)
        self.app.register_blueprint(annotation_compat_bp)
        self.paths = ['A/0001/US/image_0.png', 'A/0001/US/image_1.png']
        for item in self.paths:
            path = self.root / 'ABC' / item
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()

    def post(self, route, payload):
        with self.app.test_request_context('/api/annotation/' + route, json=payload, method='POST'):
            return self.app.full_dispatch_request()

    @patch('flask_server.slicer_comm.compat_routes.requests.post')
    def test_sends_both_images_in_one_native_request(self, forward):
        forward.return_value = Mock(ok=True, **{'json.return_value': {'success': True}})
        result = self.post('batch', {'dataset_id': str(0xABC), 'items': [{'relative_path': p} for p in self.paths]})
        self.assertEqual(result.status_code, 202)
        self.assertEqual(result.json['accepted'], 2)
        batch = forward.call_args.kwargs['json']
        self.assertEqual(batch['dataset_id'], str(0xABC))
        self.assertEqual([Path(p['image_path']).name for p in batch['items']], ['image_0.png', 'image_1.png'])
        self.assertEqual([p['case_id'] for p in batch['items']], ['0001', '0001'])

    @patch('flask_server.slicer_comm.compat_routes.requests.post')
    def test_rejects_mixed_batch_without_dispatching(self, forward):
        other = self.root / 'ABD' / self.paths[0]
        other.parent.mkdir(parents=True)
        other.touch()
        result = self.post('batch', {'dataset_id': '2748', 'items': [{'relative_path': self.paths[0]}, {'image_path': str(other)}]})
        self.assertEqual(result.status_code, 400)
        forward.assert_not_called()

    @patch('flask_server.slicer_comm.compat_routes.requests.post', side_effect=requests.ConnectionError)
    def test_single_does_not_claim_success_when_desktop_is_offline(self, forward):
        result = self.post('start', {'dataset_id': '2748', 'relative_path': self.paths[0]})
        self.assertEqual(result.status_code, 503)
        self.assertFalse(result.json['success'])
        forward.assert_called_once()

    def test_mask_layout_and_containment(self):
        mode = self.root / 'ABC' / 'A' / '0001' / 'US'
        self.assertEqual(parse_mask_absolute_path(str(mode / 'mask' / 'mask_0.png'), self.root), ('ABC', 'A', '0001', 'US'))
        self.assertEqual(parse_mask_absolute_path(str(mode / 'mask.png'), self.root), ('ABC', 'A', '0001', 'US'))
        self.assertIsNone(parse_mask_absolute_path(str(self.root.with_name('image-other') / 'ABC' / 'A' / '0001' / 'US' / 'mask.png'), self.root))


if __name__ == '__main__':
    unittest.main()
