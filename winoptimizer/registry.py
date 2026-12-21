"""Leitura e escrita segura do registro do Windows (só valores da lista permitida)."""

import winreg
from .config import REG_ALLOWLIST
from .storage import load_restore, restore_locked, save_restore


def _reg_allowed(root_name, subkey, name):
    return (str(root_name), str(subkey).lower(), str(name).lower()) in REG_ALLOWLIST


def registry_read(root, subkey, name, view=0):
    try:
        with winreg.OpenKey(root, subkey, 0, winreg.KEY_READ | view) as key:
            value, kind = winreg.QueryValueEx(key, name)
            if isinstance(value, (bytes, bytearray)):
                return {"exists": True, "value": bytes(value).hex(), "type": kind, "hex": True}
            return {"exists": True, "value": value, "type": kind}
    except OSError:
        return {"exists": False}


def _denied():
    from .system import PERMISSION_TEXT
    return PermissionError(PERMISSION_TEXT)


def registry_write(root, subkey, name, value, kind=winreg.REG_DWORD):
    try:
        with winreg.CreateKeyEx(root, subkey, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, name, 0, kind, value)
    except PermissionError as exc:
        raise _denied() from exc


def registry_delete(root, subkey, name):
    try:
        with winreg.OpenKey(root, subkey, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, name)
    except FileNotFoundError:
        pass
    except PermissionError as exc:
        raise _denied() from exc


@restore_locked
def backup_registry(key_id, root, subkey, name):
    """Salva o valor original apenas na primeira vez."""
    data = load_restore()
    if key_id not in data["registry"]:
        data["registry"][key_id] = {
            "root": "HKCU" if root == winreg.HKEY_CURRENT_USER else "HKLM",
            "subkey": subkey, "name": name,
            "original": registry_read(root, subkey, name),
        }
        save_restore(data)


@restore_locked
def set_registry_reversible(key_id, root, subkey, name, value, kind=winreg.REG_DWORD):
    root_name = "HKCU" if root == winreg.HKEY_CURRENT_USER else "HKLM"
    if not _reg_allowed(root_name, subkey, name):
        raise PermissionError(f"Alteração não autorizada no registro: {name}")
    backup_registry(key_id, root, subkey, name)
    registry_write(root, subkey, name, value, kind)


def _same(original, value):
    stored = original.get("value")
    if original.get("hex"):
        try:
            stored = bytes.fromhex(stored)
        except (TypeError, ValueError):
            return False
    return stored == value


@restore_locked
def toggle_registry(key_id, root, subkey, name, on_value, off_value, enabled, kind=winreg.REG_DWORD):
    """Liga grava `on_value`. Desliga devolve o valor que o Windows tinha antes do programa mexer
    (ou apaga o valor, se ele não existia), em vez de gravar um valor "contrário". Assim desligar uma
    opção não deixa políticas presas ("gerenciado pela sua organização") nem muda o padrão do Windows."""
    if enabled:
        set_registry_reversible(key_id, root, subkey, name, on_value, kind)
        return
    root_name = "HKCU" if root == winreg.HKEY_CURRENT_USER else "HKLM"
    if not _reg_allowed(root_name, subkey, name):
        raise PermissionError(f"Alteração não autorizada no registro: {name}")
    policy = "\\policies\\" in subkey.lower()
    data = load_restore()
    item = data["registry"].get(key_id)
    original = item.get("original") if isinstance(item, dict) else None
    if isinstance(original, dict):
        if not original.get("exists"):
            registry_delete(root, subkey, name)
        elif _same(original, on_value):   # já estava "ligado" antes do programa: desliga de verdade
            registry_write(root, subkey, name, off_value, kind)
        else:
            value = bytes.fromhex(original["value"]) if original.get("hex") else original["value"]
            registry_write(root, subkey, name, value, original.get("type", kind))
        data["registry"].pop(key_id, None)
        save_restore(data)
    elif policy:
        registry_delete(root, subkey, name)
    else:
        registry_write(root, subkey, name, off_value, kind)
