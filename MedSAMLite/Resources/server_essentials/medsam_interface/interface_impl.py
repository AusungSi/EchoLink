# -*- coding: utf-8 -*-
# 不在模块顶层 import engines；且 set_engine 时只 import 当前选中的那一个，避免 torch/openvino 等一起加载。


def _import_engine_class(engine_name):
    """按名称单独延迟 import，只加载用户选中的引擎。"""
    # 实现均在 engines/ 子包内（包根下无 classicmedsam / DAFTsam 等模块）
    if engine_name == 'Classic MedSAM':
        from .engines.classicmedsam import ClassicMedSAM
        return ClassicMedSAM
    if engine_name == 'OpenVino MedSAM':
        from .engines.ovmedsam import OVMedSAMCore
        return OVMedSAMCore
    if engine_name == 'DAFT MedSAM':
        from .engines.DAFTsam import DAFTSAMCore
        return DAFTSAMCore
    if engine_name == 'Medficient SAM':
        from .engines.medficientsam import MedficientSAMCore
        return MedficientSAMCore
    raise KeyError(f"Unknown MedSAM engine: {engine_name!r}")


class MedSAM_Interface:
    """仅在 set_engine 时加载当前引擎对应模块。"""

    def __init__(self):
        object.__setattr__(self, 'curr_engine', None)

    def set_engine(self, engine_name):
        cls = _import_engine_class(engine_name)
        self.curr_engine = cls()

    def __getattr__(self, attr):
        ce = self.__dict__.get('curr_engine')
        if ce is None:
            raise AttributeError(
                f"'{type(self).__name__}' object has no attribute '{attr}' "
                "(call set_engine before using the interface)"
            )
        return getattr(ce, attr)

    def __setattr__(self, attr, value):
        if attr == 'curr_engine':
            object.__setattr__(self, attr, value)
            return
        ce = self.__dict__.get('curr_engine')
        if ce is None:
            object.__setattr__(self, attr, value)
        else:
            setattr(ce, attr, value)
