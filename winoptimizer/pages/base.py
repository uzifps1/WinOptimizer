"""Peças comuns às páginas: linha de opção (com selo de impacto) e página com cadeado."""

from PySide6.QtCore import (
    Qt,
)
from PySide6.QtGui import (
    QFont,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)
from ..impact import IMPACTS, impact_for
from ..appearance import (
    T,
)
from ..config import (
    MUTED,
    UI_FONT,
)
from ..dialogs import MessageDialog
from ..widgets import (
    GradientButton,
    InfoButton,
    Toggle,
)


class SettingRow(QWidget):
    def __init__(self, title, desc, checked=False, setting_id=None, action_text=None, info=None, warning=None, parent=None):
        super().__init__(parent)
        self.setting_id=setting_id; self.title=title
        self.setObjectName("settingRow"); self.setAttribute(Qt.WA_StyledBackground, True)
        lay=QHBoxLayout(self); lay.setContentsMargins(4,12,4,12); lay.setSpacing(10)
        texts=QVBoxLayout(); texts.setSpacing(2)
        t=QLabel(title); t.setFont(QFont(UI_FONT,11,QFont.Weight.DemiBold))
        head=QHBoxLayout(); head.setSpacing(8); head.addWidget(t)
        if setting_id:   # selo: Seguro / Reversível / Reinicia o PC / Não volta
            label,tip,color=IMPACTS[impact_for(setting_id,bool(action_text))]
            r,g,b=int(color[1:3],16),int(color[3:5],16),int(color[5:7],16)
            badge=QLabel(T(label)); badge.setToolTip(T(tip))
            badge.setStyleSheet(f"color:{color};background:rgba({r},{g},{b},34);border:1px solid rgba({r},{g},{b},120);border-radius:9px;padding:1px 8px;font-size:10px;font-weight:700;")
            head.addWidget(badge)
        head.addStretch()
        d=QLabel(desc); d.setStyleSheet(f"color:{MUTED};font-size:12px;"); d.setWordWrap(True)
        texts.addLayout(head); texts.addWidget(d)
        if warning:
            w=QLabel(warning); w.setWordWrap(True); w.setStyleSheet("color:#f0c674;font-size:12px;font-weight:600;")
            texts.addWidget(w)
        lay.addLayout(texts,1)
        self.toggle=None; self.button=None
        if info:
            ib=InfoButton()
            ib.clicked.connect(lambda: MessageDialog.info(self.window(), info[0], info[1], "Entendi"))
            lay.addWidget(ib,0,Qt.AlignVCenter)
        if action_text:
            self.button=GradientButton(action_text,False); self.button.setFixedHeight(38)
            self.button.setMinimumWidth(80 if len(action_text)<=3 else 130)
            lay.addWidget(self.button,0,Qt.AlignVCenter)
        else:
            self.toggle=Toggle(checked); lay.addWidget(self.toggle,0,Qt.AlignVCenter)




_OK="color:#6ee7a8;font-size:12px;font-weight:600;"
_ERR="color:#ff5a7a;font-size:12px;font-weight:600;"
