"""
Slicer 启动脚本（已禁用）
开发阶段请手动打开插件
"""
import os
import sys
import qt
import slicer
from slicer.ScriptedLoadableModule import *

class auto_activate(ScriptedLoadableModule):
    """空模块，避免 Slicer 报错"""
    def __init__(self, parent):
        ScriptedLoadableModule.__init__(self, parent)
        self.parent.title = "auto_activate (disabled)"
        self.parent.categories = []
        self.parent.dependencies = []
        self.parent.hidden = True  # 隐藏模块
        print("[auto_activate] 已禁用")

# 禁用自动激活（开发阶段手动打开插件）
print("[auto_activate] 模块已加载（自动激活功能已禁用）")
