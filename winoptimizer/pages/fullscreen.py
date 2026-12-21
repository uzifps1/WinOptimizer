"""Cartão de otimizações de tela cheia por jogo."""

import os
from PySide6.QtCore import (
    Qt,
)
from PySide6.QtGui import (
    QFont,
)
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)
from ..appearance import (
    T,
)
from ..config import (
    INFO,
    MUTED,
    UI_FONT,
)
from ..dialogs import MessageDialog
from ..system import friendly_error, log, log_action
from ..tweaks import fso_list, fso_set
from ..widgets import (
    card,
    clear_layout,
    divider,
    GradientButton,
    InfoButton, show_feedback,
)
from .base import _OK, _ERR


class FullscreenCard(QWidget):
    """Desativa as otimizações de tela cheia do Windows só para os jogos que a pessoa escolher."""
    def __init__(self):
        super().__init__()
        outer=QVBoxLayout(self); outer.setContentsMargins(0,0,0,0)
        c=card(); outer.addWidget(c); self.box=QVBoxLayout(c); self.box.setContentsMargins(22,18,22,16); self.box.setSpacing(10)
        head=QHBoxLayout(); head.setSpacing(10)
        t=QLabel("Otimizações de tela cheia por jogo"); t.setFont(QFont(UI_FONT,12,QFont.Weight.DemiBold)); head.addWidget(t)
        ib=InfoButton(); ib.clicked.connect(lambda: MessageDialog.info(self.window(),INFO["fullscreen_opt"][0],INFO["fullscreen_opt"][1],"Entendi"))
        head.addWidget(ib); head.addStretch(); self.box.addLayout(head)
        d=QLabel("Escolha o arquivo .exe do jogo para desativar as otimizações de tela cheia só nele. Ajuda quando o jogo trava ou tem atraso nos comandos.")
        d.setWordWrap(True); d.setStyleSheet(f"color:{MUTED};font-size:12px;"); self.box.addWidget(d)
        add=GradientButton("Adicionar jogo..."); add.setFixedHeight(42); add.setMinimumWidth(190); add.clicked.connect(self.pick)
        self.box.addWidget(add,0,Qt.AlignLeft)
        self.list=QVBoxLayout(); self.list.setSpacing(0); self.box.addLayout(self.list)
        self.msg=QLabel(""); self.msg.setWordWrap(True); self.msg.setStyleSheet(f"color:{MUTED};font-size:12px;"); self.box.addWidget(self.msg)
        self.refresh()

    def say(self,text,ok=True):
        show_feedback(self.msg,text,_OK if ok else _ERR,"",f"color:{MUTED};font-size:12px;")

    def refresh(self):
        clear_layout(self.list)
        try: games=fso_list()
        except Exception as exc:
            log(f"Tela cheia: {exc}"); games=[]
        for i,path in enumerate(games):
            if i: self.list.addWidget(divider())
            row=QWidget(); rl=QHBoxLayout(row); rl.setContentsMargins(0,8,0,8); rl.setSpacing(12)
            col=QVBoxLayout(); col.setSpacing(1)
            name=QLabel(os.path.basename(path)); name.setFont(QFont(UI_FONT,10,QFont.Weight.DemiBold))
            where=QLabel(path); where.setStyleSheet(f"color:{MUTED};font-size:11px;"); where.setToolTip(path)
            col.addWidget(name); col.addWidget(where); rl.addLayout(col,1)
            undo=GradientButton("Reativar",False); undo.setFixedHeight(34); undo.setMinimumWidth(100)
            undo.clicked.connect(lambda checked=False,p=path:self.remove(p)); rl.addWidget(undo)
            self.list.addWidget(row)

    def pick(self):
        path,_=QFileDialog.getOpenFileName(self.window(),T("Escolha o jogo (.exe)"),"",T("Programas (*.exe)"))
        if not path: return
        try: self.say(fso_set(path,True),True); log_action(f"Tela cheia otimizada: {os.path.basename(path)} desativada")
        except Exception as exc: self.say(friendly_error(exc),False); log_action(f"Tela cheia: falhou ({friendly_error(exc)})",False)
        self.refresh()

    def remove(self,path):
        try: self.say(fso_set(path,False),True); log_action(f"Tela cheia otimizada: {os.path.basename(path)} reativada")
        except Exception as exc: self.say(friendly_error(exc),False); log_action(f"Tela cheia: falhou ({friendly_error(exc)})",False)
        self.refresh()
