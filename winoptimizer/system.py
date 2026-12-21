"""Execução de programas do Windows (sem shell), log e leitura/gravação de JSON."""

import ctypes
import json
import os
import subprocess
import webbrowser
from datetime import datetime
from .config import (
    APP_DIR,
    SESSION,
    IS_WINDOWS,
    LOG_FILE,
    OFFICIAL_URLS,
    POWERSHELL_EXE,
    SYS32,
)


def log(message):
    try:
        APP_DIR.mkdir(parents=True, exist_ok=True)
        safe = str(message).replace("\r", " ").replace("\n", " ")[:500]
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().isoformat(timespec='seconds')}] {safe}\n")
    except OSError:
        pass


ACTIONS_FILE = APP_DIR / "actions.log"
PERMISSION_TEXT = "O Windows negou a permissão para esta alteração. Abra o WinOptimizer como administrador e tente de novo."


def friendly_error(exc):
    """Texto claro para o usuário; erros de permissão do Windows ganham uma explicação própria."""
    if isinstance(exc, PermissionError) or getattr(exc, "winerror", None) == 5:
        return PERMISSION_TEXT
    return str(exc)


def _account():
    """Conta logada agora (o histórico é separado por conta)."""
    return str(SESSION.get("name") or "").strip().lower().replace("\t", " ")


def log_action(text, ok=True):
    """Histórico do que a conta logada fez (aparece na aba Histórico só para essa conta)."""
    try:
        APP_DIR.mkdir(parents=True, exist_ok=True)
        safe = str(text).replace("\r", " ").replace("\n", " ").replace("\t", " ")[:300]
        if ACTIONS_FILE.exists() and ACTIONS_FILE.stat().st_size > 1_000_000:   # não cresce para sempre
            lines = ACTIONS_FILE.read_text(encoding="utf-8", errors="replace").splitlines()[-5000:]
            ACTIONS_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
        with open(ACTIONS_FILE, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat(timespec='seconds')}\t{'OK' if ok else 'ERRO'}\t{_account()}\t{safe}\n")
    except OSError:
        pass


def read_actions(limit=300):
    """Últimas ações da conta logada (mais recentes primeiro): lista de (data, ok, texto).
    Linhas antigas, gravadas antes do histórico ser separado por conta, ficam só com o admin."""
    try:
        lines = ACTIONS_FILE.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    me = _account()
    if not me:
        return []
    out = []
    for line in reversed(lines):
        parts = line.split("\t", 3)
        if len(parts) == 4:
            when, status, owner, text = parts
        elif len(parts) == 3:
            (when, status, text), owner = parts, ("admin" if SESSION.get("role") == "admin" else None)
            owner = me if owner else None
        else:
            continue
        if owner == me:
            out.append((when, status == "OK", text))
            if len(out) >= limit:
                break
    return out


def _resolve_exe(args):
    """Troca o nome simples de um programa do Windows pelo caminho absoluto em System32."""
    args = [str(a) for a in args]
    exe = args[0]
    if exe.lower() in ("powershell", "powershell.exe"):
        if POWERSHELL_EXE.exists():
            args[0] = str(POWERSHELL_EXE)
    elif "\\" not in exe and "/" not in exe:
        name = exe if exe.lower().endswith(".exe") else exe + ".exe"
        candidate = SYS32 / name
        if candidate.exists():
            args[0] = str(candidate)
    return args


def decode_output(data):
    """Texto de um programa do Windows: UTF-8, UTF-16 (sfc) ou a página OEM do prompt (cp850 no Brasil)."""
    if not data:
        return ""
    if isinstance(data, str):
        return data
    if b"\x00" in data[:64]:
        return data.decode("utf-16-le", errors="replace").replace("\ufeff", "")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        pass
    try:
        page = "cp%d" % ctypes.windll.kernel32.GetOEMCP()
        return data.decode(page, errors="replace")
    except Exception:
        return data.decode("cp850", errors="replace")


def run_command(args, timeout=90, check=False):
    """Executa comando sem shell e retorna (sucesso, stdout/stderr)."""
    try:
        p = subprocess.run(
            _resolve_exe(args), capture_output=True, timeout=timeout, shell=False,
            cwd=str(SYS32) if SYS32.exists() else None,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        output = decode_output(p.stdout) + decode_output(p.stderr)
        if check and p.returncode != 0:
            return False, output.strip() or f"Código de saída {p.returncode}"
        return p.returncode == 0, output.strip()
    except Exception as exc:
        return False, str(exc)


def run_powershell(script, timeout=120):
    return run_command(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
        timeout=timeout)


def launch(args):
    """Abre um programa/janela do Windows sem esperar por ele (sem shell)."""
    subprocess.Popen(_resolve_exe(args), shell=False, close_fds=True,
                     cwd=str(SYS32) if SYS32.exists() else None)


def open_official_url(sid):
    url = OFFICIAL_URLS.get(sid, "")
    if not url.startswith("https://"):
        raise RuntimeError("Endereço não autorizado.")
    if not webbrowser.open(url):
        raise RuntimeError("Não foi possível abrir o navegador.")


def is_admin():
    if not IS_WINDOWS:
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, type(default)) else default
    except (OSError, ValueError):
        return default


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(temp, path)


# ---------------------------------------------------------------------------
# ERROS INESPERADOS
# ---------------------------------------------------------------------------
ERROR_FILE = APP_DIR / "erros.log"
_crash_count = {"n": 0}


def record_crash(exc_type, exc, tb):
    """Grava um erro inesperado em erros.log e no Histórico. Retorna o texto curto do erro."""
    import traceback
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    try:
        APP_DIR.mkdir(parents=True, exist_ok=True)
        if ERROR_FILE.exists() and ERROR_FILE.stat().st_size > 200_000:
            ERROR_FILE.write_text("", encoding="utf-8")
        with open(ERROR_FILE, "a", encoding="utf-8") as fh:
            fh.write(f"=== {datetime.now():%Y-%m-%d %H:%M:%S} ===\n{text}\n")
    except OSError:
        pass
    short = f"{getattr(exc_type, '__name__', 'Erro')}: {exc}"[:200]
    try:
        log_action(f"Erro inesperado — {short}", False)
    except Exception:
        pass
    return short


def install_crash_handler(show):
    """Erros não tratados são gravados e o programa segue aberto. `show(texto)` avisa o usuário (no máximo 3 vezes)."""
    import sys
    import threading

    def handle(exc_type, exc, tb):
        if issubclass(exc_type, (KeyboardInterrupt, SystemExit)):
            return
        short = record_crash(exc_type, exc, tb)
        _crash_count["n"] += 1
        if _crash_count["n"] <= 3 and threading.current_thread() is threading.main_thread():
            try:
                show(short)
            except Exception:
                pass

    sys.excepthook = handle
    threading.excepthook = lambda a: handle(a.exc_type, a.exc_value, a.exc_traceback)
