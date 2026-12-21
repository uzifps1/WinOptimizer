"""Identificação do computador: processador, placa-mãe e placa de vídeo.

A conta criada neste computador só entra se o hardware reconhecido for o mesmo. Para não trancar
ninguém por engano, a comparação é tolerante: vale se bater pelo menos HW_MATCH_MIN dos 3 itens
(processador, placa-mãe, placa de vídeo) entre os que foram lidos. Assim a pessoa continua entrando se:
  - trocar a placa de vídeo (jogadores fazem isso o tempo todo);
  - formatar o Windows e ainda estiver sem o driver de vídeo (aparece "Adaptador de vídeo básico");
  - abrir por Área de Trabalho Remota (aparece um adaptador virtual).
Adaptadores virtuais/básicos são ignorados na leitura da placa de vídeo.
"""

import hashlib
import platform
import re
import threading
from .config import HW_MATCH_MIN, IS_WINDOWS
from .system import log, run_powershell

_SCRIPT = (
    "$ErrorActionPreference='SilentlyContinue';"
    "$c=Get-CimInstance Win32_Processor | Select-Object -First 1;"
    "Write-Output ('CPU|'+$c.ProcessorId+'|'+$c.Name);"
    "Write-Output ('BOARD|'+(Get-CimInstance Win32_ComputerSystemProduct).UUID);"
    "foreach($g in @(Get-CimInstance Win32_VideoController)){ Write-Output ('GPU|'+$g.Name) }"
)
_VIRTUAL_GPU = re.compile(r"basic|remote|virtual|indirect|parsec|vnc|citrix|miracast|displaylink|mirage|meta ", re.I)
_BAD_UUIDS = {"", "FFFFFFFF-FFFF-FFFF-FFFF-FFFFFFFFFFFF", "00000000-0000-0000-0000-000000000000"}

_lock = threading.Lock()
_cache = None


def _hash(text):
    return hashlib.sha256(b"WinOptimizer.hw|" + str(text).strip().lower().encode()).hexdigest()[:16]


def _read():
    """Nomes legíveis: {'cpu_id', 'cpu_name', 'board', 'gpus': [nomes]}."""
    info = {"cpu_id": "", "cpu_name": "", "board": "", "gpus": []}
    if not IS_WINDOWS:
        info["cpu_name"] = platform.processor() or platform.machine()
        info["cpu_id"] = info["cpu_name"]
        return info
    ok, out = run_powershell(_SCRIPT, timeout=40)
    if not ok and not out:
        log("Hardware: não foi possível ler o computador.")
        return info
    for line in (out or "").splitlines():
        tag, _, rest = line.strip().partition("|")
        if tag == "CPU":
            cpu_id, _, name = rest.partition("|")
            info["cpu_id"], info["cpu_name"] = cpu_id.strip(), name.strip()
        elif tag == "BOARD":
            value = rest.strip().upper()
            if value not in _BAD_UUIDS and "FFFFFFFF" not in value:
                info["board"] = value
        elif tag == "GPU":
            name = rest.strip()
            if name and not _VIRTUAL_GPU.search(name):
                info["gpus"].append(name)
    return info


def read_hardware():
    """Leitura (com cache): o PowerShell leva alguns segundos só na primeira vez."""
    global _cache
    with _lock:
        if _cache is None:
            info = _read()
            if not (info["cpu_id"] or info["cpu_name"] or info["board"] or info["gpus"]):
                return info   # leitura falhou: não guarda, tenta de novo na próxima vez
            _cache = info
        return dict(_cache)


def fingerprint():
    """Impressão digital do hardware (só hashes; os nomes não são guardados)."""
    hw = read_hardware()
    return {
        "cpu": _hash(hw["cpu_id"] + "|" + hw["cpu_name"]) if (hw["cpu_id"] or hw["cpu_name"]) else "",
        "board": _hash(hw["board"]) if hw["board"] else "",
        "gpus": sorted({_hash(g) for g in hw["gpus"]}),
    }


def matches(stored, current, minimum=None):
    """O hardware atual é o mesmo da conta? Só conta o que foi lido nos dois lados."""
    minimum = HW_MATCH_MIN if minimum is None else minimum
    known = hits = 0
    for key in ("cpu", "board"):
        if stored.get(key) and current.get(key):
            known += 1
            hits += stored[key] == current[key]
    if stored.get("gpus") and current.get("gpus"):
        known += 1
        hits += bool(set(stored["gpus"]) & set(current["gpus"]))
    if known == 0:
        return True   # não deu para ler nada: não tranca a pessoa
    return hits >= min(minimum, known)


def prefetch():
    """Começa a ler o hardware em segundo plano (para o login não esperar)."""
    threading.Thread(target=read_hardware, daemon=True).start()
