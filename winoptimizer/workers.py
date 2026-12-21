"""Threads para rodar ajustes sem travar a interface."""

import codecs
import ctypes
import re
import subprocess
from PySide6.QtCore import (
    QObject,
    QThread,
    Signal,
    Slot,
)
from .config import SETTING_GROUPS
from .dialogs import MessageDialog
from .system import log
from .tweaks import apply_setting


# ---------------------------------------------------------------------------
# THREAD DE EXECUÇÃO (não bloqueia a interface)
# ---------------------------------------------------------------------------
class Worker(QObject):
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    @Slot()
    def run(self):
        try:
            self.finished.emit(self.fn())
        except Exception as exc:
            log(f"Erro na operação: {exc}")
            self.failed.emit(str(exc))


class _Relay(QObject):
    """Vive na thread da interface; garante que os callbacks rodem nela."""
    def __init__(self, success, failure, parent=None):
        super().__init__(parent)
        self._success = success
        self._failure = failure

    @Slot(object)
    def ok(self, result):
        self._success(result)

    @Slot(str)
    def fail(self, message):
        self._failure(message)


class OptimizationWorker(QObject):
    """Executa cada ajuste em uma thread, sem congelar a interface."""
    progress = Signal(int, int, str)
    finished = Signal(object)

    def __init__(self, settings):
        super().__init__()
        self.settings = list(settings)

    @Slot()
    def run(self):
        results = []
        total = len(self.settings)
        labels = {sid: name for group, _, rows in SETTING_GROUPS for sid, name, *_ in rows}
        for index, sid in enumerate(self.settings, 1):
            label = labels.get(sid, sid)
            self.progress.emit(index - 1, total, f"Preparando: {label}")
            try:
                result = apply_setting(sid, True)
                results.append((True, label, result))
            except Exception as exc:
                log(f"Falha na otimização {sid}: {exc}")
                results.append((False, label, str(exc)))
            self.progress.emit(index, total, f"{label} — {'Concluído' if results[-1][0] else 'Falhou'}")
        self.finished.emit(results)


def run_async(parent, fn, success, failure=None, critical=False):
    """Roda `fn` em outra thread. `critical=True` marca tarefas que alteram o Windows (fechar no meio pede confirmação)."""
    thread = QThread(parent)
    thread.critical = critical
    worker = Worker(fn)
    worker.moveToThread(thread)
    relay = _Relay(success, failure or (lambda msg: MessageDialog.warn(parent, "WinOptimizer", msg)), parent)
    thread.started.connect(worker.run)
    worker.finished.connect(relay.ok)
    worker.failed.connect(relay.fail)
    worker.finished.connect(thread.quit)
    worker.failed.connect(thread.quit)
    thread.finished.connect(worker.deleteLater)
    thread.finished.connect(thread.deleteLater)
    thread.start()
    if not hasattr(parent, "_workers"):
        parent._workers = []
    entry = (thread, worker, relay)
    parent._workers.append(entry)
    thread.finished.connect(lambda: parent._workers.remove(entry) if entry in parent._workers else None)


# ---------------------------------------------------------------------------
# COMANDOS LONGOS COM PROGRESSO (sfc, DISM, chkdsk)
# ---------------------------------------------------------------------------
_PERCENT = re.compile(r"(\d{1,3})(?:[.,]\d+)?\s*%")


def _oem_codec():
    try:
        return "cp%d" % ctypes.windll.kernel32.GetOEMCP()
    except Exception:
        return "cp850"


class CommandRunner(QThread):
    """Roda um programa do Windows e avisa o progresso (%) e as linhas de texto que ele escreve."""
    progress = Signal(int)
    line = Signal(str)
    done = Signal(int)

    def __init__(self, args, stdin_text=None, parent=None):
        super().__init__(parent)
        self.args = [str(a) for a in args]
        self.stdin_text = stdin_text
        self.proc = None
        self.cancelled = False

    def cancel(self):
        self.cancelled = True
        if self.proc is not None:
            try: self.proc.terminate()
            except OSError: pass

    def _handle(self, text):
        for piece in re.split(r"[\r\n]+", text):
            piece = piece.strip().strip("\x00")
            if not piece:
                continue
            match = None
            for match in _PERCENT.finditer(piece):
                pass
            if match is not None and int(match.group(1)) <= 100:
                self.progress.emit(int(match.group(1)))
            else:
                self.line.emit(piece)

    def run(self):
        try:
            self.proc = subprocess.Popen(
                self.args, stdin=subprocess.PIPE if self.stdin_text else subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as exc:
            log(f"Falha ao iniciar {self.args[0]}: {exc}")
            self.line.emit(str(exc)); self.done.emit(-1); return
        if self.stdin_text:
            try:
                self.proc.stdin.write(self.stdin_text.encode()); self.proc.stdin.close()
            except OSError:
                pass
        decoder = None
        while True:
            chunk = self.proc.stdout.read1(4096) if hasattr(self.proc.stdout, "read1") else self.proc.stdout.read(1)
            if not chunk:
                break
            if decoder is None:   # o sfc escreve em UTF-16 quando a saída é capturada; os outros usam a página OEM
                decoder = codecs.getincrementaldecoder("utf-16-le" if b"\x00" in chunk[:64] else _oem_codec())(errors="replace")
            self._handle(decoder.decode(chunk))
        code = self.proc.wait()
        self.done.emit(-2 if self.cancelled else code)
