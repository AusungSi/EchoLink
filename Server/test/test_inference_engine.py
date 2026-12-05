import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'MedSAMLite'))
from inference_engine import BackendEngineAdapter, validate_engine_backend


class InferenceEngineContractTest(unittest.TestCase):
    def test_adapter_delegates_stable_contract(self):
        backend = Mock()
        backend.infer.return_value = 'mask'
        adapter = BackendEngineAdapter(backend)
        validate_engine_backend(backend)
        adapter.set_image('image')
        self.assertEqual(adapter.infer(1, 'bbox', 'z'), 'mask')
        backend.set_image.assert_called_once_with('image')
        backend.infer.assert_called_once_with(1, 'bbox', 'z')

    def test_incomplete_backend_is_rejected(self):
        with self.assertRaises(RuntimeError):
            validate_engine_backend(object())


if __name__ == '__main__':
    unittest.main()
