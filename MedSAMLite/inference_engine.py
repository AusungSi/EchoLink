"""Small, dependency-free inference engine contract for MedSAMLite.

The concrete MedSAM backends are loaded lazily by the existing Slicer logic. This
module only defines the stable boundary they must expose, so UI code does not
need to know which OpenVINO, Classic or DAFT implementation is active.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


class InferenceEngine(Protocol):
    def load(self, model_config: Any = None) -> Any: ...
    def set_image(self, image: Any, *args, **kwargs) -> Any: ...
    def infer(self, slice_index: int, bbox: Any, z_range: Any) -> Any: ...
    def unload(self) -> Any: ...


@dataclass
class BackendEngineAdapter:
    """Adapt the existing MedSAM_Interface to the stable engine contract."""

    backend: Any

    def load(self, model_config: Any = None):
        if model_config is not None and hasattr(self.backend, 'set_engine'):
            self.backend.set_engine(model_config)
        loader = getattr(self.backend, 'load_model', None)
        return loader() if callable(loader) else True

    def set_image(self, image: Any, *args, **kwargs):
        method = getattr(self.backend, 'set_image', None)
        if not callable(method):
            raise EngineContractError('推理引擎缺少 set_image')
        return method(image, *args, **kwargs)

    def infer(self, slice_index: int, bbox: Any, z_range: Any):
        method = getattr(self.backend, 'infer', None)
        if not callable(method):
            raise EngineContractError('推理引擎缺少 infer')
        return method(slice_index, bbox, z_range)

    def unload(self):
        for name in ('unload', 'unload_model', 'close'):
            method = getattr(self.backend, name, None)
            if callable(method):
                return method()
        return None


class EngineContractError(RuntimeError):
    pass


def validate_engine_backend(backend: Any) -> None:
    """Fail early with a clear message when a backend cannot run inference."""
    missing = [name for name in ('set_image', 'infer') if not callable(getattr(backend, name, None))]
    if missing:
        raise EngineContractError('推理引擎接口不完整：缺少 ' + ', '.join(missing))
