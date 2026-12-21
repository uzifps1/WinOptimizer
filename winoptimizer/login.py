"""Tela de login."""

import ctypes
import math
from PySide6.QtCore import (
    Qt,
    QTimer,
)
from PySide6.QtGui import (
    QFont,
)
from PySide6.QtWidgets import (
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)
from .accounts import authenticate, get_user
from .appearance import (
    Tf,
)
from .config import (
    FONT,
    MAX_ACCOUNTS,
    MIN_PASSWORD,
    MUTED,
)
from .widgets import CheckBox, eye_icon, GradientButton, show_feedback


# ---------------------------------------------------------------------------
# LOGIN
# ---------------------------------------------------------------------------
def caps_lock_on():
    """True se a tecla Caps Lock está ligada (leitura real do teclado)."""
    try:
        return bool(ctypes.windll.user32.GetKeyState(0x14) & 0x0001)
    except Exception:
        return False


class LoginPage(QWidget):
    """Tela de login dentro da janela principal (sem janela separada)."""
    def __init__(self, on_success):
        super().__init__(); self.on_success=on_success; self.username=""
        outer=QVBoxLayout(self); outer.setContentsMargins(0,0,0,0); outer.addStretch(1)
        form=QWidget(); form.setFixedWidth(400); outer.addWidget(form,0,Qt.AlignHCenter); outer.addStretch(2)
        body=QVBoxLayout(form); body.setContentsMargins(0,0,0,0); body.setSpacing(12)
        title=QLabel("Entrar"); title.setFont(QFont(FONT["gothic"],34)); title.setAlignment(Qt.AlignCenter); body.addWidget(title)
        sub=QLabel("Digite seu nome e senha.\nSe não tiver conta, ela será criada na hora.")
        sub.setAlignment(Qt.AlignCenter); sub.setWordWrap(True); sub.setStyleSheet(f"color:{MUTED};font-size:12px;"); body.addWidget(sub); body.addSpacing(10)
        self.name_input=QLineEdit(); self.name_input.setPlaceholderText("Nome de usuário"); self.name_input.setFixedHeight(48); body.addWidget(self.name_input)
        self.pass_input=QLineEdit(); self.pass_input.setPlaceholderText("Senha"); self.pass_input.setEchoMode(QLineEdit.Password); self.pass_input.setFixedHeight(48)
        self.eye_action=self.pass_input.addAction(eye_icon(True),QLineEdit.TrailingPosition); self.eye_action.triggered.connect(self.toggle_password); body.addWidget(self.pass_input)
        self.caps=QLabel(""); self.caps.setAlignment(Qt.AlignCenter); self.caps.setFixedHeight(20)
        self.caps.setStyleSheet("color:#f0c674;font-size:12px;font-weight:600;"); body.addWidget(self.caps)
        self.remember=CheckBox("Manter conectado"); self.remember.setCursor(Qt.PointingHandCursor); body.addWidget(self.remember)
        self.msg=QLabel(""); self.msg.setAlignment(Qt.AlignCenter); self.msg.setWordWrap(True); self.msg.setFixedHeight(36); body.addWidget(self.msg)
        self.btn=GradientButton("Entrar"); self.btn.setFixedHeight(48); self.btn.clicked.connect(self.submit); body.addWidget(self.btn)
        self.name_input.returnPressed.connect(self.pass_input.setFocus); self.pass_input.returnPressed.connect(self.submit)
        self.caps_timer=QTimer(self); self.caps_timer.setInterval(250); self.caps_timer.timeout.connect(self.update_caps)
    def showEvent(self,event):
        self.caps_timer.start(); self.update_caps(); self.name_input.setFocus(); super().showEvent(event)
    def hideEvent(self,event):
        self.caps_timer.stop(); super().hideEvent(event)
    def update_caps(self):
        self.caps.setText("⚠ Caps Lock está ativado" if caps_lock_on() else "")
    def toggle_password(self):
        hidden=self.pass_input.echoMode()==QLineEdit.Password
        self.pass_input.setEchoMode(QLineEdit.Normal if hidden else QLineEdit.Password)
        self.eye_action.setIcon(eye_icon(not hidden))
    def show_message(self,text,error=False):
        # a mensagem some sozinha depois de 5 segundos
        show_feedback(self.msg,text,f"color:{'#ff5a7a' if error else '#6ee7a8'};font-size:13px;font-weight:600;")
    def submit(self):
        name=self.name_input.text().strip(); password=self.pass_input.text()
        if not name or not password:self.show_message("Preencha o nome e a senha.",True);return
        if len(name)>40 or len(password)>256:self.show_message("Nome ou senha muito longos.",True);return
        status,display=authenticate(name,password)
        if status=="wrong":self.show_message("Senha incorreta para esse nome.",True);return
        if status=="locked":self.show_message(Tf("Muitas tentativas. Tente de novo em {m} min.",m=max(1,math.ceil(display/60))),True);return
        if status=="badname":self.show_message("Nome inválido: use 3 a 32 letras, números, espaço, . _ -",True);return
        if status=="weak":self.show_message(Tf("A senha precisa ter pelo menos {n} caracteres.",n=MIN_PASSWORD),True);return
        if status=="hardware":self.show_message("Esta conta foi criada em outro computador (processador, placa-mãe ou placa de vídeo diferentes).",True);return
        if status=="limit":self.show_message(Tf("Limite de {n} contas atingido.",n=MAX_ACCOUNTS),True);return
        self.username=display; self.btn.setEnabled(False)
        self.show_message("Conta criada! Entrando..." if status=="created" else "Login efetuado! Entrando...")
        QTimer.singleShot(900,lambda:self.on_success(get_user(self.username),self.remember.isChecked()))
