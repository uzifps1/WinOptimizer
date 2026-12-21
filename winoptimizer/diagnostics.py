"""Diagnóstico: verificações de leitura (nada é alterado no computador)."""

import ctypes
import os
import re
import shutil

from .appearance import T, Tf
from .system import log, run_command, run_powershell

# Uma única chamada ao PowerShell lê memória, tela e discos (script fixo, sem dados do usuário).
_DIAG_PS = " ".join([
    "$ErrorActionPreference='SilentlyContinue';",
    "Get-CimInstance Win32_PhysicalMemory | ForEach-Object { Write-Output ('MEM|'+$_.Speed+'|'+$_.ConfiguredClockSpeed+'|'+$_.Capacity) };",
    "Get-CimInstance Win32_VideoController | ForEach-Object { Write-Output ('DISP|'+$_.CurrentRefreshRate+'|'+$_.MaxRefreshRate+'|'+$_.Name) };",
    "Get-PhysicalDisk | ForEach-Object { Write-Output ('DISK|'+$_.FriendlyName+'|'+$_.MediaType+'|'+$_.HealthStatus+'|'+$_.Size+'|'+$_.BusType) };",
])


def _int(text):
    try:
        return int(float(str(text).strip()))
    except (TypeError, ValueError):
        return 0


def uptime_days():
    """Dias desde o último boot completo do Windows (GetTickCount64, que não zera no 'desligar rápido')."""
    fn = ctypes.windll.kernel32.GetTickCount64
    fn.restype = ctypes.c_ulonglong
    return fn() / 86400000.0


def parse_ping(output):
    """Média do ping em ms (o último número com 'ms' da saída, que vale em qualquer idioma)."""
    values = re.findall(r"(\d+)\s*ms", output or "", re.I)
    return int(values[-1]) if values else None


def run_diagnostics():
    """Retorna uma lista de (nível, título, detalhe). Nível: ok, warn ou info."""
    items = []
    ok, out = run_powershell(_DIAG_PS, timeout=40)
    mem, disp, disks = [], [], []
    for line in (out or "").splitlines():
        parts = line.strip().split("|")
        if parts[0] == "MEM" and len(parts) >= 4:
            mem.append((_int(parts[1]), _int(parts[2]), _int(parts[3])))
        elif parts[0] == "DISP" and len(parts) >= 4:
            disp.append((_int(parts[1]), _int(parts[2]), parts[3]))
        elif parts[0] == "DISK" and len(parts) >= 5:
            disks.append((parts[1], parts[2], parts[3], _int(parts[4])))

    # memória RAM
    title = T("Memória RAM")
    if mem:
        rated = max(m[0] for m in mem)
        configured = min((m[1] for m in mem if m[1] > 0), default=0)
        gb = sum(m[2] for m in mem) / 1024 ** 3
        if rated and configured and configured < rated * 0.9:
            items.append(("warn", title, Tf("Seu kit suporta até {s} MHz, mas roda a {c} MHz. Ative o XMP/EXPO na BIOS para usar a velocidade completa.", s=rated, c=configured)))
        elif configured:
            items.append(("ok", title, Tf("Rodando a {c} MHz ({g:.0f} GB).", c=configured, g=gb)))
        else:
            items.append(("info", title, Tf("{g:.0f} GB instalados (o Windows não informou a velocidade).", g=gb)))
    else:
        items.append(("info", title, T("O Windows não informou os dados da memória.")))

    # tela
    title = T("Taxa de atualização da tela")
    shown = [d for d in disp if d[0] > 0]
    if shown:
        cur, maxi, name = shown[0]
        detail = Tf("{c} Hz em uso.", c=cur)
        if maxi > cur and cur <= 60:
            detail += " " + Tf("A placa informa suporte a até {m} Hz; confira em Configurações > Tela se o seu monitor aceita mais.", m=maxi)
            items.append(("info", title, detail))
        else:
            items.append(("ok", title, detail))
    else:
        items.append(("info", title, T("O Windows não informou a taxa de atualização.")))

    # discos
    for name, media, health, size, *_ in [(d[0], d[1], d[2], d[3]) for d in disks]:
        title = Tf("Disco: {n}", n=name)
        kind = media if media and media.lower() != "unspecified" else T("tipo não identificado")
        gb = size / 1000 ** 3
        if health.lower() == "healthy":
            items.append(("ok", title, Tf("{k} · {g:.0f} GB · saúde: boa.", k=kind, g=gb)))
        elif health:
            items.append(("warn", title, Tf("{k} · {g:.0f} GB · saúde: {h}. Faça backup dos seus dados.", k=kind, g=gb, h=health)))
        else:
            items.append(("info", title, Tf("{k} · {g:.0f} GB.", k=kind, g=gb)))

    # espaço livre
    title = T("Espaço livre no disco do sistema")
    try:
        usage = shutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\")
        free_pct = usage.free * 100 / usage.total
        free_gb = usage.free / 1024 ** 3
        if free_pct < 15 or free_gb < 20:
            items.append(("warn", title, Tf("Pouco espaço: {p:.0f}% livre ({g:.0f} GB). Libere espaço na aba Limpeza.", p=free_pct, g=free_gb)))
        else:
            items.append(("ok", title, Tf("{p:.0f}% livre ({g:.0f} GB).", p=free_pct, g=free_gb)))
    except OSError as exc:
        log(f"Diagnóstico de espaço: {exc}")

    # tempo ligado
    title = T("Tempo ligado sem reiniciar")
    try:
        days = uptime_days()
        if days >= 7:
            items.append(("warn", title, Tf("{d:.0f} dias sem reiniciar. Reiniciar ajuda a liberar memória e aplicar atualizações.", d=days)))
        else:
            items.append(("ok", title, Tf("{d:.1f} dias.", d=days)))
    except Exception as exc:
        log(f"Diagnóstico de uptime: {exc}")

    # internet
    title = T("Internet (ping)")
    ok, out = run_command(["ping", "-n", "3", "1.1.1.1"], timeout=20)
    ms = parse_ping(out) if ok else None
    if ms is None:
        items.append(("warn", title, T("Sem resposta do teste de ping (pode estar sem internet ou com o ping bloqueado).")))
    elif ms >= 100:
        items.append(("warn", title, Tf("Ping alto: {ms} ms até 1.1.1.1. Se usar Wi-Fi, tente o cabo.", ms=ms)))
    else:
        items.append(("ok", title, Tf("{ms} ms até 1.1.1.1.", ms=ms)))
    return items
