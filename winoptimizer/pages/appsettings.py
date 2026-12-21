"""Aba Configurações."""

from PySide6.QtCore import (
    Qt,
)
from PySide6.QtGui import (
    QFont,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
from ..accounts import (
    clear_remember,
    load_remember,
    save_remember,
)
from ..appearance import (
    get_accent,
    get_lang,
    get_skin,
    get_theme,
    SCHEMES,
    T,
    Tf,
)
from ..config import (
    MUTED,
    PREFS,
    SESSION,
    UI_FONT,
)
from ..dialogs import MessageDialog
from ..storage import (
    save_prefs,
)
from ..styles import apply_appearance
from ..system import log
from ..widgets import (
    AccentSwatch,
    card,
    divider,
    PillButton,
    GradientButton, page_shell,
)
from .base import SettingRow


class AppSettingsPage(QWidget):
    """Conta, aparência (tema/idioma) e comportamento do programa."""
    def __init__(self, parent_window):
        super().__init__(); self.window_ref = parent_window; self._groups = []
        scroll, lay = page_shell("Configurações", "Ajustes do programa, conta e aparência")
        root = QVBoxLayout(self); root.setContentsMargins(0, 0, 0, 0); root.addWidget(scroll)
        # Conta
        c = card(); cl = QVBoxLayout(c); cl.setContentsMargins(22, 16, 22, 16); cl.setSpacing(12)
        t = QLabel("Conta"); t.setFont(QFont(UI_FONT, 12, QFont.Weight.DemiBold)); cl.addWidget(t)
        row = QHBoxLayout()
        who = QLabel(Tf("Conectado como {u}", u=SESSION.get("name") or ""))
        who.setStyleSheet(f"color:{MUTED};font-size:13px;"); row.addWidget(who, 1)
        out = GradientButton("Sair da conta", False); out.setFixedHeight(36); out.setMinimumWidth(120); out.setMaximumWidth(170); out.clicked.connect(parent_window.logout)
        row.addWidget(out); cl.addLayout(row)
        lay.addWidget(c)
        # Aparência
        a = card(); al = QVBoxLayout(a); al.setContentsMargins(22, 16, 22, 16); al.setSpacing(12)
        t = QLabel("Aparência"); t.setFont(QFont(UI_FONT, 12, QFont.Weight.DemiBold)); al.addWidget(t)
        al.addLayout(self._segmented("Tema", [("dark", "Escuro"), ("light", "Claro")], get_theme(), self.on_theme)); al.addWidget(divider())
        al.addLayout(self._segmented("Estilo", [("none", "Padrão"), ("neon", "Neon"), ("sakura_red", "Sakura Vermelha"), ("sakura_pink", "Flor de Cerejeira"), ("glass_light", "Cristal Claro")], get_skin(), self.on_skin)); al.addWidget(divider())
        al.addLayout(self._segmented("Idioma", [("pt", "Português"), ("en", "English"), ("es", "Español"), ("zh", "中文"), ("ru", "Русский")], get_lang(), self.on_lang)); al.addWidget(divider())
        # Esquema de cores (cor de destaque do programa)
        cr = QHBoxLayout(); cr.setSpacing(14)
        cname = QLabel("Cor"); cname.setFixedWidth(90); cname.setStyleSheet(f"color:{MUTED};font-size:13px;"); cr.addWidget(cname)
        for key, (label, c1, c2) in SCHEMES.items():
            if key.startswith("skin_"): continue   # cores dos estilos não aparecem aqui
            sw = AccentSwatch(c1, c2, key == get_accent()); sw.setToolTip(T(label))
            sw.clicked.connect(lambda k=key: self.on_accent(k)); cr.addWidget(sw)
        cr.addStretch(); al.addLayout(cr); al.addWidget(divider())
        rr = QHBoxLayout(); rr.setSpacing(14)
        rtxt = QLabel("Se o visual ficou estranho, volte ao tema escuro, estilo padrão e cor roxa."); rtxt.setWordWrap(True); rtxt.setStyleSheet(f"color:{MUTED};font-size:12px;"); rr.addWidget(rtxt, 1)
        rbtn = GradientButton("Restaurar visual padrão", False); rbtn.setFixedHeight(36); rbtn.setMinimumWidth(120); rbtn.setMaximumWidth(190)
        rbtn.clicked.connect(self.on_reset_look); rr.addWidget(rbtn); al.addLayout(rr)
        lay.addWidget(a)
        # Backup das configurações
        k = card(); kl = QVBoxLayout(k); kl.setContentsMargins(22, 16, 22, 16); kl.setSpacing(12)
        t = QLabel("Backup das configurações"); t.setFont(QFont(UI_FONT, 12, QFont.Weight.DemiBold)); kl.addWidget(t)
        kt = QLabel("Salve as opções que você usa em um arquivo e aplique de novo depois de formatar o PC ou em outro computador."); kt.setWordWrap(True)
        kt.setStyleSheet(f"color:{MUTED};font-size:12px;"); kl.addWidget(kt)
        kr = QHBoxLayout(); kr.setSpacing(12)
        ex = GradientButton("Exportar configurações", False); ex.setFixedHeight(36); ex.setMinimumWidth(170); ex.clicked.connect(parent_window.export_setup)
        im = GradientButton("Importar configurações", False); im.setFixedHeight(36); im.setMinimumWidth(170); im.clicked.connect(parent_window.import_setup)
        kr.addWidget(ex); kr.addWidget(im); kr.addStretch(); kl.addLayout(kr)
        lay.addWidget(k)
        # Comportamento
        b = card(); bl = QVBoxLayout(b); bl.setContentsMargins(22, 10, 22, 10); bl.setSpacing(0)
        t = QLabel("Comportamento"); t.setFont(QFont(UI_FONT, 12, QFont.Weight.DemiBold)); bl.addWidget(t)
        self.tray_row = SettingRow("Minimizar para a bandeja",
            "Ao minimizar, o programa vai para perto do relógio e continua acessível por lá.", PREFS.get("tray", True))
        self.tray_row.toggle.toggled.connect(self.on_tray)
        self.keep_row = SettingRow("Manter conectado neste PC",
            "Entra automaticamente por até 7 dias neste usuário do Windows.", load_remember() == SESSION.get("name"))
        self.keep_row.toggle.toggled.connect(self.on_keep)
        bl.addWidget(self.tray_row); bl.addWidget(divider()); bl.addWidget(self.keep_row)
        lay.addWidget(b); lay.addStretch()

    def showEvent(self, event):
        super().showEvent(event)

    def _segmented(self, label, options, current, on_change):
        box = QHBoxLayout(); box.setSpacing(10)
        name = QLabel(label); name.setFixedWidth(90); name.setStyleSheet(f"color:{MUTED};font-size:13px;"); box.addWidget(name)
        group = QButtonGroup(self); group.setExclusive(True); self._groups.append(group)
        for key, text in options:
            btn = PillButton(text); btn.setObjectName("seg"); btn.setCheckable(True); btn.setFixedHeight(36); btn.setMinimumWidth(70); btn.setMaximumWidth(140); btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            btn.setCursor(Qt.PointingHandCursor); btn.setChecked(key == current); group.addButton(btn)
            btn.clicked.connect(lambda checked=False, k=key: on_change(k)); box.addWidget(btn, 1)
        box.addStretch(0); return box

    def on_reset_look(self):
        """Volta tema, estilo e cor ao padrão (o idioma não muda)."""
        if (get_theme(), get_skin(), get_accent()) == ("dark", "none", "roxo"):
            MessageDialog.info(self.window(), "Restaurar visual padrão", "O visual já está no padrão.", "Entendi"); return
        if self.window_ref.confirm_leave_task():
            apply_appearance(theme="dark", skin="none", accent="roxo"); self.window_ref.rebuild_ui()

    def on_theme(self, key):
        if key != get_theme() and self.window_ref.confirm_leave_task():
            apply_appearance(theme=key); self.window_ref.rebuild_ui()

    def on_skin(self, key):
        if key != get_skin() and self.window_ref.confirm_leave_task():
            apply_appearance(skin=key); self.window_ref.rebuild_ui()

    def on_accent(self, key):
        if key != get_accent() and self.window_ref.confirm_leave_task():
            apply_appearance(accent=key); self.window_ref.rebuild_ui()

    def on_lang(self, key):
        if key != get_lang() and self.window_ref.confirm_leave_task():
            apply_appearance(lang=key); self.window_ref.rebuild_ui()

    def on_tray(self, checked):
        PREFS["tray"] = bool(checked); save_prefs()

    def on_keep(self, checked):
        try:
            save_remember(SESSION["name"]) if checked and SESSION.get("name") else clear_remember()
        except Exception as exc:
            log(f"Manter conectado: {exc}")
