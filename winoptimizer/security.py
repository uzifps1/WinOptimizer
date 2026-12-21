"""Assinatura (HMAC) e proteção (DPAPI) dos arquivos de dados."""

import ctypes
import ctypes.wintypes as wt
import hashlib
import hmac
import json
import os
import secrets
from pathlib import Path
from .config import APP_DIR, SECRET_FILE
from .system import log, save_json


# --- Assinatura dos arquivos de dados -------------------------------------
# users.json, keys.json e restore.json levam uma assinatura HMAC-SHA256. A chave
# fica protegida pela DPAPI do Windows (presa ao usuário/PC). Se alguém editar
# um arquivo "no braço" (ex.: virar admin, estender licença, copiar dados de
# outro PC), a assinatura deixa de bater e o arquivo é rejeitado.
class _Blob(ctypes.Structure):
    _fields_ = [("cbData", wt.DWORD), ("pbData", ctypes.POINTER(ctypes.c_ubyte))]


_ENTROPY = b"WinOptimizer.integrity.v1"


_SECRET = None


_LEGACY_OK = False


def _dpapi(data, protect):
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    ptr = ctypes.POINTER(_Blob)
    fn = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    fn.argtypes = [ptr, wt.LPCWSTR if protect else ctypes.c_void_p, ptr,
                   ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, ptr]
    fn.restype = wt.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    buf = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    ent = (ctypes.c_ubyte * len(_ENTROPY)).from_buffer_copy(_ENTROPY)
    din = _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_ubyte)))
    dent = _Blob(len(_ENTROPY), ctypes.cast(ent, ctypes.POINTER(ctypes.c_ubyte)))
    dout = _Blob()
    desc = "WinOptimizer" if protect else None
    if not fn(ctypes.byref(din), desc, ctypes.byref(dent), None, None, 0x1, ctypes.byref(dout)):
        raise OSError("DPAPI recusou a operação.")
    try:
        return ctypes.string_at(dout.pbData, dout.cbData)
    finally:
        kernel32.LocalFree(ctypes.cast(dout.pbData, ctypes.c_void_p))


def _get_secret():
    global _SECRET, _LEGACY_OK
    if _SECRET is not None:
        return _SECRET
    APP_DIR.mkdir(parents=True, exist_ok=True)
    if SECRET_FILE.exists():
        try:
            raw = SECRET_FILE.read_bytes()
            secret = raw[4:] if raw.startswith(b"RAW:") else _dpapi(raw, protect=False)
            if len(secret) == 32:
                _SECRET = secret
                return _SECRET
        except Exception as exc:
            log(f"Chave de integridade inválida: {exc}")
        try:  # chave de outro usuário/PC ou corrompida: começa do zero
            os.replace(SECRET_FILE, SECRET_FILE.with_suffix(".bad"))
        except OSError:
            pass
        _LEGACY_OK = False
    else:
        _LEGACY_OK = True   # primeira execução desta versão: migra os arquivos antigos
    secret = secrets.token_bytes(32)
    try:
        blob = _dpapi(secret, protect=True)
    except Exception as exc:
        log(f"DPAPI indisponível, usando chave local simples: {exc}")
        blob = b"RAW:" + secret
    try:
        SECRET_FILE.write_bytes(blob)
    except OSError as exc:
        log(f"Não foi possível salvar a chave de integridade: {exc}")
    _SECRET = secret
    return secret


def _canonical(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _sign(data):
    return hmac.new(_get_secret(), _canonical(data), hashlib.sha256).hexdigest()


def save_signed(path, data):
    save_json(path, {"v": 1, "data": data, "sig": _sign(data)})


def _quarantine(path, reason):
    log(f"Arquivo rejeitado ({reason}): {Path(path).name}")
    try:
        os.replace(path, Path(path).with_suffix(Path(path).suffix + ".tampered"))
    except OSError:
        pass


def load_signed(path, default):
    _get_secret()  # define _LEGACY_OK antes de ler
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        return default
    except (OSError, ValueError):
        _quarantine(path, "ilegível")
        return default
    if isinstance(raw, dict) and set(raw.keys()) == {"v", "data", "sig"}:
        data = raw["data"]
        try:
            ok = isinstance(data, type(default)) and hmac.compare_digest(str(raw["sig"]), _sign(data))
        except Exception:
            ok = False
        if ok:
            return data
        _quarantine(path, "assinatura inválida")
        return default
    if _LEGACY_OK and isinstance(raw, type(default)):  # arquivo da versão anterior: assina agora
        save_signed(path, raw)
        return raw
    _quarantine(path, "sem assinatura")
    return default
