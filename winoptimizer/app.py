"""Ponto de entrada: cria o aplicativo e abre a janela."""

import ctypes
import sys
from PySide6.QtGui import (
    QFont,
)
from PySide6.QtWidgets import (
    QApplication,
)
from . import hardware
from .accounts import (
    clear_remember,
    consume_relogin_token,
    get_user,
    hardware_ok,
    load_remember,
)
from .appearance import (
    DialogTranslator,
    T,
    set_lang,
    set_accent,
    set_skin,
    set_theme,
)
from .config import (
    APP_DIR,
    FONT,
    IS_WINDOWS,
    PREFS,
    UI_FONT,
)
from .intro import IntroWindow
from .mainwindow import MainWindow
from .storage import load_prefs
from .system import install_crash_handler
from .single import ask_running_to_show, bring_to_front, listen_for_second_instance
from .styles import full_style
from .widgets import load_gothic_font, make_app_icon


def main():
    if not IS_WINDOWS:
        print("WinOptimizer foi desenvolvido para Windows 10/11.")
        return
    try:
        # Sem isso a barra de tarefas agrupa o programa sob o ícone do Python.
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("WinOptimizer.Panel")
    except Exception:
        pass
    from PySide6.QtCore import Qt as _Qt
    try:   # escala 125% / 150% sem arredondar: evita bordas borradas e desalinhadas
        QApplication.setHighDpiScaleFactorRoundingPolicy(_Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    except Exception:
        pass
    app=QApplication(sys.argv)
    app.setWindowIcon(make_app_icon())
    app.setStyle("Fusion")
    app.setFont(QFont(UI_FONT,10))
    FONT["gothic"]=load_gothic_font()
    APP_DIR.mkdir(parents=True,exist_ok=True)
    hardware.prefetch()   # lê o processador/placa de vídeo em segundo plano, para o login não esperar
    PREFS.update(load_prefs()); set_theme(PREFS["theme"]); set_lang(PREFS["lang"]); set_accent(PREFS["accent"]); set_skin(PREFS["skin"])
    app.setStyleSheet(full_style())
    app._translator=DialogTranslator(app); app.installEventFilter(app._translator)
    # só uma janela do programa por vez: duas ao mesmo tempo se sobrescreveriam nos arquivos de configuração
    from PySide6.QtCore import QLockFile
    from .config import RELOGIN_FILE
    from .dialogs import MessageDialog
    lock = QLockFile(str(APP_DIR / "winoptimizer.lock")); lock.setStaleLockTime(15000)
    # só espera quando está reabrindo como administrador (a janela antiga ainda está fechando)
    if not lock.tryLock(4000 if RELOGIN_FILE.exists() else 300):
        ask_running_to_show()   # traz a janela já aberta para a frente
        box = MessageDialog("info", "WinOptimizer", T("O WinOptimizer já está aberto neste computador. Procure a janela dele na barra de tarefas ou perto do relógio."))
        box.setWindowFlag(_Qt.WindowStaysOnTopHint, True)   # o aviso nunca fica atrás das outras janelas
        box._keep_on_top = True; box.show(); bring_to_front(box)
        box.exec()
        return
    app._instance_lock = lock
    listen_for_second_instance(lambda: getattr(app, "main_window", None))
    def show_crash(short):
        MessageDialog.warn(getattr(app, "main_window", None), "WinOptimizer",
            T("Ocorreu um erro inesperado, mas o programa continua aberto.") + "\n\n" + short + "\n\n"
            + T("Os detalhes foram salvos no Histórico e no arquivo erros.log da pasta do programa. Envie esse arquivo ao suporte."))
    install_crash_handler(show_crash)
    def open_login():
        # voltou de "reiniciar como administrador" ou escolheu "manter conectado": entra direto
        name = consume_relogin_token() or load_remember()
        app.main_window = MainWindow(skip_login=bool(name))
        user = get_user(name) if name else None
        if user and not hardware_ok(user):   # a conta é de outro computador: volta para a tela de login
            clear_remember(); user = None; app.main_window.show_login()
        if user:
            app.main_window.start_session(user)
        app.main_window.show()

    intro = IntroWindow(open_login)
    intro.show()
    sys.exit(app.exec())
