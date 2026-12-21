"""Leituras reais de CPU, memória, disco, GPU e temperaturas."""

import ctypes
import ctypes.wintypes as wt
import os
import re
import shutil
from PySide6.QtCore import (
    QThread,
    Signal,
)
from pathlib import Path
from .config import SYS32
from .system import log, run_command, run_powershell


# ---------------------------------------------------------------------------
# MONITORAMENTO EM TEMPO REAL (leituras reais do Windows; nada é simulado)
# Quando um dado não está disponível neste PC, a interface mostra "Indisponível".
# ---------------------------------------------------------------------------
def _cpu_times():
    idle, kernel, user = wt.FILETIME(), wt.FILETIME(), wt.FILETIME()
    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        raise OSError("GetSystemTimes falhou.")
    f = lambda t: (t.dwHighDateTime << 32) | t.dwLowDateTime
    return f(idle), f(kernel) + f(user)  # o tempo de kernel já inclui o tempo ocioso


class CpuSampler:
    """Uso real da CPU: compara duas leituras consecutivas do contador do Windows."""
    def __init__(self):
        self._prev = None
        self._last = None

    def read(self):
        idle, total = _cpu_times()
        prev, self._prev = self._prev, (idle, total)
        if prev is None:
            return None                      # a primeira leitura serve só de base
        d_total = total - prev[1]
        if d_total <= 0:
            return self._last                # o relógio não avançou: mantém a última leitura real
        busy = 100.0 * (d_total - (idle - prev[0])) / d_total
        self._last = max(0.0, min(100.0, busy))
        return self._last


class _MEMSTATUS(ctypes.Structure):
    _fields_ = [("dwLength", wt.DWORD), ("dwMemoryLoad", wt.DWORD),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def memory_info():
    """Retorna (percentual em uso, bytes em uso, bytes totais) da memória RAM."""
    m = _MEMSTATUS()
    m.dwLength = ctypes.sizeof(_MEMSTATUS)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        raise OSError("GlobalMemoryStatusEx falhou.")
    total = int(m.ullTotalPhys)
    used = total - int(m.ullAvailPhys)
    return (used * 100.0 / total if total else 0.0), used, total


def read_fast_stats(sampler):
    """Leituras leves (CPU, memória, disco), feitas a cada segundo."""
    data = {"cpu": None}
    try:
        data["cpu"] = sampler.read()
    except Exception as exc:
        log(f"Leitura de CPU: {exc}")
    try:
        percent, used, total = memory_info()
        data.update(mem=percent, mem_used=used, mem_total=total)
    except Exception as exc:
        log(f"Leitura de memória: {exc}")
    try:
        usage = shutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\")
        data["disk"] = usage.used * 100.0 / usage.total
    except Exception as exc:
        log(f"Leitura de disco: {exc}")
    return data


def _nvidia_smi_path():
    program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    for path in (SYS32 / "nvidia-smi.exe", program_files / "NVIDIA Corporation" / "NVSMI" / "nvidia-smi.exe"):
        if path.exists():
            return str(path)
    return None


def _to_float(text):
    try:
        return float(str(text).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None


def read_nvidia():
    """Nome e uso (%) da placa NVIDIA, via nvidia-smi (vem com o driver)."""
    exe = _nvidia_smi_path()
    if not exe:
        return None
    ok, out = run_command(
        [exe, "--query-gpu=name,utilization.gpu", "--format=csv,noheader,nounits"], timeout=8)
    if not ok or not out.strip():
        return None
    parts = out.splitlines()[0].rsplit(",", 1)
    if len(parts) != 2:
        return None
    return {"name": parts[0].strip(), "util": _to_float(parts[1])}


# Uma única chamada ao PowerShell lê: uso da GPU (qualquer fabricante), nome da placa
# e sensores de temperatura (LibreHardwareMonitor/OpenHardwareMonitor, se estiverem
# abertos, ou zonas térmicas ACPI do próprio Windows). Nenhum dado digitado pelo
# usuário entra neste script.
_SENSOR_PS = " ".join([
    "$ErrorActionPreference='SilentlyContinue';",
    "if(__GPU__){",
    "$g=@{};",
    "Get-CimInstance -ClassName Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine | ForEach-Object {",
    "$k=$_.Name -replace '^pid_\\d+_','';",
    "$g[$k]=[double]$g[$k]+[double]$_.UtilizationPercentage };",
    "if($g.Count -gt 0){ $m=($g.Values | Measure-Object -Maximum).Maximum; Write-Output ('GPU|'+$m) };",
    "$c=Get-CimInstance -ClassName Win32_VideoController | Where-Object { $_.Name -notmatch 'Basic|Remote|Virtual' } | Select-Object -First 1;",
    "if($c){ Write-Output ('GPUNAME|'+$c.Name) } };",
    "foreach($ns in 'root/LibreHardwareMonitor','root/OpenHardwareMonitor'){",
    "$r=Get-CimInstance -Namespace $ns -ClassName Sensor | Where-Object { $_.SensorType -eq 'Temperature' };",
    "if($r){ foreach($x in $r){ Write-Output ('LHM|'+$x.Identifier+'|'+$x.Name+'|'+$x.Value) }; break } };",
    "Get-CimInstance -ClassName Win32_PerfFormattedData_Counters_ThermalZoneInformation | ForEach-Object { Write-Output ('TZ|'+$_.Name+'|'+$_.Temperature) };",
    "Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature | ForEach-Object { Write-Output ('ACPI|'+$_.InstanceName+'|'+$_.CurrentTemperature) };",
])


def _pick_cpu_temp(lhm, tz, acpi):
    cpu = [(n, v) for ident, n, v in lhm if "cpu" in ident and 0 < v < 125]
    if cpu:
        preferred = [v for n, v in cpu if re.search(r"package|tctl|tdie", n, re.I)]
        return (max(preferred) if preferred else max(v for _, v in cpu)), "LibreHardwareMonitor"
    zones = [k - 273.15 for k in tz] + [t / 10.0 - 273.15 for t in acpi]
    zones = [z for z in zones if 15 <= z <= 115]
    if zones:
        return max(zones), "zona térmica ACPI (aproximada)"
    return None, None


class SlowSensors:
    """Leituras mais pesadas (uso da GPU e temperatura do processador), feitas a cada poucos segundos."""
    def __init__(self):
        self._calls = 0

    def read(self):
        res = {"gpu_name": None, "gpu_util": None, "cpu_temp": None, "cpu_temp_src": None}
        nv = read_nvidia()
        if nv:
            res.update(gpu_name=nv["name"], gpu_util=nv["util"])
        ok, out = run_powershell(_SENSOR_PS.replace("__GPU__", "$false" if nv else "$true"), timeout=25)
        lhm, tz, acpi, cim_util = [], [], [], None
        for line in out.splitlines():
            parts = line.strip().split("|")
            tag = parts[0]
            if tag == "GPU" and len(parts) >= 2:
                cim_util = _to_float(parts[1])
            elif tag == "GPUNAME" and len(parts) >= 2 and not res["gpu_name"]:
                res["gpu_name"] = parts[1].strip()
            elif tag == "LHM" and len(parts) >= 4:
                value = _to_float(parts[3])
                if value is not None:
                    lhm.append((parts[1].lower(), parts[2], value))
            elif tag == "TZ" and len(parts) >= 3:
                value = _to_float(parts[2])
                if value is not None:
                    tz.append(value)
            elif tag == "ACPI" and len(parts) >= 3:
                value = _to_float(parts[2])
                if value is not None:
                    acpi.append(value)
        if res["gpu_util"] is None and cim_util is not None and self._calls > 0:
            res["gpu_util"] = max(0.0, min(100.0, cim_util))   # a 1ª leitura é só aquecimento do contador
        res["cpu_temp"], res["cpu_temp_src"] = _pick_cpu_temp(lhm, tz, acpi)
        self._calls += 1
        return res


class PollThread(QThread):
    """Executa uma função de tempos em tempos fora da interface e envia o resultado."""
    result = Signal(object)

    def __init__(self, fn, interval_ms, gate=None, parent=None):
        super().__init__(parent)
        self._fn = fn
        self._interval = interval_ms
        self._gate = gate
        self._halt = False
        self._poke = False

    def poke(self):
        """Lê já, sem esperar o intervalo (usado ao abrir a aba Painel)."""
        self._poke = True

    def stop(self):
        self._halt = True
        if self.isRunning() and not self.wait(3000):
            self.terminate()

    def run(self):
        while not self._halt:
            self._poke = False
            if self._gate is None or self._gate():
                try:
                    data = self._fn()
                except Exception as exc:
                    log(f"Monitoramento: {exc}")
                    data = None
                if data is not None and not self._halt:
                    self.result.emit(data)
            waited = 0
            while waited < self._interval and not self._halt and not self._poke:
                self.msleep(100)
                waited += 100
