"""Chamadas diretas à API do Windows (mouse, animações, transparência)."""

import ctypes
from .system import log


# ---------------------------------------------------------------------------
# API DO WINDOWS (mouse, animações, transparência)
# ---------------------------------------------------------------------------
class ANIMATIONINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("iMinAnimate", ctypes.c_int)]


def _spi(action, param=0, value=None, flags=0x0003):
    """SystemParametersInfoW com SPIF_UPDATEINIFILE | SPIF_SENDCHANGE."""
    fn = ctypes.windll.user32.SystemParametersInfoW
    fn.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]
    fn.restype = ctypes.c_int
    if not fn(action, param, value, flags):
        raise OSError(f"SystemParametersInfo 0x{action:04X} falhou.")


def _spi_try(action, param=0, value=None):
    try:
        _spi(action, param, value)
        return True
    except Exception as exc:
        log(f"SPI 0x{action:04X}: {exc}")
        return False


def broadcast_setting_change(area="ImmersiveColorSet"):
    """Avisa o Windows que uma configuração mudou (atualiza tema/transparência)."""
    try:
        fn = ctypes.windll.user32.SendMessageTimeoutW
        fn.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t,
                       ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p]
        fn.restype = ctypes.c_size_t
        fn(0xFFFF, 0x001A, 0, area, 0x0002, 2000, None)
    except Exception as exc:
        log(f"Broadcast falhou: {exc}")
