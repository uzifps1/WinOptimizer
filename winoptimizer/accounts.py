"""Contas, login, relogin ao reiniciar como administrador e 'manter conectado'."""

import ctypes
import hashlib
import hmac
import os
import secrets
import subprocess
import sys
import time
from . import hardware
from .config import (
    IS_WINDOWS,
    LOCK_SECONDS,
    MAX_ACCOUNTS,
    MAX_FAILS,
    MIN_PASSWORD,
    RELOGIN_FILE,
    RELOGIN_TTL,
    REMEMBER_FILE,
    REMEMBER_TTL,
    USERNAME_RE,
    USERS_FILE,
)
from .security import load_signed, save_signed
from .system import is_admin, log


def request_admin(username=None):
    """Reabre o próprio programa com UAC. O processo atual deve ser fechado depois.
    Se houver um usuário logado, deixa um aviso assinado e de curta duração para que a
    nova janela entre direto na conta dele (só nesta troca para administrador)."""
    if not IS_WINDOWS:
        return False
    token_saved = False
    try:
        if username:
            save_signed(RELOGIN_FILE, {"name": username, "exp": time.time() + RELOGIN_TTL,
                                       "nonce": secrets.token_hex(8)})
            token_saved = True
        if getattr(sys, "frozen", False) or "__compiled__" in globals():   # executável gerado (PyInstaller/Nuitka)
            params = subprocess.list2cmdline(sys.argv[1:])
        else:                                       # script: caminho absoluto, pois o UAC muda a pasta atual
            params = subprocess.list2cmdline([os.path.abspath(sys.argv[0])] + sys.argv[1:])
        result = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, params, None, 1
        )
        if result <= 32:
            raise OSError("O Windows recusou a elevação.")
        return True
    except Exception as exc:
        log(f"Falha ao solicitar administrador: {exc}")
        if token_saved:   # UAC cancelado: o aviso de relogin não pode ficar valendo
            try:
                RELOGIN_FILE.unlink()
            except OSError:
                pass
        return False


def consume_relogin_token():
    """Retorna o nome do usuário se este processo acabou de ser reaberto como administrador
    pelo próprio programa (aviso assinado, de uso único e com menos de 2 minutos)."""
    if not is_admin() or not RELOGIN_FILE.exists():
        return None
    try:
        data = load_signed(RELOGIN_FILE, {})   # assinatura inválida => rejeitado e isolado
    finally:
        try:
            RELOGIN_FILE.unlink()               # uso único
        except OSError:
            pass
    try:
        name = str(data.get("name", ""))
        if not name or float(data.get("exp", 0)) < time.time():
            return None
        user = load_users().get(name.strip().lower())
        if user is None or float(user.get("locked_until", 0) or 0) > time.time():
            return None
        return user.get("name", name)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# CONTAS
# ---------------------------------------------------------------------------
def _hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)


def load_users():
    return load_signed(USERS_FILE, {})


def save_users(users):
    save_signed(USERS_FILE, users)


def authenticate(name, password):
    """Retorna (status, valor).
    status: ok | created | wrong | limit | locked | badname | weak | hardware
    (em "locked", o valor é o tempo restante em segundos)."""
    name = name.strip()
    key = name.lower()
    users = load_users()
    user = users.get(key)
    now = time.time()
    if user is None:
        if not USERNAME_RE.fullmatch(name):
            return "badname", ""
        if len(password) < MIN_PASSWORD:
            return "weak", ""
        common = sum(1 for u in users.values() if u.get("role") != "admin")
        if common >= MAX_ACCOUNTS:
            return "limit", name
        salt = os.urandom(16)
        users[key] = {
            "name": name, "role": "user",
            "salt": salt.hex(), "hash": _hash_password(password, salt).hex(),
            "hw": hardware.fingerprint(),   # a conta fica ligada ao processador, placa-mãe e placa de vídeo
        }
        save_users(users)
        return "created", name
    left = float(user.get("locked_until", 0) or 0) - now
    if left > 0:
        return "locked", int(left) + 1
    try:
        expected = bytes.fromhex(user["hash"])
        given = _hash_password(password, bytes.fromhex(user["salt"]))
    except (KeyError, ValueError):
        return "wrong", user.get("name", name)
    if hmac.compare_digest(expected, given):
        if not _bind_hardware(user, users):
            return "hardware", user["name"]
        if user.get("fails") or user.get("locked_until"):
            user["fails"] = 0
            user.pop("locked_until", None)
            save_users(users)
        return "ok", user["name"]
    user["fails"] = int(user.get("fails", 0) or 0) + 1
    if user["fails"] >= MAX_FAILS:
        user["fails"] = 0
        user["locked_until"] = now + LOCK_SECONDS
        save_users(users)
        log(f"Conta bloqueada por tentativas erradas: {user.get('name')}")
        return "locked", LOCK_SECONDS
    save_users(users)
    return "wrong", user["name"]


def _bind_hardware(user, users):
    """True se este computador é o da conta. Contas antigas (sem hardware salvo) passam a ficar ligadas
    a este computador no primeiro login. A conta admin do dono não é presa ao hardware."""
    if user.get("role") == "admin":
        return True
    current = hardware.fingerprint()
    stored = user.get("hw")
    empty = not isinstance(stored, dict) or not (stored.get("cpu") or stored.get("board") or stored.get("gpus"))
    if empty and (current.get("cpu") or current.get("board") or current.get("gpus")):
        # conta criada quando o hardware não pôde ser lido: liga agora, para não ficar livre para sempre
        user["hw"] = current; save_users(users)
        return True
    if empty:   # nem a conta nem esta leitura têm hardware: não tranca a pessoa
        return True
    return hardware.matches(stored, current)


def hardware_ok(user):
    """Para entrar sem senha ('manter conectado'): a conta precisa ser deste computador."""
    if not user or user.get("role") == "admin" or not isinstance(user.get("hw"), dict):
        return True
    return hardware.matches(user["hw"], hardware.fingerprint())


def get_user(name):
    return dict(load_users().get(name.strip().lower(), {"name": name, "role": "user"}))


# --- "Manter conectado": aviso assinado, preso ao usuário do Windows, válido por 7 dias ---
def save_remember(name):
    save_signed(REMEMBER_FILE, {"name": name, "exp": time.time() + REMEMBER_TTL, "nonce": secrets.token_hex(8)})


def clear_remember():
    try:
        REMEMBER_FILE.unlink()
    except OSError:
        pass


def load_remember():
    """Nome do usuário que pediu para continuar conectado (ou None se expirou/foi alterado)."""
    if not REMEMBER_FILE.exists():
        return None
    data = load_signed(REMEMBER_FILE, {})
    try:
        name = str(data.get("name", ""))
        user = load_users().get(name.strip().lower())
        if (not name or float(data.get("exp", 0)) < time.time() or user is None
                or float(user.get("locked_until", 0) or 0) > time.time()):
            clear_remember()
            return None
        return user.get("name", name)
    except (TypeError, ValueError):
        clear_remember()
        return None
