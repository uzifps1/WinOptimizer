"""Aba Histórico."""

import os
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)
from ..appearance import (
    _translate_text,
)
from ..config import (
    MUTED,
)
from ..system import APP_DIR, friendly_error, read_actions
from ..widgets import (
    card,
    GradientButton,
    page_shell,
    show_feedback,
)
from .base import _OK, _ERR


class HistoryPage(QWidget):
    """Histórico: o que o WinOptimizer fez neste computador (útil para suporte)."""
    def __init__(self, parent_window):
        super().__init__(); self.window_ref = parent_window
        scroll, lay = page_shell("Histórico", "O que você alterou com o WinOptimizer nesta conta")
        root = QVBoxLayout(self); root.setContentsMargins(0, 0, 0, 0); root.addWidget(scroll)
        c = card(); cl = QVBoxLayout(c); cl.setContentsMargins(22, 16, 22, 16); cl.setSpacing(12)
        self.box = QPlainTextEdit(); self.box.setReadOnly(True); self.box.setMinimumHeight(330)
        self.box.setStyleSheet("QPlainTextEdit{background:rgba(0,0,0,110);color:#d6d6e2;border:1px solid #1c1730;border-radius:12px;padding:10px;font-family:Consolas;font-size:11px;}")
        self.box.setPlaceholderText(_translate_text("Nenhuma ação registrada ainda."))
        cl.addWidget(self.box)
        row = QHBoxLayout(); row.setSpacing(10)
        for text, fn in (("Atualizar", self.refresh), ("Copiar", self.copy), ("Abrir pasta", self.open_folder)):
            b = GradientButton(text, False); b.setFixedHeight(36); b.setMinimumWidth(120); b.clicked.connect(fn); row.addWidget(b)
        self.note = QLabel(""); self.note.setStyleSheet(f"color:{MUTED};font-size:12px;"); row.addWidget(self.note, 1)
        cl.addLayout(row); lay.addWidget(c); lay.addStretch()
        self.refresh()

    def _text(self):
        return "\n".join(f"{when.replace('T', ' ')}  {'✔' if ok else '✖'}  {text}" for when, ok, text in read_actions())

    def refresh(self):
        self.box.setPlainText(self._text())

    def copy(self):
        QApplication.clipboard().setText(self._text())
        show_feedback(self.note, "Copiado!", _OK, "", f"color:{MUTED};font-size:12px;")

    def open_folder(self):
        try: os.startfile(str(APP_DIR))
        except Exception as exc: show_feedback(self.note, friendly_error(exc), _ERR, "", f"color:{MUTED};font-size:12px;")

    def showEvent(self, event):
        self.refresh(); super().showEvent(event)
