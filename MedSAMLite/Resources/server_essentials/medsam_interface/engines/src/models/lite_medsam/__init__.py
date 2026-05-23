def __getattr__(name):
    if name == "build_lite_medsam":
        from .sam import build_lite_medsam

        return build_lite_medsam
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
