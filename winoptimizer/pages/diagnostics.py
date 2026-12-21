"""Aba Diagnóstico."""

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
from ..appearance import (
    T,
)
from ..config import (
    MUTED,
    UI_FONT,
)
from ..diagnostics import run_diagnostics
from ..dialogs import MessageDialog
from ..widgets import (
    card,
    clear_layout,
    divider,
    GradientButton,
    page_shell,
)
from ..workers import run_async


class DiagnosticsPage(QWidget):
    """Verificações de leitura: mostra o que pode estar limitando o PC, sem alterar nada."""
    ICONS = {"ok": ("✔", "#6ee7a8"), "warn": ("⚠", "#f0c674"), "info": ("ℹ", "#8a8a99")}

    def __init__(self, parent_window):
        super().__init__(); self.window_ref = parent_window
        scroll, lay = page_shell("Diagnóstico", "Verificações rápidas do seu computador, sem alterar nada.")
        root = QVBoxLayout(self); root.setContentsMargins(0, 0, 0, 0); root.addWidget(scroll)
        top = card(); tl = QHBoxLayout(top); tl.setContentsMargins(22, 16, 22, 16); tl.setSpacing(14)
        txt = QLabel("Memória, tela, discos, espaço livre, tempo ligado e internet. A análise leva alguns segundos.")
        txt.setWordWrap(True); txt.setStyleSheet(f"color:{MUTED};font-size:12px;"); tl.addWidget(txt, 1)
        self.run_btn = GradientButton("Analisar agora"); self.run_btn.setFixedHeight(42); self.run_btn.setMinimumWidth(160)
        self.run_btn.clicked.connect(self.run); tl.addWidget(self.run_btn); lay.addWidget(top)
        self.results = card(); self.rl = QVBoxLayout(self.results); self.rl.setContentsMargins(22, 12, 22, 12); self.rl.setSpacing(0)
        self.empty = QLabel("Clique em \"Analisar agora\" para começar."); self.empty.setStyleSheet(f"color:{MUTED};font-size:12px;")
        self.rl.addWidget(self.empty); lay.addWidget(self.results); lay.addStretch()

    def run(self):
        self.run_btn.setEnabled(False); self.run_btn.setText(T("Analisando..."))
        def done(items):
            self.run_btn.setEnabled(True); self.run_btn.setText(T("Analisar agora")); self.show_items(items)
        def failed(message):
            self.run_btn.setEnabled(True); self.run_btn.setText(T("Analisar agora"))
            MessageDialog.error(self, T("Não foi possível concluir"), message)
        run_async(self, run_diagnostics, done, failed)

    def show_items(self, items):
        clear_layout(self.rl)
        for i, (level, title, detail) in enumerate(items):
            if i: self.rl.addWidget(divider())
            row = QWidget(); hl = QHBoxLayout(row); hl.setContentsMargins(0, 12, 0, 12); hl.setSpacing(14)
            symbol, color = self.ICONS.get(level, self.ICONS["info"])
            icon = QLabel(symbol); icon.setFixedWidth(26); icon.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
            icon.setStyleSheet(f"color:{color};font-size:18px;font-weight:700;")
            texts = QVBoxLayout(); texts.setSpacing(2)
            t = QLabel(title); t.setFont(QFont(UI_FONT, 11, QFont.Weight.DemiBold))
            d = QLabel(detail); d.setWordWrap(True); d.setStyleSheet(f"color:{MUTED};font-size:12px;")
            texts.addWidget(t); texts.addWidget(d)
            hl.addWidget(icon, 0, Qt.AlignTop); hl.addLayout(texts, 1); self.rl.addWidget(row)
