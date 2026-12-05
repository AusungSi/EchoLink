import sys
import unittest
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'MedSAMLite'))
from roi_manager import RoiManager

class RoiManagerTest(unittest.TestCase):
    def test_create_fitted_roi_uses_crop_volume_boundary(self):
        slicer=Mock(); slicer.util.getNode.return_value=None; scene=slicer.mrmlScene; roi=Mock(); roi.GetID.return_value='roi'; roi.GetSize.return_value=(100,80,20); volume=Mock(); volume.GetID.return_value='vol'
        params=Mock(); params.GetID.return_value='params'; scene.AddNewNodeByClass.side_effect=[roi,params]
        result=RoiManager(slicer).create_fitted(volume, scale=.5)
        self.assertIs(result, roi); roi.SetSize.assert_called_once_with(50,40,10); scene.RemoveNode.assert_called_once_with(params)
        slicer.modules.cropvolume.logic().FitROIToInputVolume.assert_called_once_with(params)

if __name__ == '__main__': unittest.main()

