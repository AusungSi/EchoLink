import slicer
from slicer.ScriptedLoadableModule import ScriptedLoadableModuleLogic


class MedSAMLiteLogic(ScriptedLoadableModuleLogic):
    """This class should implement all the actual
    computation done by your module.  The interface
    should be such that other python code can import
    this class and make use of the functionality without
    requiring an instance of the Widget.
    Uses ScriptedLoadableModuleLogic base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def __init__(self, parent=None):
        """
        初始化MedSAMLiteLogic类（Slicer 会传入 parent，必须兼容）
        """
        ScriptedLoadableModuleLogic.__init__(self, parent)
        self.image_data = None
        self.segment_res_group = None
        self.volume_node = None
        self.backend = None
        self.auto_reload_model = True
        
        # 初始化server_dir，避免None错误
        import os
        try:
            # 直接使用相对于当前文件的路径
            self.server_dir = os.path.join(os.path.dirname(__file__), 'Resources', 'server_essentials')
            print(f"初始化server_dir: {self.server_dir}")
            
            # 检查路径是否存在
            if not os.path.exists(self.server_dir):
                print(f"警告: server_dir路径不存在: {self.server_dir}")
                # 尝试使用替代路径
                alt_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'MedSAMLite', 'Resources', 'server_essentials')
                if os.path.exists(alt_path):
                    self.server_dir = alt_path
                    print(f"使用替代路径: {self.server_dir}")
        except Exception as e:
            print(f"设置server_dir时出错: {str(e)}")
            # 确保有默认值
            self.server_dir = "Resources/server_essentials"
            
        self.new_model_loaded = True
        self.test_mode = False
        self.preproc_done = False
        self.server_ready = False
    
    def volumeChanged(self, volume_node):
        """当选择的体积节点更改时被调用"""
        if volume_node is not None:
            self.volume_node = volume_node
            print(f"逻辑模块: 体积节点已更改为 {volume_node.GetName()}")
            
            # 重置图像数据缓存和处理标志
            self.image_data = None
            self.reset_preprocessing_flags()
            
            # 清除之前的分割结果
            self.clearSegmentationResults()
            
            # 重新初始化模型（如果需要）
            if self.auto_reload_model and self.backend is None:
                self.initializeBackend()
                print("体积更改: 模型已重新初始化")
        else:
            print("逻辑模块: 警告 - 更改到空体积节点")
            
    def clearSegmentationResults(self):
        """清除之前的分割结果"""
        try:
            # 重置分割结果节点
            if hasattr(self, 'segment_res_group') and self.segment_res_group is not None:
                # 清除所有分割
                self.segment_res_group.RemoveAllSegments()
                print("逻辑模块: 已清除所有分割结果")
                
                # 重置分割节点引用
                self.segment_res_group = None
                
            # 重置其他与分割相关的变量
            if hasattr(self, 'segment_res'):
                self.segment_res = None
                
            if hasattr(self, 'segment_array'):
                self.segment_array = None
                
            print("逻辑模块: 分割结果已重置")
        except Exception as e:
            print(f"逻辑模块: 清除分割结果时出错: {str(e)}")
            
    def reset_preprocessing_flags(self):
        """重置所有预处理标志"""
        self.preproc_done = False
        # 重置与预处理相关的其他变量
        if hasattr(self, 'before_image'):
            self.before_image = None
        if hasattr(self, 'after_image'):
            self.after_image = None

    def initializeBackend(self):
        """初始化分割后端"""
        try:
            from medsam_interface import MedSAM_Interface
            self.backend = MedSAM_Interface()
            print("成功初始化后端")
            return True
        except Exception as e:
            print(f"初始化后端失败: {str(e)}")
            return False 