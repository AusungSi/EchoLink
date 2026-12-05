import unittest
from unittest.mock import Mock
import numpy as np
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'MedSAMLite'))
from image_capture import capture_volume_array

class ImageCaptureTest(unittest.TestCase):
    def test_rgba_volume_is_reduced_to_rgb(self):
        util=Mock(); util.arrayFromVolume.return_value=np.zeros((1, 4, 4, 4), dtype=np.uint8)
        result=capture_volume_array(util, object())
        self.assertEqual(result.shape, (1, 4, 4, 3))
    def test_missing_volume_is_rejected(self):
        with self.assertRaises(ValueError): capture_volume_array(Mock(), None)

if __name__ == '__main__': unittest.main()
