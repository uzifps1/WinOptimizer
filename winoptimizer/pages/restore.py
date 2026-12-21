"""Aba Desfazer alterações: devolve ao Windows o que o WinOptimizer mudou."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .. import skins
from ..appearance import T, Tf
from ..config import MUTED, UI_FONT
from ..widgets import FlowLayout, GradientButton, card, divider, page_shell


def _chip(text):
    c = QLabel(text)
    c.setStyleSheet("color:#7cb2ff;background:rgba(124,178,255,34);border:1px solid rgba(124,178,255,110);"
                    "border-radius:11px;padding:4px 12px;font-size:12px;font-weight:600;")
    return c


class RestorePage(QWidget):
    """Mostra quantas alterações podem ser desfeitas e o que cada uma é."""
    def __init__(self, parent_window):
        super().__init__(); self.window_ref = parent_window
        scroll, lay = page_shell("Desfazer alterações", "Devolva o Windows ao jeito que estava antes das otimizações")
        root = QVBoxLayout(self); root.setContentsMargins(0, 0, 0, 0); root.addWidget(scroll)

        hero = card(); hl = QHBoxLayout(hero); hl.setContentsMargins(26, 22, 26, 22); hl.setSpacing(22)
        badge = QLabel(); badge.setFixedSize(76, 76); badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet("background:rgba(124,92,255,45);border:1px solid rgba(160,140,255,120);border-radius:38px;")
        badge.setPixmap(skins.icon("undo", "#b9a8ff", 38, 1.8)); hl.addWidget(badge)
        txt = QVBoxLayout(); txt.setSpacing(4)
        self.count = QLabel(""); self.count.setFont(QFont(UI_FONT, 15, QFont.Weight.DemiBold)); self.count.setWordWrap(True)
        self.sub = QLabel(""); self.sub.setWordWrap(True); self.sub.setStyleSheet(f"color:{MUTED};font-size:13px;")
        txt.addWidget(self.count); txt.addWidget(self.sub); hl.addLayout(txt, 1)
        self.btn = GradientButton("Desfazer tudo"); self.btn.setFixedHeight(46); self.btn.setMinimumWidth(170)
        self.btn.clicked.connect(parent_window.restore_settings); hl.addWidget(self.btn, 0, Qt.AlignVCenter)
        lay.addWidget(hero)
        warn = QLabel("Reinicie o computador depois de desfazer: algumas configurações só voltam ao normal após reiniciar.")
        warn.setWordWrap(True)
        warn.setStyleSheet("color:#f0c674;background:rgba(240,198,116,30);border:1px solid rgba(240,198,116,110);border-radius:14px;padding:10px 16px;font-size:12px;font-weight:600;")
        lay.addWidget(warn)

        self.listc = card(); self.ll = QVBoxLayout(self.listc); self.ll.setContentsMargins(26, 18, 26, 20); self.ll.setSpacing(12)
        t = QLabel("O que será desfeito"); t.setFont(QFont(UI_FONT, 12, QFont.Weight.DemiBold)); self.ll.addWidget(t)
        self.chip_box = QWidget(); self.chips = FlowLayout(self.chip_box, 8)
        self.ll.addWidget(self.chip_box)
        lay.addWidget(self.listc)

        note = card(); nl = QVBoxLayout(note); nl.setContentsMargins(26, 18, 26, 20); nl.setSpacing(10)
        nt = QLabel("O que não volta por aqui"); nt.setFont(QFont(UI_FONT, 12, QFont.Weight.DemiBold)); nl.addWidget(nt)
        for head, body in (("Apps removidos", "Reinstale na aba Remover apps, em \"Removidos por você\"."),
                           ("Arquivos já limpos", "Lixeira, logs, caches e relatórios apagados não podem ser recuperados.")):
            if head != "Apps removidos": nl.addWidget(divider())
            row = QVBoxLayout(); row.setSpacing(2)
            h = QLabel(head); h.setFont(QFont(UI_FONT, 11, QFont.Weight.DemiBold))
            b = QLabel(body); b.setWordWrap(True); b.setStyleSheet(f"color:{MUTED};font-size:12px;")
            row.addWidget(h); row.addWidget(b); nl.addLayout(row)
        lay.addWidget(note); lay.addStretch()
        self.refresh_restore()

    def refresh_restore(self):
        from ..tweaks import describe_restore
        try: info = describe_restore()
        except Exception: info = {"total": 0, "registry": 0, "power": False, "defrag": False, "dns": False, "fso": 0, "xbox": False}
        n = info["total"]
        self.count.setText(Tf("{n} alteração(ões) feita(s) neste computador", n=n) if n else T("Nada para desfazer no momento."))
        self.sub.setText(T("Valem para todas as contas deste PC, porque mudam o próprio Windows. Desfazer devolve os valores originais de tudo que o WinOptimizer alterou.") if n
                         else T("O WinOptimizer ainda não alterou nada neste computador."))
        self.btn.setEnabled(n > 0)
        while self.chips.count():
            item = self.chips.takeAt(0)
            if item.widget(): item.widget().hide(); item.widget().deleteLater()
        names = []
        if info["registry"]: names.append(Tf("{n} ajuste(s) do Windows", n=info["registry"]))
        if info["power"]: names.append(T("Plano de energia original"))
        if info["defrag"]: names.append(T("Desfragmentação agendada"))
        if info["dns"]: names.append("DNS")
        if info["fso"]: names.append(Tf("Tela cheia otimizada de {n} jogo(s)", n=info["fso"]))
        if info["xbox"]: names.append(T("Serviços do Xbox"))
        for name in names: self.chips.addWidget(_chip(name))
        if not names: self.chips.addWidget(_chip(T("Nada por enquanto")))
        self.chip_box.updateGeometry()

    def showEvent(self, event):
        self.refresh_restore(); super().showEvent(event)
