# qmlsim/__init__.py
__all__ = ["api", "core", "interop"]
try:
    from plugins.z_gate import register as _reg_z
    _reg_z()
except Exception:
    pass
