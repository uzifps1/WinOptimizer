"""As otimizações em si (apply_setting) e a restauração."""

import ctypes
import os
import re
import tempfile
import time
import winreg
from datetime import datetime
from pathlib import Path
from .appearance import T, Tf
from .config import (
    APP_DIR,
    APPX_APPS,
    GUID_RE,
    HKCU,
    HKLM,
    IS_WINDOWS,
    OFFICIAL_URLS,
    SYS32,
)
from .registry import (
    _reg_allowed,
    backup_registry,
    registry_delete,
    registry_read,
    registry_write,
    set_registry_reversible,
    toggle_registry,
)
from .storage import load_restore, restore_locked, save_restore
from .system import (
    is_admin,
    launch,
    load_json,
    log,
    open_official_url,
    run_command,
    run_powershell,
    save_json,
)
from .winapi import _spi_try, ANIMATIONINFO, broadcast_setting_change


def describe_restore(data=None):
    """Resumo do que o botão "Desfazer tudo" vai devolver ao Windows (contagens)."""
    data = data if data is not None else load_restore()
    tasks = data.get("tasks", {}) or {}
    info = {
        "registry": len(data.get("registry", {}) or {}),
        "power": bool(data.get("power_original")),
        "defrag": tasks.get("defrag") in ("enabled", "disabled"),
        "dns": tasks.get("dns") == "custom",
        "fso": len(tasks.get("fso_backup") or {}) + len(tasks.get("menu_delay_all") or {}),
        "xbox": bool(tasks.get("xbox_services")),
    }
    info["total"] = info["registry"] + info["fso"] + sum(1 for k in ("power", "defrag", "dns", "xbox") if info[k])
    return info


# ---- Menus instantâneos (todas as chaves MenuShowDelay) ----
_MSD_SUB = r"Control Panel\Desktop"


def _menu_delay_hives():
    """Perfis em HKEY_USERS que têm Control Panel\\Desktop (inclui .DEFAULT e o usuário atual)."""
    hives = []
    try:
        with winreg.OpenKey(winreg.HKEY_USERS, "") as root:
            i = 0
            while True:
                try:
                    name = winreg.EnumKey(root, i)
                except OSError:
                    break
                i += 1
                if name.lower().endswith("_classes"):
                    continue
                try:
                    with winreg.OpenKey(winreg.HKEY_USERS, name + "\\" + _MSD_SUB):
                        hives.append(name)
                except OSError:
                    pass
    except OSError:
        pass
    return hives


@restore_locked
def menu_delay_all(enabled):
    """Põe MenuShowDelay em 0 (ou volta ao 400 padrão) em todos os perfis do Windows."""
    data = load_restore()
    saved = data.setdefault("tasks", {}).setdefault("menu_delay_all", {})
    changed, failed = 0, 0
    for hive in _menu_delay_hives():
        path = hive + "\\" + _MSD_SUB
        try:
            if hive not in saved:
                saved[hive] = registry_read(winreg.HKEY_USERS, path, "MenuShowDelay")
                save_restore(data)
            with winreg.OpenKey(winreg.HKEY_USERS, path, 0, winreg.KEY_SET_VALUE) as key:
                winreg.SetValueEx(key, "MenuShowDelay", 0, winreg.REG_SZ, "0" if enabled else "400")
            changed += 1
        except OSError:
            failed += 1
    if not changed:
        raise PermissionError("Não foi possível alterar nenhuma chave MenuShowDelay. Abra o programa como administrador.")
    return changed, failed


def _menu_delay_all_restore(saved):
    errors = []
    for hive, original in (saved or {}).items():
        path = hive + "\\" + _MSD_SUB
        try:
            with winreg.OpenKey(winreg.HKEY_USERS, path, 0, winreg.KEY_SET_VALUE) as key:
                if original.get("exists"):
                    winreg.SetValueEx(key, "MenuShowDelay", 0, winreg.REG_SZ, str(original["value"]))
                else:
                    try:
                        winreg.DeleteValue(key, "MenuShowDelay")
                    except FileNotFoundError:
                        pass
        except OSError as exc:
            errors.append(f"MenuShowDelay ({hive}): {exc}")
    return errors


@restore_locked
def restore_all():
    if not IS_WINDOWS:
        raise RuntimeError("Esta função só funciona no Windows.")
    data = load_restore()
    errors = []
    for key_id, item in data.get("registry", {}).items():
        try:
            if item.get("root") not in ("HKCU", "HKLM") or not _reg_allowed(
                    item["root"], item["subkey"], item["name"]):
                errors.append(f"{key_id}: entrada ignorada (não reconhecida).")
                continue
            root = winreg.HKEY_CURRENT_USER if item["root"] == "HKCU" else winreg.HKEY_LOCAL_MACHINE
            original = item["original"]
            if original.get("exists"):
                value, kind = original["value"], original["type"]
                if original.get("hex"):
                    value = bytes.fromhex(value)
                valid = ((kind == winreg.REG_DWORD and isinstance(value, int) and 0 <= value <= 0xFFFFFFFF)
                         or (kind in (winreg.REG_SZ, winreg.REG_EXPAND_SZ) and isinstance(value, str))
                         or (kind == winreg.REG_QWORD and isinstance(value, int) and value >= 0)
                         or (kind == winreg.REG_MULTI_SZ and isinstance(value, list) and all(isinstance(x, str) for x in value))
                         or (kind == winreg.REG_BINARY and isinstance(value, bytes)))
                if not valid:
                    errors.append(f"{key_id}: valor ignorado (formato inesperado).")
                    continue
                registry_write(root, item["subkey"], item["name"], value, kind)
            else:
                registry_delete(root, item["subkey"], item["name"])
        except Exception as exc:
            errors.append(f"{key_id}: {exc}")
    original_plan = data.get("power_original")
    if original_plan and re.fullmatch(GUID_RE, str(original_plan)):
        ok, out = run_command(["powercfg", "/setactive", original_plan], timeout=30)
        if not ok:
            errors.append(f"Plano de energia: {out}")
    if data.get("tasks", {}).get("defrag") in ("enabled", "disabled"):
        ok, out = run_powershell(
            defrag_task_script(data["tasks"]["defrag"] == "enabled"), timeout=60)
        if not ok:
            errors.append(f"Desfragmentação agendada: {out[:200]}")
    if data.get("tasks", {}).get("dns") == "custom":
        ok, out = run_powershell(dns_script(None), timeout=60)
        if not ok:
            errors.append(f"DNS: {out[:200]}")
    for path, previous in (data.get("tasks", {}).get("fso_backup") or {}).items():
        try:
            _layers_write(path, previous or None)
        except Exception as exc:
            errors.append(f"Tela cheia ({os.path.basename(str(path))}): {exc}")
    saved_services = data.get("tasks", {}).get("xbox_services")
    if isinstance(saved_services, dict) and saved_services:
        ok, out = run_powershell(xbox_services_script(saved_services), timeout=60)
        if not ok:
            errors.append(f"Serviços do Xbox: {out[:200]}")
    errors += _menu_delay_all_restore(data.get("tasks", {}).get("menu_delay_all"))
    broadcast_setting_change("ImmersiveColorSet")
    if not errors:
        save_restore({"registry": {}, "power_original": None, "tasks": {}})
    return errors


# ---------------------------------------------------------------------------
# IMPLEMENTAÇÃO DAS OTIMIZAÇÕES
# ---------------------------------------------------------------------------
def clean_directory(path, older_than_days=2):
    """Remove arquivos antigos de uma pasta temporária; ignora arquivos bloqueados."""
    path = Path(path)
    removed = 0
    bytes_removed = 0
    failures = 0
    if not path.exists():
        return removed, bytes_removed, failures
    cutoff = time.time() - older_than_days * 86400
    for root, dirs, files in os.walk(path, topdown=False):
        for filename in files:
            file_path = Path(root) / filename
            try:
                if file_path.stat().st_mtime > cutoff:
                    continue
                size = file_path.stat().st_size
                file_path.unlink()
                removed += 1
                bytes_removed += size
            except (OSError, PermissionError):
                failures += 1
        for dirname in dirs:
            folder = Path(root) / dirname
            try:
                folder.rmdir()
            except OSError:
                pass
    return removed, bytes_removed, failures


def empty_recycle_bin():
    flags = 0x00000001 | 0x00000002 | 0x00000004
    result = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, flags)
    # 0 = sucesso; 0x80070002 costuma significar que a Lixeira já estava vazia
    if result not in (0, 0x80070002):
        raise OSError(f"Falha ao esvaziar a Lixeira (HRESULT 0x{result & 0xffffffff:08X}).")


def create_restore_point():
    """Cria um ponto de restauração (exige administrador e Proteção do Sistema)."""
    sub = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\SystemRestore"
    name = "SystemRestorePointCreationFrequency"
    original = registry_read(winreg.HKEY_LOCAL_MACHINE, sub, name)
    # Por padrão o Windows só permite 1 ponto a cada 24h; liberamos temporariamente.
    registry_write(winreg.HKEY_LOCAL_MACHINE, sub, name, 0)
    try:
        drive = os.environ.get("SystemDrive", "C:") + "\\"
        if not re.fullmatch(r"[A-Za-z]:\\", drive):
            drive = "C:\\"
        description = f"WinOptimizer {datetime.now():%d-%m-%Y %H:%M}"
        script = (
            f"Enable-ComputerRestore -Drive '{drive}' -ErrorAction SilentlyContinue; "
            f"Checkpoint-Computer -Description '{description}' "
            "-RestorePointType MODIFY_SETTINGS -ErrorAction Stop"
        )
        ok, out = run_powershell(script, timeout=300)
    finally:
        try:
            if original.get("exists"):
                registry_write(winreg.HKEY_LOCAL_MACHINE, sub, name, original["value"], original["type"])
            else:
                registry_delete(winreg.HKEY_LOCAL_MACHINE, sub, name)
        except Exception as exc:
            log(f"Não foi possível restaurar a frequência de pontos: {exc}")
    if not ok:
        raise RuntimeError("Não foi possível criar o ponto de restauração. "
                           "Verifique se a Proteção do Sistema está ativada. " + out[:250])
    return description


def clear_event_logs():
    script = (
        "$c=0;$f=0;"
        "foreach($l in (Get-WinEvent -ListLog * -ErrorAction SilentlyContinue)){"
        "try{[System.Diagnostics.Eventing.Reader.EventLogSession]::GlobalSession.ClearLog($l.LogName);$c++}"
        "catch{$f++}};"
        "\"$c|$f\""
    )
    ok, out = run_powershell(script, timeout=300)
    match = re.search(r"(\d+)\|(\d+)", out)
    if not match:
        raise RuntimeError(out[:250] or "Não foi possível limpar os logs.")
    return int(match.group(1)), int(match.group(2))


def get_power_plans():
    ok, output = run_command(["powercfg", "/list"], timeout=20)
    if not ok:
        raise RuntimeError(output)
    plans = {}
    for line in output.splitlines():
        if "GUID" in line and ":" in line:
            try:
                guid = line.split(":")[1].split("(")[0].strip()
                label = line.split("(")[-1].split(")")[0].strip()
                plans[label.lower()] = guid
            except Exception:
                continue
    return plans


@restore_locked
def apply_power_plan(name):
    plans = get_power_plans()
    aliases = {
        "equilibrado": ("equilibrado", "balanced"),
        "alto desempenho": ("alto desempenho", "high performance"),
        "economia de energia": ("economia de energia", "power saver"),
    }
    selected = None
    for alias in aliases[name]:
        selected = next((guid for label, guid in plans.items() if alias in label), None)
        if selected:
            break
    if not selected:
        if name == "alto desempenho":
            ok, out = run_command(["powercfg", "-duplicatescheme", "SCHEME_MIN"], timeout=30)
            if ok:
                match = re.search(GUID_RE, out)
                selected = match.group(0) if match else None
        if not selected:
            raise RuntimeError(f"Plano '{name}' não encontrado neste Windows.")
    data = load_restore()
    if not data.get("power_original"):
        ok, out = run_command(["powercfg", "/getactivescheme"], timeout=20)
        match = re.search(GUID_RE, out)
        if ok and match:
            data["power_original"] = match.group(0)
            save_restore(data)
    ok, out = run_command(["powercfg", "/setactive", selected], timeout=30)
    if not ok:
        raise RuntimeError(out)


_GAMES_TASK = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games"
_SEARCH_SETTINGS = r"Software\Microsoft\Windows\CurrentVersion\SearchSettings"
_SEARCH_KEY = r"Software\Microsoft\Windows\CurrentVersion\Search"
_EXPLORER_ADV = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"


# Opções guardadas no registro: o estado real do Windows vale mais que o arquivo salvo.
_REG_STATE = {
    "wu_disable": ("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU", "NoAutoUpdate", 1),
    "onedrive_disable": ("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\OneDrive", "DisableFileSyncNGSC", 1),
    "notif_disable": ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\PushNotifications", "ToastEnabled", 0),
    "delivery_opt": ("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\DeliveryOptimization", "DODownloadMode", 0),
    "widgets": ("HKLM", r"SOFTWARE\Policies\Microsoft\Dsh", "AllowNewsAndInterests", 0),
    "web_search": ("HKCU", r"Software\Policies\Microsoft\Windows\Explorer", "DisableSearchBoxSuggestions", 1),
    "search_highlights": ("HKCU", _SEARCH_SETTINGS, "IsDynamicSearchBoxEnabled", 0),
    "search_history": ("HKCU", _SEARCH_SETTINGS, "IsDeviceSearchHistoryEnabled", 0),
    "search_cloud": ("HKCU", _SEARCH_SETTINGS, "IsAADCloudSearchEnabled", 0),
    "search_icon": ("HKCU", _SEARCH_KEY, "SearchboxTaskbarMode", 1),
    "start_recent": ("HKCU", _EXPLORER_ADV, "Start_TrackDocs", 0),
    "start_most_used": ("HKCU", _EXPLORER_ADV, "Start_TrackProgs", 0),
    "start_recs": ("HKCU", _EXPLORER_ADV, "Start_IrisRecommendations", 0),
    "gpu_priority": ("HKLM", _GAMES_TASK, "Priority", 6),
    "xbox_gamebar": ("HKCU", r"Software\Microsoft\GameBar", "UseNexusForGameBarEnabled", 0),
    "xbox_recording": ("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\GameDVR", "AllowGameDVR", 0),
    "edge_boost": ("HKLM", r"SOFTWARE\Policies\Microsoft\Edge", "StartupBoostEnabled", 0),
}


def actual_state(sid):
    """True/False conforme o registro; None se não for possível saber (usa o estado salvo)."""
    spec = _REG_STATE.get(sid)
    if not spec or not IS_WINDOWS:
        return None
    root_name, sub, name, on_value = spec
    info = registry_read(winreg.HKEY_CURRENT_USER if root_name == "HKCU" else winreg.HKEY_LOCAL_MACHINE, sub, name)
    if not info.get("exists"):
        return False
    return info.get("value") == on_value


DEFRAG_PATH = r"\Microsoft\Windows\Defrag" + "\\"


DEFRAG_NAME = "ScheduledDefrag"


def defrag_task_script(enable):
    verb = "Enable" if enable else "Disable"
    return (f"{verb}-ScheduledTask -TaskPath '{DEFRAG_PATH}' -TaskName '{DEFRAG_NAME}' "
            "-ErrorAction Stop | Out-Null")


@restore_locked
def set_defrag_task(enable):
    """Liga/desliga a tarefa agendada de desfragmentação, guardando o estado original."""
    data = load_restore()
    if "defrag" not in data["tasks"]:
        ok, out = run_powershell(
            f"(Get-ScheduledTask -TaskPath '{DEFRAG_PATH}' -TaskName '{DEFRAG_NAME}' "
            "-ErrorAction Stop).State", timeout=30)
        if ok and out:
            data["tasks"]["defrag"] = "disabled" if out.strip().lower() == "disabled" else "enabled"
            save_restore(data)
    ok, out = run_powershell(defrag_task_script(enable), timeout=60)
    if not ok:
        raise RuntimeError(out[:250] or "Não foi possível alterar a tarefa de desfragmentação.")



# ---------------------------------------------------------------------------
# LIMPEZAS EXTRAS E CÁLCULO DE ESPAÇO
# ---------------------------------------------------------------------------
def fmt_size(num_bytes):
    if num_bytes >= 1024 ** 3:
        return f"{num_bytes / 1024 ** 3:.1f} GB"
    return f"{num_bytes / 1048576:.0f} MB"


def folder_size(path, older_than_days=0):
    """Soma o tamanho dos arquivos de uma pasta (só os mais antigos que X dias, se pedido)."""
    path = Path(path)
    if not path.exists():
        return 0
    cutoff = time.time() - older_than_days * 86400
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                st = (Path(root) / name).stat()
                if older_than_days and st.st_mtime > cutoff:
                    continue
                total += st.st_size
            except OSError:
                pass
    return total


def _windir():
    return Path(os.environ.get("WINDIR", r"C:\Windows"))


def browser_cache_paths():
    """Pastas de cache (só cache) do Chrome, Edge e Firefox."""
    local = os.environ.get("LOCALAPPDATA", "")
    if not local:
        return []
    paths = []
    for vendor in (Path(local) / "Google" / "Chrome" / "User Data", Path(local) / "Microsoft" / "Edge" / "User Data"):
        if vendor.exists():
            for profile in vendor.iterdir():
                if profile.name == "Default" or profile.name.startswith("Profile "):
                    for sub in ("Cache", "Code Cache", "GPUCache"):
                        paths.append(profile / sub)
    firefox = Path(local) / "Mozilla" / "Firefox" / "Profiles"
    if firefox.exists():
        paths += [p / "cache2" for p in firefox.iterdir()]
    return paths


def wu_cache_path():
    return _windir() / "SoftwareDistribution" / "Download"


def crash_paths():
    programdata = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData"))
    return [_windir() / "Minidump", programdata / "Microsoft" / "Windows" / "WER" / "ReportArchive",
            programdata / "Microsoft" / "Windows" / "WER" / "ReportQueue"]


def estimate_cleanup():
    """Quanto cada limpeza liberaria agora (nada é apagado). Retorna [(rótulo, bytes)]."""
    local = os.environ.get("LOCALAPPDATA", "")
    temp = folder_size(tempfile.gettempdir(), 2)
    cache = sum(folder_size(Path(local).joinpath(*p), 2) for p in (
        ("Microsoft", "Windows", "INetCache"), ("Microsoft", "Windows", "Explorer"), ("CrashDumps",))) if local else 0
    browsers = sum(folder_size(p) for p in browser_cache_paths())
    wu = folder_size(wu_cache_path())
    crash = sum(folder_size(p) for p in crash_paths())
    dump = _windir() / "MEMORY.DMP"
    try:
        crash += dump.stat().st_size if dump.exists() else 0
    except OSError:
        pass
    return [("Temporários", temp), ("Cache do usuário", cache), ("Navegadores", browsers),
            ("Windows Update", wu), ("Relatórios de falhas", crash)]


def _clean_paths(paths, older_than_days=0):
    count = size = fails = 0
    for path in paths:
        n, b, f = clean_directory(path, older_than_days)
        count += n; size += b; fails += f
    return count, size, fails


def _running_services(names):
    """Para os serviços (da lista fixa) que estiverem rodando e devolve os que foram parados."""
    names = [n for n in names if n in ("wuauserv", "bits")]
    script = ("foreach($n in " + ",".join(f"'{n}'" for n in names) + "){ "
              "$s=Get-Service $n -ErrorAction SilentlyContinue; "
              "if($s -and $s.Status -eq 'Running'){ Stop-Service $n -Force -ErrorAction SilentlyContinue; Write-Output $n } }")
    ok, out = run_powershell(script, timeout=90)
    return [n for n in out.split() if n in names]


def _start_services(names):
    names = [n for n in names if n in ("wuauserv", "bits")]
    if names:
        run_powershell("; ".join(f"Start-Service {n} -ErrorAction SilentlyContinue" for n in names), timeout=90)


DNS_SERVERS = {"dns_cloudflare": ("1.1.1.1", "1.0.0.1"), "dns_google": ("8.8.8.8", "8.8.4.4")}
_ADAPTERS = "Get-NetAdapter -Physical | Where-Object { $_.Status -eq 'Up' } | ForEach-Object { "


def dns_script(servers=None):
    """Script que define (ou volta ao automático) o DNS das conexões ativas. Só usa endereços fixos."""
    if servers:
        assert all(re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", s) for s in servers)
        quoted = ",".join(f"'{s}'" for s in servers)
        return _ADAPTERS + f"Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ServerAddresses ({quoted}) }}"
    return _ADAPTERS + "Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ResetServerAddresses }"


@restore_locked
def set_dns(sid, enabled):
    data = load_restore()
    if enabled:
        ok, out = run_powershell(dns_script(DNS_SERVERS[sid]), timeout=60)
        if not ok:
            raise RuntimeError(out[:250] or "Não foi possível alterar o DNS.")
        data["tasks"]["dns"] = "custom"
        save_restore(data)
    else:
        ok, out = run_powershell(dns_script(None), timeout=60)
        if not ok:
            raise RuntimeError(out[:250] or "Não foi possível restaurar o DNS.")
        data["tasks"].pop("dns", None)
        save_restore(data)


# ---------------------------------------------------------------------------
# MICROSOFT TEAMS E SERVIÇOS DO XBOX
# ---------------------------------------------------------------------------
# Script fixo (nenhum dado digitado pelo usuário entra nele).
_TEAMS_PS = " ".join([
    r"$ErrorActionPreference='SilentlyContinue';",
    r"$n=0;",
    r"Get-Process -Name 'Teams','ms-teams','msteams' | Stop-Process -Force;",
    r"foreach($p in 'MSTeams','MicrosoftTeams'){",
    r"foreach($x in @(Get-AppxPackage -AllUsers -Name $p)){ Remove-AppxPackage -Package $x.PackageFullName -AllUsers; $n++ } };",
    r"foreach($x in @(Get-AppxProvisionedPackage -Online | Where-Object { $_.DisplayName -in 'MSTeams','MicrosoftTeams' })){",
    r"Remove-AppxProvisionedPackage -Online -PackageName $x.PackageName | Out-Null };",
    r"$u=Join-Path $env:LOCALAPPDATA 'Microsoft\Teams\Update.exe';",
    r"if(Test-Path $u){ Start-Process -FilePath $u -ArgumentList '--uninstall','-s' -Wait; $n++ };",
    r"$k=Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',"
    r"'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*' "
    r"| Where-Object { $_.DisplayName -eq 'Teams Machine-Wide Installer' };",
    r"foreach($i in @($k)){ if($i.PSChildName -match '^\{[0-9A-Fa-f-]{36}\}$'){",
    r"Start-Process -FilePath msiexec.exe -ArgumentList '/x',$i.PSChildName,'/qn','/norestart' -Wait; $n++ } };",
    r"Write-Output ('TEAMS|'+$n)",
])


def remove_teams():
    ok, out = run_powershell(_TEAMS_PS, timeout=600)
    match = re.search(r"TEAMS\|(\d+)", out or "")
    if not match:
        raise RuntimeError((out or "Não foi possível remover o Microsoft Teams.")[:250])
    count = int(match.group(1))
    if count == 0:
        return T("O Microsoft Teams não foi encontrado neste computador (talvez já tenha sido removido).")
    return Tf("Microsoft Teams removido ({n} componente(s)).", n=count)


XBOX_SERVICES = ("XblAuthManager", "XblGameSave", "XboxGipSvc", "XboxNetApiSvc")
_START_TYPES = ("Automatic", "Manual", "Disabled")


def xbox_services_script(types):
    """Script que define o tipo de inicialização dos serviços do Xbox (só nomes e tipos da lista fixa)."""
    parts = []
    for name in XBOX_SERVICES:
        kind = types.get(name, "Manual")
        if kind not in _START_TYPES:
            kind = "Manual"
        parts.append(f"if(Get-Service -Name '{name}' -ErrorAction SilentlyContinue){{ "
                     + ("Stop-Service -Name '%s' -Force -ErrorAction SilentlyContinue; " % name if kind == "Disabled" else "")
                     + f"Set-Service -Name '{name}' -StartupType {kind} -ErrorAction Stop }}")
    return "; ".join(parts)


@restore_locked
def set_xbox_services(disable):
    data = load_restore()
    if disable:
        if not data["tasks"].get("xbox_services"):
            ok, out = run_powershell(
                "foreach($n in " + ",".join(f"'{n}'" for n in XBOX_SERVICES) + "){ "
                "$s=Get-Service -Name $n -ErrorAction SilentlyContinue; "
                "if($s){ Write-Output ($n+'|'+$s.StartType) } }", timeout=30)
            original = {}
            for line in (out or "").splitlines():
                name, _, kind = line.strip().partition("|")
                if name in XBOX_SERVICES and kind in _START_TYPES:
                    original[name] = kind
            if original:
                data["tasks"]["xbox_services"] = original
                save_restore(data)
        ok, out = run_powershell(xbox_services_script({n: "Disabled" for n in XBOX_SERVICES}), timeout=90)
        if not ok:
            raise RuntimeError(out[:250] or "Não foi possível desativar os serviços do Xbox.")
    else:
        saved = data["tasks"].get("xbox_services") or {}
        ok, out = run_powershell(xbox_services_script(saved), timeout=90)
        if not ok:
            raise RuntimeError(out[:250] or "Não foi possível reativar os serviços do Xbox.")
        data["tasks"].pop("xbox_services", None)
        save_restore(data)


# ---------------------------------------------------------------------------
# OTIMIZAÇÕES DE TELA CHEIA (por jogo) E REMOÇÃO DE APPS PRÉ-INSTALADOS
# ---------------------------------------------------------------------------
_LAYERS = r"Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers"
_FSO_FLAG = "DISABLEDXMAXIMIZEDWINDOWEDMODE"


def _layers_read():
    """{caminho do programa: flags de compatibilidade} de todos os programas com ajustes."""
    result = {}
    if not IS_WINDOWS:
        return result
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _LAYERS, 0, winreg.KEY_READ) as key:
            index = 0
            while True:
                try:
                    name, value, kind = winreg.EnumValue(key, index)
                except OSError:
                    break
                index += 1
                if kind == winreg.REG_SZ and isinstance(value, str):
                    result[name] = value
    except OSError:
        pass
    return result


def _layers_write(path, data):
    """Grava (ou apaga, se data for None) as flags de compatibilidade de um programa."""
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, _LAYERS, 0, winreg.KEY_SET_VALUE) as key:
        if data is None:
            try:
                winreg.DeleteValue(key, path)
            except FileNotFoundError:
                pass
        else:
            winreg.SetValueEx(key, path, 0, winreg.REG_SZ, data)


def _exe_path_ok(path, must_exist):
    text = str(path)
    if not text or len(text) > 520 or any(ord(ch) < 32 for ch in text) or not text.lower().endswith(".exe"):
        return False
    if not os.path.isabs(text):
        return False
    if must_exist:
        if not os.path.isfile(text):
            return False
        windir = os.path.normcase(os.environ.get("SystemRoot", r"C:\Windows")) + os.sep
        if os.path.normcase(text).startswith(windir):
            return False
    return True


def fso_list():
    """Jogos/programas que já estão com as otimizações de tela cheia desativadas."""
    return sorted(p for p, flags in _layers_read().items() if _FSO_FLAG in flags.split())


@restore_locked
def fso_set(path, disable):
    """Desativa (disable=True) ou reativa as otimizações de tela cheia de um programa."""
    path = os.path.normpath(str(path))
    if not _exe_path_ok(path, must_exist=bool(disable)):
        raise ValueError("Escolha o arquivo .exe de um jogo (fora da pasta do Windows).")
    current = _layers_read().get(path)
    tokens = current.split() if current else []
    data = load_restore()
    backup = data["tasks"].setdefault("fso_backup", {})
    if path not in backup:
        backup[path] = current or ""
        save_restore(data)
    others = [t for t in tokens if t != "~" and t != _FSO_FLAG]
    if disable:
        new = " ".join(["~"] + others + [_FSO_FLAG])
    else:
        new = " ".join(["~"] + others) if others else None
    _layers_write(path, new)
    return T("Otimizações de tela cheia desativadas para este jogo.") if disable \
        else T("Otimizações de tela cheia reativadas para este jogo.")


_APPX_NAME = re.compile(r"^[A-Za-z0-9.*]+$")


def appx_installed():
    """Nomes dos pacotes (da lista permitida) que estão instalados neste usuário."""
    ok, out = run_powershell("Get-AppxPackage | ForEach-Object { $_.Name }", timeout=90)
    if not ok:
        raise RuntimeError((out or "Não foi possível listar os aplicativos.")[:250])
    names = {line.strip().lower() for line in (out or "").splitlines() if line.strip()}
    found = []
    for package, _label, _desc in APPX_APPS:
        prefix = package.rstrip("*").lower()
        if (package.endswith("*") and any(n.startswith(prefix) for n in names)) or package.lower() in names:
            found.append(package)
    return found


_REMOVED_FILE = APP_DIR / "removed_apps.json"
_PFN = re.compile(r"^[A-Za-z0-9._-]{3,120}$")


def appx_removed_record():
    """Apps que o usuário removeu por aqui: {pacote: nome de família (usado para abrir a Microsoft Store)}."""
    data = load_json(_REMOVED_FILE, {})
    allowed = {p for p, _l, _d in APPX_APPS}
    return {k: v for k, v in data.items() if k in allowed and isinstance(v, str)} if isinstance(data, dict) else {}


def appx_remove(packages):
    """Remove os pacotes escolhidos (só nomes da lista permitida). Retorna {pacote: ok|fail|skip}."""
    allowed = {p for p, _l, _d in APPX_APPS}
    chosen = [p for p in packages if p in allowed and _APPX_NAME.fullmatch(p)]
    if not chosen:
        return {}
    names = ",".join(f"'{p}'" for p in chosen)
    script = ("$ErrorActionPreference='SilentlyContinue'; foreach($n in " + names + "){ "
              "$p=@(Get-AppxPackage -Name $n); if($p.Count -eq 0){ Write-Output ('SKIP|'+$n); continue }; "
              "$fam=$p[0].PackageFamilyName; "
              "foreach($x in $p){ Remove-AppxPackage -Package $x.PackageFullName }; "
              "if(@(Get-AppxPackage -Name $n).Count -eq 0){ Write-Output ('OK|'+$n+'|'+$fam) } else { Write-Output ('FAIL|'+$n) } }")
    ok, out = run_powershell(script, timeout=900)
    result = {}
    record = appx_removed_record()
    for line in (out or "").splitlines():
        status, _, rest = line.strip().partition("|")
        name, _, family = rest.partition("|")
        if status in ("OK", "FAIL", "SKIP") and name in allowed:
            result[name] = status.lower()
            if status == "OK" and _PFN.fullmatch(family):
                record[name] = family
    if any(v == "ok" for v in result.values()):
        save_json(_REMOVED_FILE, record)
    return result


def appx_reinstall(package):
    """Reinstala um app removido por aqui. Retorna "ok" (voltou), "store" (abriu a Microsoft Store) ou "fail"."""
    record = appx_removed_record()
    if package not in record or not _APPX_NAME.fullmatch(package):
        return "fail"
    # 1) registra de novo os arquivos que o Windows ainda guarda (rápido e sem internet)
    script = ("$ErrorActionPreference='SilentlyContinue'; $n='" + package + "'; "
              "foreach($x in @(Get-AppxPackage -AllUsers -Name $n)){ if($x.InstallLocation){ "
              "Add-AppxPackage -DisableDevelopmentMode -Register ($x.InstallLocation+'\\AppXManifest.xml') } }; "
              "if(@(Get-AppxPackage -Name $n).Count -gt 0){ Write-Output 'OK' } else { Write-Output 'NO' }")
    ok, out = run_powershell(script, timeout=300)
    if "OK" in (out or "").split():
        data = appx_removed_record(); data.pop(package, None); save_json(_REMOVED_FILE, data)
        return "ok"
    # 2) os arquivos não estão mais no PC: abre a página do app na Microsoft Store
    family = record[package]
    if IS_WINDOWS and _PFN.fullmatch(family):
        try:
            os.startfile("ms-windows-store://pdp/?PFN=" + family)
            return "store"
        except OSError:
            return "fail"
    return "fail"


def apply_setting(setting, enabled):
    """Aplica uma configuração (erros de permissão do Windows viram uma mensagem clara)."""
    try:
        return _apply_setting(setting, enabled)
    except PermissionError as exc:
        from .system import PERMISSION_TEXT
        raise PermissionError(PERMISSION_TEXT) from exc


def _apply_setting(setting, enabled):
    """Aplica uma configuração. Retorna descrição objetiva do resultado."""
    if not IS_WINDOWS:
        raise RuntimeError("As otimizações só podem ser executadas no Windows 10/11.")

    # ---------------- Proteção ----------------
    if setting == "restore_point":
        if enabled:
            description = create_restore_point()
            return f"Ponto de restauração criado: {description}."
        return "Nenhum ponto de restauração foi criado."

    if setting == "open_restore":
        launch(["rstrui.exe"])
        return "Restauração do Sistema aberta."

    # ---------------- Limpeza ----------------
    if setting == "temp":
        paths = [Path(tempfile.gettempdir())]
        windows_temp = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Temp"
        if windows_temp.exists() and is_admin():
            paths.append(windows_temp)
        total_files = total_bytes = failures = 0
        for path in paths:
            n, b, f = clean_directory(path, 2)
            total_files += n
            total_bytes += b
            failures += f
        return f"{total_files} arquivos removidos, {total_bytes / 1048576:.1f} MB liberados; {failures} ignorados."

    if setting == "cache":
        local = os.environ.get("LOCALAPPDATA", "")
        cache_paths = [
            Path(local) / "Temp",
            Path(local) / "Microsoft" / "Windows" / "INetCache",
            Path(local) / "Microsoft" / "Windows" / "Explorer",  # miniaturas
            Path(local) / "CrashDumps",
        ]
        count = size = fails = 0
        for path in cache_paths:
            if not local:
                break
            n, b, f = clean_directory(path, 2)
            count += n
            size += b
            fails += f
        return f"{count} arquivos removidos, {size / 1048576:.1f} MB liberados; {fails} ignorados."

    if setting == "logs":
        if enabled:
            cleared, failed = clear_event_logs()
            return f"{cleared} logs de eventos apagados; {failed} protegidos pelo Windows foram ignorados."
        return "Os logs não foram alterados."

    if setting == "recycle":
        if enabled:
            empty_recycle_bin()
            return "Lixeira esvaziada."
        return "A Lixeira não foi alterada."

    if setting == "disk_cleanup":
        letter = os.environ.get("SystemDrive", "C:")[:1].upper()
        if not letter.isalpha():
            letter = "C"
        launch(["cleanmgr.exe", "/d", letter])
        return "Limpeza de Disco aberta."

    if setting == "dns":
        if enabled:
            ok, out = run_command(["ipconfig", "/flushdns"], timeout=30)
            if not ok:
                raise RuntimeError(out or "Não foi possível limpar o cache DNS.")
            return "Cache DNS limpo."
        return "Nenhuma alteração."

    if setting == "scan_cleanup":
        items = estimate_cleanup()
        total = sum(b for _, b in items)
        if total == 0:
            return T("Nada a limpar agora.")
        parts = ", ".join(f"{T(name)} {fmt_size(b)}" for name, b in items if b > 0)
        return Tf("Espaço liberável: {items}. Total: {total}.", items=parts, total=fmt_size(total))

    if setting == "browser_cache":
        count, size, fails = _clean_paths(browser_cache_paths(), 0)
        return Tf("Limpeza concluída: {size} liberados; {n} arquivos em uso foram ignorados.", size=fmt_size(size), n=fails)

    if setting == "crash_files":
        count, size, fails = _clean_paths(crash_paths(), 0)
        dump = _windir() / "MEMORY.DMP"
        try:
            if dump.exists():
                size += dump.stat().st_size
                dump.unlink()
        except OSError:
            fails += 1
        return Tf("Limpeza concluída: {size} liberados; {n} arquivos em uso foram ignorados.", size=fmt_size(size), n=fails)

    if setting == "wu_cache":
        stopped = _running_services(("wuauserv", "bits"))
        try:
            count, size, fails = _clean_paths([wu_cache_path()], 0)
        finally:
            _start_services(stopped)
        return Tf("Limpeza concluída: {size} liberados; {n} arquivos em uso foram ignorados.", size=fmt_size(size), n=fails)

    if setting == "dism_cleanup":
        if not enabled:
            return "Nenhuma alteração."
        ok, out = run_command(["dism.exe", "/Online", "/Cleanup-Image", "/StartComponentCleanup"], timeout=1800)
        if not ok:
            raise RuntimeError((out or "Falha na limpeza de componentes.")[:250])
        return T("Limpeza de componentes concluída.")

    # ---------------- Rede ----------------
    if setting in DNS_SERVERS:
        set_dns(setting, enabled)
        if enabled:
            return T("DNS da Cloudflare ativado nas conexões ativas.") if setting == "dns_cloudflare" \
                else T("DNS do Google ativado nas conexões ativas.")
        return T("DNS automático restaurado.")

    if setting == "net_reset":
        if not enabled:
            return "Nenhuma alteração."
        errors = []
        for args in (["netsh", "winsock", "reset"], ["netsh", "int", "ip", "reset"], ["ipconfig", "/flushdns"]):
            ok, out = run_command(args, timeout=60)
            if not ok:
                errors.append(out[:120])
        if errors:
            raise RuntimeError(" | ".join(errors))
        return T("Rede reiniciada. Reinicie o computador para concluir.")

    if setting == "delivery_opt":
        sub = r"SOFTWARE\Policies\Microsoft\Windows\DeliveryOptimization"
        toggle_registry("delivery_mode", HKLM, sub, "DODownloadMode", 0, 1, enabled)
        return T("Compartilhamento de atualizações desativado.") if enabled else T("Compartilhamento de atualizações reativado.")

    # ---------------- Extras ----------------
    if setting == "widgets":
        sub = r"SOFTWARE\Policies\Microsoft\Dsh"
        toggle_registry("widgets_policy", HKLM, sub, "AllowNewsAndInterests", 0, 1, enabled)
        return T("Widgets e Notícias desativados. Pode ser preciso sair e entrar de novo no Windows.") if enabled \
            else T("Widgets e Notícias reativados.")

    if setting == "web_search":
        sub = r"Software\Policies\Microsoft\Windows\Explorer"
        toggle_registry("web_search_policy", HKCU, sub, "DisableSearchBoxSuggestions", 1, 0, enabled)
        toggle_registry("web_search_bing", HKCU, _SEARCH_KEY, "BingSearchEnabled", 0, 1, enabled)
        return T("Pesquisa do menu Iniciar sem sugestões da web.") if enabled else T("Sugestões da web reativadas.")

    # ---------------- Pesquisa e Iniciar ----------------
    if setting == "search_highlights":
        toggle_registry("search_highlights", HKCU, _SEARCH_SETTINGS, "IsDynamicSearchBoxEnabled", 0, 1, enabled)
        return T("Destaques da pesquisa desativados. Se ainda aparecerem, saia e entre de novo no Windows.") if enabled \
            else T("Destaques da pesquisa reativados.")

    if setting == "search_history":
        toggle_registry("search_history", HKCU, _SEARCH_SETTINGS, "IsDeviceSearchHistoryEnabled", 0, 1, enabled)
        return T("Histórico de pesquisa neste PC desativado.") if enabled else T("Histórico de pesquisa reativado.")

    if setting == "search_cloud":
        toggle_registry("search_cloud_aad", HKCU, _SEARCH_SETTINGS, "IsAADCloudSearchEnabled", 0, 1, enabled)
        toggle_registry("search_cloud_msa", HKCU, _SEARCH_SETTINGS, "IsMSACloudSearchEnabled", 0, 1, enabled)
        return T("Pesquisa em contas na nuvem desativada.") if enabled else T("Pesquisa em contas na nuvem reativada.")

    if setting == "search_icon":
        toggle_registry("search_taskbar_mode", HKCU, _SEARCH_KEY, "SearchboxTaskbarMode", 1, 2, enabled)
        return T("Pesquisa reduzida a um ícone. Pode ser preciso sair e entrar de novo no Windows.") if enabled \
            else T("Caixa de pesquisa restaurada.")

    if setting == "start_recent":
        toggle_registry("start_trackdocs", HKCU, _EXPLORER_ADV, "Start_TrackDocs", 0, 1, enabled)
        return T("Arquivos recentes removidos do menu Iniciar. Pode ser preciso sair e entrar de novo no Windows.") if enabled \
            else T("Arquivos recentes reativados no menu Iniciar.")

    if setting == "start_most_used":
        toggle_registry("start_trackprogs", HKCU, _EXPLORER_ADV, "Start_TrackProgs", 0, 1, enabled)
        return T("Apps mais usados removidos do menu Iniciar. Pode ser preciso sair e entrar de novo no Windows.") if enabled \
            else T("Apps mais usados reativados no menu Iniciar.")

    if setting == "start_recs":
        toggle_registry("start_iris", HKCU, _EXPLORER_ADV, "Start_IrisRecommendations", 0, 1, enabled)
        toggle_registry("start_account_notif", HKCU, _EXPLORER_ADV, "Start_AccountNotifications", 0, 1, enabled)
        return T("Recomendações do menu Iniciar desativadas. Pode ser preciso sair e entrar de novo no Windows.") if enabled \
            else T("Recomendações do menu Iniciar reativadas.")

    # ---------------- Microsoft Teams ----------------
    if setting == "teams_remove":
        if not enabled:
            return "Nenhuma alteração."
        return remove_teams()

    # ---------------- Xbox ----------------
    if setting == "xbox_gamebar":
        gamebar = r"Software\Microsoft\GameBar"
        toggle_registry("xbox_nexus", HKCU, gamebar, "UseNexusForGameBarEnabled", 0, 1, enabled)
        toggle_registry("xbox_startup_panel", HKCU, gamebar, "ShowStartupPanel", 0, 1, enabled)
        return T("Xbox Game Bar desativada.") if enabled else T("Xbox Game Bar reativada.")

    if setting == "xbox_recording":
        sub = r"SOFTWARE\Policies\Microsoft\Windows\GameDVR"
        toggle_registry("xbox_allow_dvr", HKLM, sub, "AllowGameDVR", 0, 1, enabled)
        return T("Gravador do Xbox desativado. Pode ser preciso reiniciar o Windows.") if enabled \
            else T("Gravador do Xbox reativado.")

    if setting == "xbox_services":
        set_xbox_services(bool(enabled))
        return T("Serviços do Xbox desativados.") if enabled else T("Serviços do Xbox reativados.")

    if setting == "edge_boost":
        sub = r"SOFTWARE\Policies\Microsoft\Edge"
        toggle_registry("edge_startup_boost", HKLM, sub, "StartupBoostEnabled", 0, 1, enabled)
        toggle_registry("edge_background", HKLM, sub, "BackgroundModeEnabled", 0, 1, enabled)
        return T("Edge impedido de rodar em segundo plano.") if enabled else T("Edge reativado em segundo plano.")

    # ---------------- Visual ----------------
    if setting == "visual":
        sub = r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects"
        toggle_registry("visual_visualfx", HKCU, sub, "VisualFXSetting", 2, 0, enabled)
        return "Perfil de efeitos visuais atualizado. Pode ser necessário sair e entrar novamente."

    if setting == "transparency":
        sub = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        toggle_registry("visual_transparency", HKCU, sub, "EnableTransparency", 0, 1, enabled)
        broadcast_setting_change("ImmersiveColorSet")
        return "Transparência desativada." if enabled else "Transparência reativada."

    if setting == "animations":
        desktop = r"Control Panel\Desktop"
        backup_registry("anim_mask", HKCU, desktop, "UserPreferencesMask")
        toggle_registry("anim_minanimate", HKCU, desktop + r"\WindowMetrics",
                                "MinAnimate", "0", "1", enabled, winreg.REG_SZ)
        toggle_registry("anim_taskbar", HKCU,
                                r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
                                "TaskbarAnimations", 0, 1, enabled)
        on = 0 if enabled else 1
        info = ANIMATIONINFO(ctypes.sizeof(ANIMATIONINFO), on)
        _spi_try(0x0049, ctypes.sizeof(info), ctypes.byref(info))  # animar janelas
        for code in (0x1043, 0x1003, 0x1005, 0x1007, 0x1015, 0x1017):
            _spi_try(code, 0, on)  # cliente, menus, listas, rolagem, fade, dicas
        broadcast_setting_change("WindowMetrics")
        return ("Animações desativadas." if enabled else "Animações reativadas.") + \
               " Alguns efeitos só mudam ao sair e entrar novamente."

    if setting == "menu_delay":
        toggle_registry("menu_delay", HKCU, r"Control Panel\Desktop",
                                "MenuShowDelay", "0", "400", enabled, winreg.REG_SZ)
        return "Menus instantâneos. Reinicie o computador para valer."

    if setting == "menu_delay_all":
        changed, failed = menu_delay_all(enabled)
        txt = (f"MenuShowDelay em 0 em {changed} chave(s)." if enabled
               else f"MenuShowDelay voltou a 400 em {changed} chave(s).")
        if failed:
            txt += f" {failed} não puderam ser alteradas."
        return txt + " Reinicie o computador para valer."

    # ---------------- Mouse (abre a janela do Windows) ----------------
    if setting in ("mouse_precision", "mouse_pointer", "mouse_panel"):
        tab = {"mouse_precision": ",,2", "mouse_pointer": ",,1", "mouse_panel": ""}[setting]
        launch(["rundll32.exe", "shell32.dll,Control_RunDLL", "main.cpl" + tab])
        return {
            "mouse_precision": "Propriedades do mouse abertas na aba Opções do ponteiro.",
            "mouse_pointer": "Propriedades do mouse abertas na aba Ponteiros.",
            "mouse_panel": "Propriedades do mouse abertas.",
        }[setting]

    # ---------------- Desempenho ----------------
    if setting == "startup":
        os.startfile("ms-settings:startupapps")
        return "Gerenciador de aplicativos de inicialização aberto."

    if setting == "graphics_settings":
        os.startfile("ms-settings:display-advancedgraphics")
        return "Elementos gráficos do Windows abertos. Adicione o seu jogo por lá."

    if setting == "gpu_priority":
        set_registry_reversible("games_gpu_priority", HKLM, _GAMES_TASK, "GPU Priority", 8)
        toggle_registry("games_priority", HKLM, _GAMES_TASK, "Priority", 6, 2, enabled)
        toggle_registry("games_sched", HKLM, _GAMES_TASK, "Scheduling Category", "High", "Medium", enabled, winreg.REG_SZ)
        toggle_registry("games_sfio", HKLM, _GAMES_TASK, "SFIO Priority", "High", "Normal", enabled, winreg.REG_SZ)
        return T("Prioridade de jogos ativada. Reinicie o jogo (ou o PC) para valer.") if enabled \
            else T("Prioridade de jogos voltou ao padrão.")

    if setting == "services":
        launch(["mmc.exe", str(SYS32 / "services.msc")])
        return "Console de Serviços aberto. Nenhum serviço foi alterado automaticamente."

    if setting == "defrag":
        set_defrag_task(not enabled)
        return "Desfragmentação agendada desativada." if enabled else "Desfragmentação agendada reativada."

    if setting == "background":
        toggle_registry("bg_global", HKCU,
                                r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications",
                                "GlobalUserDisabled", 1, 0, enabled)
        toggle_registry("bg_search", HKCU,
                                r"Software\Microsoft\Windows\CurrentVersion\Search",
                                "BackgroundAppGlobalToggle", 0, 1, enabled)
        return "Aplicativos em segundo plano desativados." if enabled \
            else "Aplicativos em segundo plano reativados."

    if setting == "gamemode":
        toggle_registry("game_auto", HKCU, r"Software\Microsoft\GameBar",
                                "AutoGameModeEnabled", 1, 0, enabled)
        toggle_registry("game_dvr", HKCU, r"System\GameConfigStore",
                                "GameDVR_Enabled", 0, 1, enabled)
        toggle_registry("game_capture", HKCU,
                                r"Software\Microsoft\Windows\CurrentVersion\GameDVR",
                                "AppCaptureEnabled", 0, 1, enabled)
        return "Modo Jogo ligado e gravação em segundo plano desativada." if enabled \
            else "Configurações de jogo restauradas."

    # ---------------- Energia ----------------
    if setting == "power_high":
        if enabled:
            apply_power_plan("alto desempenho")
        return "Plano de alto desempenho selecionado." if enabled else "Desmarcado; selecione outro plano para alterar a energia."

    if setting == "power_balanced":
        if enabled:
            apply_power_plan("equilibrado")
        return "Plano equilibrado selecionado." if enabled else "Desmarcado."

    if setting == "power_saver":
        if enabled:
            apply_power_plan("economia de energia")
        return "Plano de economia de energia selecionado." if enabled else "Desmarcado."

    if setting == "hibernate":
        ok, out = run_command(["powercfg", "/hibernate", "off" if enabled else "on"], timeout=30)
        if not ok:
            raise RuntimeError(out or "Falha ao alterar a hibernação.")
        return "Hibernação desativada (arquivo hiberfil.sys removido)." if enabled \
            else "Hibernação reativada."

    # ---------------- Drivers ----------------
    if setting in OFFICIAL_URLS:
        open_official_url(setting)
        return "Site oficial aberto no navegador."

    # ---------------- Windows Update ----------------
    if setting == "wu_check":
        os.startfile("ms-settings:windowsupdate")
        return "Windows Update aberto."

    if setting == "wu_disable":
        sub = r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU"
        toggle_registry("wu_noauto", HKLM, sub, "NoAutoUpdate", 1, 0, enabled)
        return ("Atualizações automáticas desativadas; elas passam a ser manuais. Reinicie o Windows para aplicar."
                if enabled else "Atualizações automáticas reativadas.")

    # ---------------- OneDrive ----------------
    if setting == "onedrive_disable":
        sub = r"SOFTWARE\Policies\Microsoft\Windows\OneDrive"
        toggle_registry("onedrive_policy", HKLM, sub, "DisableFileSyncNGSC", 1, 0, enabled)
        if enabled:
            run_command(["taskkill", "/f", "/im", "OneDrive.exe"], timeout=20)
            return "OneDrive desativado e fechado. Ele não será mais iniciado nem sincronizará arquivos."
        return "OneDrive reativado. Abra-o novamente pelo menu Iniciar."

    if setting == "onedrive_uninstall":
        if not enabled:
            return "Nenhuma alteração."
        root = Path(os.environ.get("SystemRoot", r"C:\Windows"))
        setup = next((p for p in (root / "SysWOW64" / "OneDriveSetup.exe", SYS32 / "OneDriveSetup.exe")
                      if p.exists()), None)
        if setup is None:
            raise RuntimeError("O instalador do OneDrive não foi encontrado; ele pode já estar desinstalado.")
        run_command(["taskkill", "/f", "/im", "OneDrive.exe"], timeout=20)
        ok, out = run_command([str(setup), "/uninstall"], timeout=240)
        if not ok:
            raise RuntimeError(out or "Falha ao desinstalar o OneDrive.")
        return "OneDrive desinstalado. Os arquivos que já estavam neste computador não foram apagados."

    # ---------------- Notificações ----------------
    if setting == "notif_disable":
        sub = r"Software\Microsoft\Windows\CurrentVersion\PushNotifications"
        toggle_registry("notif_toast", HKCU, sub, "ToastEnabled", 0, 1, enabled)
        return ("Notificações desativadas. Pode ser necessário sair e entrar novamente no Windows."
                if enabled else "Notificações reativadas.")

    if setting == "notif_settings":
        os.startfile("ms-settings:notifications")
        return "Configurações de notificações abertas."

    # ---------------- Privacidade ----------------
    if setting == "telemetry":
        sub = r"SOFTWARE\Policies\Microsoft\Windows\DataCollection"
        toggle_registry("privacy_allowtelemetry", HKLM, sub, "AllowTelemetry", 1, 3, enabled)
        return "Política de dados de diagnóstico configurada. Reinicie o Windows para aplicar completamente."

    if setting == "activity":
        sub = r"SOFTWARE\Policies\Microsoft\Windows\System"
        toggle_registry("privacy_publishactivity", HKLM, sub, "PublishUserActivities", 0, 1, enabled)
        toggle_registry("privacy_uploadactivity", HKLM, sub, "UploadUserActivities", 0, 1, enabled)
        return "Política de histórico de atividades configurada."

    if setting == "ads":
        sub = r"Software\Microsoft\Windows\CurrentVersion\AdvertisingInfo"
        toggle_registry("privacy_advertisingid", HKCU, sub, "Enabled", 0, 1, enabled)
        return "ID de publicidade configurado."

    if setting == "tips":
        sub = r"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"
        for name in ("SubscribedContent-338389Enabled", "SubscribedContent-338388Enabled",
                     "SubscribedContent-310093Enabled", "SystemPaneSuggestionsEnabled",
                     "SoftLandingEnabled"):
            toggle_registry("tips_" + name, HKCU, sub, name, 0, 1, enabled)
        return "Dicas e sugestões do Windows desativadas." if enabled else "Dicas e sugestões reativadas."

    raise ValueError(f"Configuração desconhecida: {setting}")
