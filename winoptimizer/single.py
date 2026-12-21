"""Uma janela só: quando alguém abre o programa de novo, a janela que já está aberta vem para a frente."""

import ctypes
from PySide6.QtCore import QTimer
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from .system import log

_SERVER_NAME = "WinOptimizer.SingleInstance"


def bring_to_front(widget):
    """Põe a janela na frente de todas, mesmo quando o Windows tenta deixá-la no fundo."""
    if widget is None:
        return
    try:
        if widget.isMinimized() or not widget.isVisible():
            widget.showNormal()
        widget.raise_(); widget.activateWindow()
        hwnd = int(widget.winId())
        user32 = ctypes.windll.user32
        flags = 0x0001 | 0x0002 | 0x0040   # SWP_NOSIZE | SWP_NOMOVE | SWP_SHOWWINDOW
        user32.ShowWindow(hwnd, 9)          # SW_RESTORE
        user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, flags)   # HWND_TOPMOST: passa na frente
        if not getattr(widget, "_keep_on_top", False):
            user32.SetWindowPos(hwnd, -2, 0, 0, 0, 0, flags)   # HWND_NOTOPMOST: volta ao normal
        user32.SetForegroundWindow(hwnd)
    except Exception as exc:
        log(f"Trazer janela para a frente: {exc}")


def ask_running_to_show():
    """Segunda cópia: pede para a cópia aberta mostrar a janela dela."""
    try:
        ctypes.windll.user32.AllowSetForegroundWindow(-1)   # ASFW_ANY: deixa a outra cópia vir para a frente
    except Exception:
        pass
    sock = QLocalSocket()
    sock.connectToServer(_SERVER_NAME)
    if sock.waitForConnected(800):
        sock.write(b"show"); sock.flush(); sock.waitForBytesWritten(800); sock.disconnectFromServer()


def listen_for_second_instance(get_window):
    """Cópia aberta: fica ouvindo; quando outra cópia avisa, mostra a janela (até se estiver na bandeja)."""
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.WorldAccessOption)   # funciona mesmo se uma cópia for administrador e a outra não
    if not server.listen(_SERVER_NAME):
        QLocalServer.removeServer(_SERVER_NAME)   # nome preso por uma cópia que travou
        if not server.listen(_SERVER_NAME):
            log(f"Aviso de segunda cópia indisponível: {server.errorString()}"); return None

    def on_connection():
        sock = server.nextPendingConnection()
        if sock is None:
            return
        sock.disconnected.connect(sock.deleteLater)
        window = get_window()
        if window is not None:
            restore = getattr(window, "restore_from_tray", None)
            if callable(restore): restore()
            QTimer.singleShot(0, lambda: bring_to_front(window))
    server.newConnection.connect(on_connection)
    from PySide6.QtWidgets import QApplication
    QApplication.instance()._single_server = server   # mantém vivo enquanto o programa estiver aberto
    return server
