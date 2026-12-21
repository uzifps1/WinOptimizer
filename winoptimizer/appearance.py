"""Tema claro/escuro e idioma."""

import re
from PySide6.QtCore import (
    QEvent,
    QObject,
)
from PySide6.QtGui import (
    QColor as _QColor,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QLabel,
    QLineEdit,
    QPushButton,
    QWidget,
)
from .translations import TRANSLATIONS


# ---------------------------------------------------------------------------
# TEMA (escuro/claro) E IDIOMA (pt/en)
# O tema claro troca as cores escuras por equivalentes claras no momento em que
# o estilo é aplicado; o roxo/azul de destaque é o mesmo nos dois temas.
# ---------------------------------------------------------------------------
THEME = "dark"


LANG = "pt"


_LIGHT = {
    "#050507": "#f3f2f8", "#0d0d13": "#ffffff", "#1c1730": "#dcd6ee", "#1a1726": "#e8e4f3",
    "#f2f2f5": "#17141f", "#8a8a99": "#5f5c70", "#9a9aab": "#5f5c70", "#12101a": "#ffffff",
    "#2a2340": "#cfc8e4", "#14111d": "#f1eff8", "#171420": "#f1eff8", "#211b2d": "#e6e2f2",
    "#211a30": "#e6e2f2", "#30283e": "#d5cfe6", "#15121f": "#ebe7f7", "#0a0a0f": "#faf9fd",
    "#1d1830": "#e6e2f2", "#2a1f45": "#cfc6ea", "#3a2a5c": "#bdb0e0", "#51416b": "#a597cf",
    "#c5c1d0": "#3d3950", "#c9c6d6": "#3d3950", "#d6d6e2": "#2e2a3c", "#d8c8ff": "#4a2f8f",
    "#6ee7a8": "#0f9d58", "#ff5a7a": "#d6284a", "#f0c674": "#b7791f", "#24151d": "#fdecf1",
    "#633044": "#e8b4c4", "#f2c6d2": "#7a1d38", "#c6c6c6": "#a9a4bd", "#b2b2b2": "#938eaa",
    "#e2e2e2": "#ffffff",
}


# ---------------------------------------------------------------------------
# ESQUEMAS DE COR (cor de destaque)
# O programa foi desenhado com o degradê roxo -> azul (padrão). Os outros esquemas trocam
# essas duas cores em todo o estilo, no momento em que ele é aplicado (como o tema claro).
# Formato: chave -> (nome, cor inicial do degradê, cor final do degradê)
# ---------------------------------------------------------------------------
DEFAULT_ACCENT = "roxo"
_BASE_START, _BASE_END = "#9b22d6", "#5a22ff"   # PURPLE e BLUE do config.py
SCHEMES = {
    "roxo":     ("Roxo e azul (padrão)", "#9b22d6", "#5a22ff"),
    "azul":     ("Azul",                 "#1e6fff", "#21c1ff"),
    "ciano":    ("Ciano",                "#009fb7", "#35e0c0"),
    "verde":    ("Verde",                "#0e9f5a", "#4cd97b"),
    "lima":     ("Verde-limão",          "#7bc618", "#d6e81c"),
    "amarelo":  ("Amarelo",              "#e09900", "#f2c200"),
    "laranja":  ("Laranja",              "#ff6a13", "#ffb020"),
    "vermelho": ("Vermelho",             "#d4203a", "#ff5a36"),
    "rosa":     ("Rosa",                 "#d6246e", "#ff7eb6"),
    # cores dos estilos (Neon, Sakura Vermelha, Flor de Cerejeira); não aparecem nas bolinhas de cor
    "skin_neon":        ("Neon",            "#2f6bff", "#a45cff"),
    "skin_sakura_red":  ("Sakura Vermelha", "#a3101f", "#ff2d3d"),
    "skin_sakura_pink": ("Flor de Cerejeira", "#e0489b", "#ff86c3"),
    "skin_glass_light": ("Cristal Claro", "#3b82f6", "#7cb2ff"),
}

SKIN_KEYS = ("none", "neon", "sakura_red", "sakura_pink", "glass_light")
SKIN = "none"


def set_skin(key):
    global SKIN
    SKIN = key if key in SKIN_KEYS else "none"
    if SKIN != "none":
        set_accent("skin_" + SKIN)


def get_skin():
    return SKIN

ACCENT = DEFAULT_ACCENT
_ACCENT_MAP = {}


def set_accent(key):
    global ACCENT, _ACCENT_MAP
    if key not in SCHEMES:
        key = DEFAULT_ACCENT
    ACCENT = key
    _ACCENT_MAP = {} if key == DEFAULT_ACCENT else {_BASE_START: SCHEMES[key][1], _BASE_END: SCHEMES[key][2]}


def get_accent():
    return ACCENT


def glow_strength():
    """Intensidade do brilho do fundo: o padrão é discreto; os outros esquemas ficam bem mais vivos."""
    return 1.0 if ACCENT == DEFAULT_ACCENT else 2.4


# Cores escuras "arroxeadas" do visual original. Nos outros esquemas elas ganham o tom do esquema:
# bordas finas (janela, menu lateral, cartões, botões, barra de rolagem) ficam bem coloridas e
# os fundos de cartões e campos ganham só um leve tom.
_TINT_KIND = {}
for _c in ("#1c1730", "#1a1726", "#2a2340", "#2a1f45", "#3a2a5c", "#51416b", "#30283e"):
    _TINT_KIND[_c] = "border"
for _c in ("#0a0a0f", "#0d0d13", "#12101a", "#14111d", "#15121f", "#171420", "#1d1830",
           "#211a30", "#211b2d"):
    _TINT_KIND[_c] = "surface"
_TINT_CACHE = {}


def _accent_hue():
    a, b = _QColor(SCHEMES[ACCENT][1]), _QColor(SCHEMES[ACCENT][2])
    mid = _QColor((a.red() + b.red()) // 2, (a.green() + b.green()) // 2, (a.blue() + b.blue()) // 2)
    return max(mid.hslHueF(), 0.0)


def _tint(color, kind, light):
    key = (color, kind, light, ACCENT)
    if key not in _TINT_CACHE:
        c = _QColor(color)
        _h, s, l, _a = c.getHslF()
        if light:                        # tema claro: só troca o tom, mantém brilho e saturação
            out = _QColor.fromHslF(_accent_hue(), s, l)
        elif kind == "border":
            out = _QColor.fromHslF(_accent_hue(), 0.55, min(l * 1.3, 0.45))
        else:
            out = _QColor.fromHslF(_accent_hue(), min(s, 0.22), l)
        _TINT_CACHE[key] = out.name()
    return _TINT_CACHE[key]


def accent_rgb(original, which=0):
    """Cor (r, g, b) para brilhos desenhados à mão: a original no padrão, a do esquema nos demais."""
    if ACCENT == DEFAULT_ACCENT:
        return original
    c = _QColor(SCHEMES[ACCENT][1 + which])
    return c.red(), c.green(), c.blue()


_HEX = re.compile(r"#[0-9a-fA-F]{6}\b")


def themed(text):
    """Aplica o esquema de cor e, no tema claro, troca as cores escuras pelas equivalentes claras."""
    if not isinstance(text, str) or (THEME != "light" and not _ACCENT_MAP):
        return text
    light = THEME == "light"
    def swap(m):
        color = m.group(0).lower()
        if color in _ACCENT_MAP:
            return _ACCENT_MAP[color]
        new = _LIGHT.get(color, m.group(0)) if light else m.group(0)
        if _ACCENT_MAP and color in _TINT_KIND:
            new = _tint(new, _TINT_KIND[color], light)
        return new
    return _HEX.sub(swap, text)


class QColor(_QColor):
    """QColor que já aceita as cores do tema (ex.: QColor("#14111d"))."""
    def __init__(self, *args):
        if len(args) == 1 and isinstance(args[0], str):
            args = (themed(args[0]),)
        super().__init__(*args)


_orig_set_style = QWidget.setStyleSheet


def _themed_set_style(self, sheet):
    _orig_set_style(self, themed(sheet))


try:
    QWidget.setStyleSheet = _themed_set_style
except Exception:   # se o Qt não permitir, só o tema claro perde o ajuste automático de cores
    pass


def _dict():
    return TRANSLATIONS.get(LANG)


def T(text):
    """Traduz um texto da interface quando o idioma é inglês; senão devolve o original."""
    table = _dict()
    return table.get(text, text) if table else text


def Tf(template, **kw):
    """Traduz um modelo de texto e preenche os valores."""
    return T(template).format(**kw)


def _translate_text(text):
    table = _dict()
    if not table or not text:
        return text
    if text in table:
        return table[text]
    if "\n\n" in text:
        return "\n\n".join(table.get(part, part) for part in text.split("\n\n"))
    return text


def translate_tree(root):
    """Traduz rótulos, botões e dicas de campo já criados dentro de root."""
    if _dict() is None:
        return
    for w in root.findChildren(QLabel):
        new = _translate_text(w.text())
        if new != w.text():
            w.setText(new)
    for b in root.findChildren(QPushButton):
        new = _translate_text(b.text())
        if new != b.text():
            b.setText(new)
    for e in root.findChildren(QLineEdit):
        new = _translate_text(e.placeholderText())
        if new != e.placeholderText():
            e.setPlaceholderText(new)
    for c in root.findChildren(QCheckBox):
        new = _translate_text(c.text())
        if new != c.text():
            c.setText(new)


class DialogTranslator(QObject):
    """Traduz qualquer diálogo quando ele é exibido (mensagens, confirmações, progresso)."""
    def eventFilter(self, obj, event):
        if _dict() is not None and event.type() == QEvent.Show and isinstance(obj, QDialog):
            translate_tree(obj)
        return False

def get_theme():
    return THEME


def get_lang():
    return LANG


def set_theme(value):
    global THEME
    THEME = value


def set_lang(value):
    global LANG
    LANG = value
