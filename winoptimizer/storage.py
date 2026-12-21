"""Estado dos botões, presets, preferências e dados de restauração (arquivos assinados)."""

from .config import (
    PREFS,
    PREFS_FILE,
    RESTORE_FILE,
    TOGGLES_FILE,
)
from .appearance import SCHEMES, SKIN_KEYS
from .security import load_signed, save_signed
from .system import log
from .translations import LANGS


# ---------------------------------------------------------------------------
# BACKUP / RESTAURAÇÃO DE CONFIGURAÇÕES
# ---------------------------------------------------------------------------
import functools
import threading

# As otimizações rodam em tarefas paralelas e todas leem/gravam restore.json. Sem esta trava, duas opções
# ligadas ao mesmo tempo apagavam o backup uma da outra (e "Desfazer alterações" perdia o valor original).
RESTORE_LOCK = threading.RLock()


def restore_locked(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        with RESTORE_LOCK:
            return fn(*args, **kwargs)
    return wrapper


def load_restore():
    data = load_signed(RESTORE_FILE, {"registry": {}, "power_original": None})
    data.setdefault("registry", {})
    data.setdefault("power_original", None)
    data.setdefault("tasks", {})
    return data


def save_restore(data):
    save_signed(RESTORE_FILE, data)


# --- Estado dos botões liga/desliga (para continuarem como o usuário deixou) ---
# Cada conta do programa tem o seu próprio estado: o que uma conta liga ou desliga
# não aparece ligado/desligado em outra conta.
def _toggle_data():
    data = load_signed(TOGGLES_FILE, {})
    users = data.get("by_user")
    return users if isinstance(users, dict) else {}


def load_toggles(username=""):
    mine = _toggle_data().get(str(username).strip().lower(), {})
    if not isinstance(mine, dict):
        return {}
    return {k: v for k, v in mine.items() if isinstance(k, str) and isinstance(v, bool)}


def save_toggle(sid, value, username=""):
    users = _toggle_data()
    key = str(username).strip().lower()
    mine = users.get(key)
    if not isinstance(mine, dict):
        mine = users[key] = {}
    mine[sid] = bool(value)
    save_signed(TOGGLES_FILE, {"by_user": users})


def clear_toggles():
    """Zera o estado dos botões de todas as contas (usado depois de restaurar o Windows)."""
    save_signed(TOGGLES_FILE, {"by_user": {}})


# --- Preferências do programa (tema, idioma, cor, estilo, bandeja, menus recolhidos) ---
# Cada conta tem as suas. "device" guarda o visual da última conta usada, para a tela de login.
_PREF_DEFAULTS = {"theme": "dark", "lang": "pt", "accent": "roxo", "skin": "none", "tray": True, "onboarded": [], "nav_fechados": []}
_LOOK_KEYS = ("theme", "lang", "accent", "skin", "tray")


def _clean_prefs(data):
    prefs = {k: (list(v) if isinstance(v, list) else v) for k, v in _PREF_DEFAULTS.items()}
    if not isinstance(data, dict):
        return prefs
    if data.get("theme") in ("dark", "light"):
        prefs["theme"] = data["theme"]
    if data.get("lang") in LANGS:
        prefs["lang"] = data["lang"]
    if data.get("accent") in SCHEMES:
        prefs["accent"] = data["accent"]
    if data.get("skin") in SKIN_KEYS:
        prefs["skin"] = data["skin"]
    if isinstance(data.get("tray"), bool):
        prefs["tray"] = data["tray"]
    if isinstance(data.get("onboarded"), list):
        prefs["onboarded"] = [str(x) for x in data["onboarded"] if isinstance(x, str)][:50]
    if isinstance(data.get("nav_fechados"), list):
        prefs["nav_fechados"] = [str(x) for x in data["nav_fechados"] if isinstance(x, str)][:20]
    return prefs


def _prefs_file():
    data = load_signed(PREFS_FILE, {})
    if not isinstance(data, dict):
        data = {}
    if "by_user" not in data:   # formato antigo (um só para o computador): vira o visual da tela de login
        data = {"device": data, "by_user": {}}
    if not isinstance(data.get("by_user"), dict):
        data["by_user"] = {}
    return data


def load_prefs():
    """Visual da tela de login (o da última conta usada neste computador)."""
    return _clean_prefs(_prefs_file().get("device"))


def load_user_prefs(username):
    """Preferências da conta. Conta sem preferências ainda começa com o visual da tela de login."""
    data = _prefs_file()
    mine = data["by_user"].get(str(username).strip().lower())
    if isinstance(mine, dict):
        return _clean_prefs(mine)
    base = _clean_prefs(data.get("device"))
    base["nav_fechados"] = []; base["onboarded"] = []
    return base


def save_prefs():
    """Salva as preferências da conta logada (e o visual dela vira o da tela de login)."""
    from .config import SESSION
    try:
        data = _prefs_file()
        current = _clean_prefs(PREFS)
        data["device"] = {k: current[k] for k in _LOOK_KEYS}
        name = str(SESSION.get("name") or "").strip().lower()
        if name:
            data["by_user"][name] = current
        save_signed(PREFS_FILE, data)
    except Exception as exc:
        log(f"Não foi possível salvar as preferências: {exc}")
