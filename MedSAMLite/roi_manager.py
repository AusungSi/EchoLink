"""ROI lifecycle boundary for the MedSAMLite Slicer widget."""
from __future__ import annotations


class RoiManager:
    def __init__(self, slicer_module):
        self.slicer = slicer_module

    def remove_named(self, name='R'):
        try:
            existing = self.slicer.util.getNode(name)
        except Exception:
            existing = None
        if existing is not None:
            self.slicer.mrmlScene.RemoveNode(existing)

    def create_fitted(self, volume_node, name='R', scale=0.85):
        if volume_node is None:
            raise ValueError('无法为缺少体积节点的影像创建 ROI')
        self.remove_named(name)
        roi = self.slicer.mrmlScene.AddNewNodeByClass('vtkMRMLMarkupsROINode', name)
        try:
            roi.CreateDefaultDisplayNodes()
        except Exception:
            pass
        parameters = self.slicer.mrmlScene.AddNewNodeByClass('vtkMRMLCropVolumeParametersNode')
        try:
            parameters.SetInputVolumeNodeID(volume_node.GetID())
            parameters.SetROINodeID(roi.GetID())
            logic = self.slicer.modules.cropvolume.logic()
            logic.SnapROIToVoxelGrid(parameters)
            logic.FitROIToInputVolume(parameters)
        finally:
            self.slicer.mrmlScene.RemoveNode(parameters)
        size = roi.GetSize()
        roi.SetSize(int(size[0] * scale), int(size[1] * scale), int(size[2] * scale))
        return roi
