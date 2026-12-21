"""Aba Remover apps: lista em cartões, busca e reinstalação dos apps removidos por aqui."""

import zlib

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)
from ..appearance import (
    _translate_text,
    get_theme,
    T,
    Tf,
)
from ..config import (
    APPX_APPS,
    MUTED,
    UI_FONT,
)
from ..dialogs import MessageDialog
from ..system import log, log_action
from ..tweaks import appx_installed, appx_reinstall, appx_remove, appx_removed_record
from ..widgets import (
    card,
    CheckBox,
    clear_layout,
    GradientButton,
    page_shell,
    show_feedback,
)
from ..workers import run_async
from .base import _OK, _ERR

_COLORS = [("#ff7a59", "#ff3d71"), ("#7c5cff", "#4f8bff"), ("#19c3a6", "#2f8fff"), ("#ffb347", "#ff6a3d"),
           ("#ff5fa2", "#b05cff"), ("#43d17a", "#1aa6a0"), ("#4fb4ff", "#5b6cff")]


def _app_icon(label):
    """Quadrado arredondado colorido com a inicial do app (cor fixa para cada nome)."""
    a, b = _COLORS[zlib.crc32(label.encode("utf-8")) % len(_COLORS)]
    icon = QLabel(label.strip()[:1].upper()); icon.setFixedSize(44, 44); icon.setAlignment(Qt.AlignCenter)
    icon.setStyleSheet(f"color:white;font-size:19px;font-weight:700;border-radius:14px;"
                       f"background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {a},stop:1 {b});")
    return icon


class AppTile(QFrame):
    """Cartão de um app. Clicar em qualquer parte marca ou desmarca; no modo "reinstalar" mostra um botão."""
    def __init__(self, label, desc, reinstall=None):
        super().__init__()
        self.label = label; self.desc = desc; self.cb = None
        self.setObjectName("appTile"); self.setAttribute(Qt.WA_StyledBackground, True); self.setMinimumHeight(70)
        lay = QHBoxLayout(self); lay.setContentsMargins(14, 10, 14, 10); lay.setSpacing(14)
        lay.addWidget(_app_icon(label))
        txt = QVBoxLayout(); txt.setSpacing(1)
        n = QLabel(label); n.setFont(QFont(UI_FONT, 11, QFont.Weight.DemiBold))
        d = QLabel(desc); d.setWordWrap(True); d.setStyleSheet(f"color:{MUTED};font-size:11px;")
        txt.addWidget(n); txt.addWidget(d); lay.addLayout(txt, 1)
        if reinstall is None:
            self.cb = CheckBox(""); self.cb.toggled.connect(self._style); lay.addWidget(self.cb, 0, Qt.AlignVCenter)
            self.setCursor(Qt.PointingHandCursor)
        else:
            self.btn = GradientButton("Reinstalar", False); self.btn.setFixedHeight(34); self.btn.setMinimumWidth(110)
            self.btn.clicked.connect(reinstall); lay.addWidget(self.btn, 0, Qt.AlignVCenter)
        self._style()

    def _style(self, *_):
        on = bool(self.cb and self.cb.isChecked())
        light = get_theme() == "light"
        if light:   # tema claro: cartão branco mais opaco
            base, hover_fill, sel = "rgba(255,255,255,200)", "rgba(255,255,255,225)", "rgba(210,225,255,235)"
        else:       # tema escuro: fundo bem escuro para o texto se destacar
            base, hover_fill, sel = "rgba(8,6,12,140)", "rgba(8,6,12,165)", "rgba(14,24,48,175)"
        border = "rgba(124,178,255,210)" if on else ("rgba(0,0,0,40)" if light else "rgba(255,255,255,30)")
        fill = sel if on else base
        hover = fill if on else hover_fill
        self.setStyleSheet(f"#appTile{{background:{fill};border:1px solid {border};border-radius:16px;}}#appTile:hover{{background:{hover};}}")

    def mousePressEvent(self, event):
        if self.cb is not None and event.button() == Qt.LeftButton:
            self.cb.setChecked(not self.cb.isChecked())
        super().mousePressEvent(event)


def _title(text, sub=None):
    box = QVBoxLayout(); box.setSpacing(1)
    t = QLabel(text); t.setFont(QFont(UI_FONT, 13, QFont.Weight.DemiBold)); box.addWidget(t)
    if sub:
        s = QLabel(sub); s.setStyleSheet(f"color:{MUTED};font-size:12px;"); box.addWidget(s)
    return box


class AppsPage(QWidget):
    """Remove aplicativos que já vêm instalados no Windows (lista segura, escolhida a dedo)."""
    def __init__(self, parent_window):
        super().__init__()
        self.window_ref = parent_window; self.tiles = {}; self._loaded = False
        scroll, lay = page_shell("Remover apps", "Tire do Windows os aplicativos que vêm instalados e você não usa")
        root = QVBoxLayout(self); root.setContentsMargins(0, 0, 0, 0); root.addWidget(scroll)

        bar = card(); bl = QHBoxLayout(bar); bl.setContentsMargins(18, 12, 18, 12); bl.setSpacing(10)
        self.search = QLineEdit(); self.search.setPlaceholderText(T("Buscar app…")); self.search.setClearButtonEnabled(True)
        self.search.setFixedHeight(38); self.search.setMinimumWidth(180)
        self.search.setStyleSheet("QLineEdit{border-radius:19px;padding:0 14px;font-size:13px;}")
        self.search.textChanged.connect(self.apply_filter)
        self.counter = QLabel(""); self.counter.setStyleSheet(f"color:{MUTED};font-size:12px;font-weight:600;")
        self.all_btn = GradientButton("Selecionar todos", False); self.all_btn.setFixedHeight(38); self.all_btn.clicked.connect(self.select_all)
        self.rm_btn = GradientButton("Remover selecionados"); self.rm_btn.setFixedHeight(38); self.rm_btn.setMinimumWidth(190); self.rm_btn.clicked.connect(self.remove)
        bl.addWidget(self.search, 1); bl.addWidget(self.counter); bl.addWidget(self.all_btn); bl.addWidget(self.rm_btn)
        lay.addWidget(bar)
        self.msg = QLabel(""); self.msg.setWordWrap(True); self.msg.setStyleSheet(f"color:{MUTED};font-size:12px;"); lay.addWidget(self.msg)

        lay.addLayout(_title("Instalados neste PC", "Marque os que você quer tirar do Windows"))
        self.grid_host = QWidget(); self.grid = QGridLayout(self.grid_host); self.grid.setContentsMargins(0, 0, 0, 0); self.grid.setSpacing(10)
        self.grid.setColumnStretch(0, 1); self.grid.setColumnStretch(1, 1)
        lay.addWidget(self.grid_host)
        self.info = QLabel(""); self.info.setStyleSheet(f"color:{MUTED};font-size:12px;"); lay.addWidget(self.info)

        self.removed_title = QWidget(); rl = QVBoxLayout(self.removed_title); rl.setContentsMargins(0, 8, 0, 0)
        rl.addLayout(_title("Removidos por você", "Removeu sem querer? Reinstale com um clique"))
        lay.addWidget(self.removed_title)
        self.removed_host = QWidget(); self.removed_grid = QGridLayout(self.removed_host); self.removed_grid.setContentsMargins(0, 0, 0, 0); self.removed_grid.setSpacing(10)
        self.removed_grid.setColumnStretch(0, 1); self.removed_grid.setColumnStretch(1, 1)
        lay.addWidget(self.removed_host)

        note = QLabel("Nada que o Windows precisa para funcionar está na lista. Se o app não voltar sozinho, a Microsoft Store abre na página dele.")
        note.setWordWrap(True); note.setStyleSheet(f"color:{MUTED};font-size:11px;"); lay.addWidget(note)
        lay.addStretch()
        for b in (self.all_btn, self.rm_btn): b.setEnabled(False)
        self.removed_title.hide()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._loaded:
            self._loaded = True; self.reload()

    def say(self, text, ok=True, persistent=False):
        show_feedback(self.msg, text, _OK if ok else _ERR, "", f"color:{MUTED};font-size:12px;", persistent=persistent)

    def _fill(self, grid, tiles):
        for i, tile in enumerate(tiles): grid.addWidget(tile, i // 2, i % 2)

    def reload(self):
        clear_layout(self.grid); clear_layout(self.removed_grid); self.tiles = {}
        self.info.setText(_translate_text("Procurando os aplicativos instalados..."))
        for b in (self.all_btn, self.rm_btn): b.setEnabled(False)
        def scan():
            return appx_installed(), appx_removed_record()
        def done(result):
            found, record = result
            labels = {p: (l, d) for p, l, d in APPX_APPS}
            self.info.setText("" if found else _translate_text("Nenhum dos aplicativos da lista está instalado neste usuário."))
            tiles = []
            for package in found:
                label, desc = labels[package]
                tile = AppTile(T(label), T(desc)); tile.cb.toggled.connect(self.update_counter)
                self.tiles[package] = tile; tiles.append(tile)
            self._fill(self.grid, tiles)
            gone = [p for p in record if p not in found and p in labels]
            rtiles = []
            for package in gone:
                label, desc = labels[package]
                rtiles.append(AppTile(T(label), T(desc), reinstall=lambda checked=False, p=package: self.reinstall(p)))
            self._fill(self.removed_grid, rtiles)
            self.removed_title.setVisible(bool(rtiles)); self.removed_host.setVisible(bool(rtiles))
            for b in (self.all_btn, self.rm_btn): b.setEnabled(bool(found))
            self.apply_filter(); self.update_counter()
        def failed(message):
            self.info.setText(_translate_text("Não foi possível listar os aplicativos.")); log(f"Apps: {message}")
        run_async(self, scan, done, failed)

    def apply_filter(self, *_):
        q = self.search.text().strip().lower()
        for tile in self.tiles.values():
            tile.setVisible(not q or q in tile.label.lower() or q in tile.desc.lower())

    def update_counter(self, *_):
        n = sum(1 for t in self.tiles.values() if t.cb.isChecked())
        self.counter.setText(Tf("{n} selecionado(s)", n=n) if n else "")

    def select_all(self):
        visible = [t for t in self.tiles.values() if t.isVisible()]
        everything = all(t.cb.isChecked() for t in visible)
        for t in visible: t.cb.setChecked(not everything)

    def remove(self):
        chosen = [p for p, t in self.tiles.items() if t.cb.isChecked()]
        if not chosen:
            self.say("Marque pelo menos um aplicativo.", False); return
        if not MessageDialog.ask(self, "Remover aplicativos?", Tf("Serão removidos {n} aplicativo(s) deste usuário. Você poderá reinstalar depois nesta mesma aba, em \"Removidos por você\".", n=len(chosen)), "Remover", "Cancelar"):
            return
        for b in (self.all_btn, self.rm_btn): b.setEnabled(False)
        self.say("Removendo... isso pode levar alguns minutos.", True, persistent=True)
        def done(result):
            ok = sum(1 for v in result.values() if v == "ok"); bad = sum(1 for v in result.values() if v == "fail")
            log_action(f"Remover apps: {ok} removido(s), {bad} falha(s) — {', '.join(chosen)}"[:280], bad == 0)
            self.say(Tf("{ok} removido(s), {bad} não foi possível remover.", ok=ok, bad=bad) if bad else Tf("{ok} aplicativo(s) removido(s).", ok=ok), bad == 0)
            self.reload()
        def failed(message):
            self.say(Tf("Falha: {m}", m=message), False); self.reload()
        run_async(self, lambda: appx_remove(chosen), done, failed, critical=True)

    def reinstall(self, package):
        self.say("Reinstalando... aguarde.", True, persistent=True)
        def done(result):
            log_action(f"Reinstalar app: {package} — {result}", result != "fail")
            if result == "ok": self.say("App reinstalado.", True)
            elif result == "store": self.say("Abri a Microsoft Store na página do app: clique em Instalar.", True)
            else: self.say("Não foi possível reinstalar. Procure o app na Microsoft Store.", False)
            self.reload()
        def failed(message):
            self.say(Tf("Falha: {m}", m=message), False)
        run_async(self, lambda: appx_reinstall(package), done, failed, critical=True)
