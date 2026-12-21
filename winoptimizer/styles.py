"""Estilo geral (QSS) e aplicação de tema/idioma."""

from PySide6.QtWidgets import (
    QApplication,
)
from . import skins
from .appearance import get_accent, get_lang, get_skin, get_theme, set_accent, set_lang, set_skin, set_theme, themed
from .config import (
    BLUE,
    CARD,
    CARD_BORDER,
    MUTED,
    PREFS,
    PURPLE,
    TEXT,
)
from .storage import save_prefs
from .translations import LANGS


def skin_qss():
    """Ajustes do QSS para os estilos Neon / Sakura (menu em vidro, itens em pílula, campos arredondados)."""
    skin = skins.current()
    if not skin:
        return ""
    from PySide6.QtGui import QColor
    from .appearance import SCHEMES
    b1 = QColor(skin["border"][0])
    c1 = SCHEMES[get_accent()][1]
    base = QColor(skin["border"][1]) if skin["scene"] != "neon" else QColor(c1)
    def rgb(c): return f"rgb({c.red()},{c.green()},{c.blue()})"
    gl, gm, gd = rgb(base.darker(112)), rgb(base.darker(190)), rgb(base.darker(310))   # claro → escuro, da esquerda p/ direita
    edge = rgb(base.lighter(125))
    light = skin.get("theme") == "light"
    hover = "rgba(40,80,160,28)" if light else "rgba(255,255,255,20)"
    hover_text = skin["icon_idle"] if light else "white"
    field = "rgba(255,255,255,150)" if light else "rgba(0,0,0,100)"
    return f"""
QFrame#sidebar {{ background:transparent;border:none; }}
QFrame#card {{ background:transparent;border:none; }}
QScrollBar:vertical {{ background:transparent;border:none;width:12px;margin:4px 2px; }}
#navScroll QScrollBar:vertical {{ background:transparent;border:none;width:12px;margin:110px 2px; }}
QScrollBar::handle:vertical {{ background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {gl},stop:0.55 {gm},stop:1 {gd});border:1px solid {edge};border-radius:4px;min-height:34px; }}
QScrollBar::handle:vertical:hover {{ background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {edge},stop:0.55 {gl},stop:1 {gm}); }}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{ height:0;background:transparent; }}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical {{ background:transparent; }}
QPushButton#nav {{ border-radius:18px;padding:0 8px;color:{skin['icon_idle']};font-size:14px; }}
QPushButton#nav:hover {{ background:{hover};color:{hover_text}; }}
QPushButton#navHeader {{ background:transparent;border:none;text-align:left;padding:0 10px;color:{skin['icon_idle']};font-size:11px;font-weight:700;letter-spacing:1px; }}
QPushButton#navHeader:hover {{ color:{hover_text}; }}
QPushButton#nav:checked, QPushButton#seg:checked {{ color:white;font-weight:600;border:1px solid transparent;background:transparent; }}
QLineEdit {{ background:{field};border:1px solid rgba({b1.red()},{b1.green()},{b1.blue()},150);border-radius:22px; }}
QPushButton#seg {{ background:{field};border:1px solid rgba({b1.red()},{b1.green()},{b1.blue()},140);border-radius:18px; }}
QFrame#keybox {{ background:{field};border:1px solid rgba({b1.red()},{b1.green()},{b1.blue()},140); }}
"""


def full_style():
    return themed(STYLE + skin_qss())


def apply_appearance(theme=None, lang=None, accent=None, skin=None):
    """Troca tema/idioma/cor/estilo, salva e reaplica o estilo geral (a janela é recriada depois)."""
    if accent is not None:
        set_skin("none") if not str(accent).startswith("skin_") else None
        set_accent(accent); PREFS["accent"] = get_accent()
    if skin is not None:
        set_skin(skin)
        if skin != "none":
            want = "light" if skin == "glass_light" else "dark"   # cada estilo tem o seu tema
            set_theme(want); PREFS["theme"] = want
        else:
            set_accent("roxo")
        PREFS["accent"] = get_accent()
    if theme in ("dark", "light"):
        set_theme(theme); PREFS["theme"] = theme
        if (theme == "light") != (get_skin() == "glass_light") and get_skin() != "none":   # estilo e tema combinam: senão volta ao padrão
            set_skin("none"); set_accent("roxo"); PREFS["accent"] = "roxo"
    PREFS["skin"] = get_skin()
    if lang in LANGS:
        set_lang(lang); PREFS["lang"] = lang
    save_prefs()
    QApplication.instance().setStyleSheet(full_style())



def apply_account_look(prefs):
    """Ao entrar numa conta: usa o tema, idioma, cor e estilo dela. Retorna True se o visual mudou
    (aí a janela precisa ser recriada)."""
    before = (get_theme(), get_lang(), get_accent(), get_skin())
    PREFS.update(prefs)
    set_theme(prefs["theme"]); set_lang(prefs["lang"]); set_accent(prefs["accent"]); set_skin(prefs["skin"])
    PREFS["accent"] = get_accent()
    changed = before != (get_theme(), get_lang(), get_accent(), get_skin())
    if changed:
        QApplication.instance().setStyleSheet(full_style())
    return changed

STYLE=f"""
QWidget {{ color:{TEXT}; }}
QCheckBox {{ color:{MUTED};font-size:12px;spacing:8px; }}
QMenu {{ background:#12101a;color:{TEXT};border:1px solid #2a2340;padding:6px; }}
QMenu::item {{ padding:7px 22px;border-radius:6px; }}
QMenu::item:selected {{ background:#211b2d; }}
QMenu::separator {{ height:1px;background:#2a2340;margin:5px 8px; }}
QToolTip {{ background:#12101a;color:{TEXT};border:1px solid #3a2a5c;padding:6px; }}
QLabel {{ background:transparent; }}
QFrame#card {{ background:{CARD};border:1px solid {CARD_BORDER};border-radius:20px; }}
QFrame#sidebar {{ background:#0a0a0f;border:1px solid {CARD_BORDER};border-radius:22px; }}
QPushButton#nav {{ background:transparent;color:#9a9aab;border:none;border-radius:13px;padding:0 12px;text-align:left;font-size:14px; }}
QPushButton#nav:hover {{ background:#15121f;color:{TEXT}; }}
QPushButton#navHeader {{ background:transparent;border:none;text-align:left;padding:0 10px;color:#7d7d92;font-size:11px;font-weight:700;letter-spacing:1px; }}
QPushButton#navHeader:hover {{ color:{TEXT}; }}
QPushButton#nav:checked {{ color:white;font-weight:600;background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {PURPLE},stop:1 {BLUE}); }}
QLineEdit {{ background:#12101a;border:1px solid #2a2340;border-radius:15px;padding:0 18px;font-size:14px;selection-background-color:{BLUE}; }}
QLineEdit:focus {{ border:1px solid {PURPLE}; }}
QPushButton#seg {{ background:#12101a;border:1px solid #2a2340;border-radius:14px;color:#9a9aab;padding:0 4px;font-size:12px;font-weight:600; }}
QPushButton#seg:hover {{ border:1px solid {PURPLE};color:{TEXT}; }}
QPushButton#seg:checked {{ color:white;border:none;background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {PURPLE},stop:1 {BLUE}); }}
QFrame#keybox {{ background:#12101a;border:1px solid #2a2340;border-radius:16px; }}
QScrollBar:vertical {{ background:transparent;width:8px;margin:4px 0; }}
QScrollBar::handle:vertical {{ background:#2a2340;border-radius:4px;min-height:30px; }}
QScrollBar::handle:vertical:hover {{ background:{BLUE}; }}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{ height:0; }}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical {{ background:transparent; }}
QProgressBar {{ border:1px solid {CARD_BORDER};border-radius:5px;text-align:center; }}
QProgressBar::chunk {{ background:{PURPLE};border-radius:5px; }}
"""
