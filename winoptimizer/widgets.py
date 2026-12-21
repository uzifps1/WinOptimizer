"""Componentes visuais reutilizáveis."""

import base64
import math
import os
import sys
from PySide6.QtCore import (
    Property,
    QPoint,
    QRect,
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QFont,
    QFontDatabase,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
from .appearance import _QColor as RawColor, _translate_text, accent_rgb, get_theme, glow_strength, QColor, T
from .config import (
    BG,
    BLUE,
    FONT,
    KNOB,
    LINE,
    MUTED,
    OFF_A,
    OFF_B,
    PURPLE,
    UI_FONT,
)
from . import skins
from .icon_data import APP_ICON_B64


def mix(c1, c2, t):
    a, b = QColor(c1), QColor(c2)
    return QColor(
        int(a.red() + (b.red() - a.red()) * t),
        int(a.green() + (b.green() - a.green()) * t),
        int(a.blue() + (b.blue() - a.blue()) * t),
    )


def gradient(p1, p2):
    g = QLinearGradient(p1, p2)
    g.setColorAt(0, QColor(PURPLE))
    g.setColorAt(1, QColor(BLUE))
    return g


def load_gothic_font():
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for filename in ("PirataOne-Regular.ttf", "UnifrakturCook-Bold.ttf", "NewRocker-Regular.ttf"):
        path = os.path.join(base, "fonts", filename)
        if os.path.exists(path):
            fid = QFontDatabase.addApplicationFont(path)
            families = QFontDatabase.applicationFontFamilies(fid)
            if families:
                return families[0]
    available = set(QFontDatabase.families())
    for family in ("Pirata One", "UnifrakturCook", "UnifrakturMaguntia",
                   "New Rocker", "Old English Text MT", "Blackadder ITC"):
        if family in available:
            return family
    return UI_FONT


# ---------------------------------------------------------------------------
# COMPONENTES VISUAIS
# ---------------------------------------------------------------------------
def eye_icon(slashed):
    pm = QPixmap(44, 44)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor("#9a9aab"), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    path = QPainterPath()
    path.moveTo(2, 11)
    path.quadTo(11, 2, 20, 11)
    path.quadTo(11, 20, 2, 11)
    p.drawPath(path)
    p.setBrush(QColor("#9a9aab"))
    p.drawEllipse(QPointF(11, 11), 3, 3)
    if slashed:
        p.setPen(QPen(QColor("#9a9aab"), 1.8, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(4, 19), QPointF(19, 3))
    p.end()
    return QIcon(pm)


class Toggle(QWidget):
    toggled = Signal(bool)

    def __init__(self, checked=False, parent=None):
        super().__init__(parent)
        self.setFixedSize(58, 30)
        self.setCursor(Qt.PointingHandCursor)
        self._checked = checked
        self._knob = 1.0 if checked else 0.0
        self._anim = QPropertyAnimation(self, b"knob", self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.InOutCubic)

    def _get_knob(self): return self._knob
    def _set_knob(self, value):
        self._knob = value
        self.update()
    knob = Property(float, _get_knob, _set_knob)

    def isChecked(self): return self._checked

    def setChecked(self, value, emit=True):
        value = bool(value)
        if value == self._checked:
            return
        self._checked = value
        self._anim.stop()
        self._anim.setStartValue(self._knob)
        self._anim.setEndValue(1.0 if value else 0.0)
        self._anim.start()
        if emit:
            self.toggled.emit(value)

    def mouseReleaseEvent(self, event):
        if not self.isEnabled():
            return
        if event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()):
            self.setChecked(not self._checked)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        t = self._knob
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        g.setColorAt(0, mix(OFF_A, PURPLE, t))
        g.setColorAt(1, mix(OFF_B, BLUE, t))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        d = r.height() - 6
        x = r.left() + 3 + (r.width() - d - 6) * t
        knob = QRectF(x, r.top() + 3, d, d)
        p.setBrush(QColor(0, 0, 0, 45))
        p.drawEllipse(knob.translated(0, 1))
        p.setBrush(QColor(KNOB))
        p.drawEllipse(knob)


class GradientButton(QPushButton):
    def __init__(self, text, primary=True, parent=None, icon_name=None):
        super().__init__(text, parent)
        self.primary = primary
        self.icon_name = icon_name
        self._hover = False
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(44)
        self.setMinimumWidth(130)
        self.setFont(QFont(UI_FONT, 10, QFont.Weight.DemiBold))

    def enterEvent(self, event):
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        if self.primary:
            g = gradient(r.topLeft(), r.bottomRight())
            if self._hover:
                g.setColorAt(0, QColor(PURPLE).lighter(115))
                g.setColorAt(1, QColor(BLUE).lighter(115))
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(g))
        elif skins.active():   # estilos: botão translúcido com borda na cor do estilo
            sk = skins.current()
            edge_hex = "#4a86ff" if sk["scene"] == "neon" else sk["border"][1]; edge = QColor(edge_hex)
            tint = QColor(edge_hex); tint.setAlpha(46 if not self._hover else 80)
            fill = QLinearGradient(r.topLeft(), r.bottomLeft())
            shade = 255 if sk.get("theme") == "light" else 0
            fill.setColorAt(0, QColor(shade, shade, shade, 150 if shade == 0 else 170)); fill.setColorAt(1, QColor(shade, shade, shade, 110 if shade == 0 else 120))
            p.setPen(Qt.NoPen); p.setBrush(QBrush(fill)); p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
            for w_, a_ in ((5, 28), (3, 50)):   # brilho suave em volta da borda
                glow = QColor(edge_hex); glow.setAlpha(a_)
                p.setPen(QPen(glow, w_)); p.setBrush(Qt.NoBrush); p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
            p.setBrush(tint)
            p.setPen(QPen(edge, 1.7))
        else:
            p.setBrush(QColor("#14111d"))
            p.setPen(QPen(QColor(PURPLE) if self._hover else QColor("#3a2a5c"), 1.4))
        p.drawRoundedRect(r, 14 if not skins.active() else r.height() / 2, 14 if not skins.active() else r.height() / 2)
        p.setPen(QColor("white") if self.primary else QColor("#f2f2f5"))   # secundário: texto do tema (escuro no claro)
        p.setFont(self.font())
        if self.icon_name and skins.active():
            fm = self.fontMetrics(); gap = 10; isz = 20
            total = isz + gap + fm.horizontalAdvance(self.text())
            x0 = r.center().x() - total / 2
            p.drawPixmap(QPointF(x0, r.center().y() - isz / 2), skins.icon(self.icon_name, skins.current()["accent_icon"] if not self.primary else "#f2f2f5", isz, 2.0))
            p.drawText(QRectF(x0 + isz + gap, r.top(), r.width(), r.height()), Qt.AlignVCenter | Qt.AlignLeft, self.text())
        else:
            p.drawText(r, Qt.AlignCenter, self.text())


class Orb(QWidget):
    def __init__(self, size=140, text="", glow=True, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self._text = text
        self._glow = glow

    def setText(self, text):
        self._text = str(text)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        full = QRectF(self.rect())
        pad = full.width() * .16 if self._glow else 0
        body = full.adjusted(pad, pad, -pad, -pad)
        if self._glow:
            g = QRadialGradient(full.center(), full.width() / 2)
            g.setColorAt(.55, QColor(*accent_rgb((130, 40, 240), 0), 100))
            g.setColorAt(1, QColor(*accent_rgb((90, 34, 255), 1), 0))
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(g))
            p.drawEllipse(full)
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(gradient(body.topLeft(), body.bottomRight())))
        p.drawEllipse(body)
        p.setPen(QColor("white"))
        p.setFont(QFont(UI_FONT, max(10, int(body.width() / 4.2)), QFont.Weight.Bold))
        p.drawText(body, Qt.AlignCenter, self._text)


def initial_of(name):
    return next((ch.upper() for ch in name.strip() if ch.isalnum()), "?")


class Avatar(QWidget):
    def __init__(self, name, size=46, parent=None):
        super().__init__(parent)
        self._letter = initial_of(name)
        self.setFixedSize(size, size)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(gradient(r.topLeft(), r.bottomRight())))
        p.drawEllipse(r)
        f = QFont(UI_FONT)
        f.setPixelSize(int(r.width() * .46))
        f.setWeight(QFont.Weight.Bold)
        p.setFont(f)
        p.setPen(QColor("white"))
        p.drawText(r, Qt.AlignCenter, self._letter)


class AccentSwatch(QWidget):
    """Bolinha de um esquema de cor (degradê); a escolhida ganha um anel."""
    clicked = Signal()

    def __init__(self, c1, c2, selected=False, parent=None):
        super().__init__(parent)
        self._c1, self._c2, self._selected = c1, c2, selected
        self.setFixedSize(40, 40)
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(5, 5, -5, -5)
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        g.setColorAt(0, RawColor(self._c1)); g.setColorAt(1, RawColor(self._c2))   # cores do esquema, sem troca
        p.setPen(Qt.NoPen); p.setBrush(QBrush(g)); p.drawEllipse(r)
        if self._selected:
            p.setBrush(Qt.NoBrush); p.setPen(QPen(QColor("#f2f2f5"), 2))
            p.drawEllipse(QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5))



class GradientBar(QWidget):
    def __init__(self, value=.5, parent=None):
        super().__init__(parent)
        self._value = max(0, min(1, value))
        self.setFixedHeight(10)

    def setValue(self, value):
        self._value = max(0, min(1, value))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#1a1726"))
        p.drawRoundedRect(r, r.height()/2, r.height()/2)
        fill = QRectF(r.left(), r.top(), r.width()*self._value, r.height())
        if fill.width() > 0:
            p.setBrush(QBrush(gradient(fill.topLeft(), fill.topRight())))
            p.drawRoundedRect(fill, r.height()/2, r.height()/2)


class WinButton(QWidget):
    clicked = Signal()
    def __init__(self, kind, parent=None):
        super().__init__(parent)
        self.kind = kind
        self._hover = False
        self.setFixedSize(34, 34)
        self.setCursor(Qt.PointingHandCursor)
    def enterEvent(self, e):
        self._hover = True; self.update()
    def leaveEvent(self, e):
        self._hover = False; self.update()
    def mousePressEvent(self, e):
        # Aceita o clique aqui; senão ele sobe para a barra de título,
        # que inicia o arrastar da janela e engole o clique do botão.
        e.accept()
    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1,1,-1,-1)
        if self._hover:
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(gradient(r.topLeft(), r.bottomRight())) if self.kind == "close" else QColor("#1d1830"))
            p.drawEllipse(r)
        p.setPen(QPen(QColor("#d6d6e2"), 1.8, Qt.SolidLine, Qt.RoundCap))
        c = r.center()
        if self.kind == "close":
            p.drawLine(QPointF(c.x()-5,c.y()-5), QPointF(c.x()+5,c.y()+5))
            p.drawLine(QPointF(c.x()-5,c.y()+5), QPointF(c.x()+5,c.y()-5))
        elif self.kind == "gear" and skins.active():
            name = skins.current()["gear"]
            if name == "flower":   # flor colorida (vermelha / rosa), sem contorno
                p.drawPixmap(QPointF(c.x() - 10, c.y() - 10), skins.logo_pixmap(20))
            else:
                p.drawPixmap(QPointF(c.x() - 12, c.y() - 12), skins.icon(name, skins.text_color(), 24, 1.7))
        elif self.kind == "gear":
            for i in range(8):   # dentes da engrenagem
                a = math.radians(i * 45)
                p.drawLine(QPointF(c.x()+math.cos(a)*6.4, c.y()+math.sin(a)*6.4),
                           QPointF(c.x()+math.cos(a)*8.6, c.y()+math.sin(a)*8.6))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(c, 5.3, 5.3)
            p.drawEllipse(c, 1.9, 1.9)
        else:
            p.drawLine(QPointF(c.x()-6,c.y()), QPointF(c.x()+6,c.y()))


class WinPill(QFrame):
    """Cápsula horizontal em vidro fosco que agrupa os botões da janela (engrenagem, minimizar, fechar)."""
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        skin = skins.current()
        path = QPainterPath(); path.addRoundedRect(r, r.height() / 2, r.height() / 2)
        win = self.window()
        try:   # cenário desfocado por trás
            blur = skins.blurred_pixmap(skins.appearance.get_skin(), win.width(), win.height(), p.device().devicePixelRatioF())
            off = self.mapTo(win, self.rect().topLeft())
            p.save(); p.setClipPath(path); p.drawPixmap(QPointF(-off.x(), -off.y()), blur); p.restore()
        except Exception:
            pass
        p.setBrush(QColor(*skin["card_fill"])); p.setPen(Qt.NoPen); p.drawPath(path)   # mesma opacidade dos cartões
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(skin["border"][0]).darker(130 if skin["scene"] == "neon" else 110), 1.2))
        p.drawPath(path)


class TitleBar(QWidget):
    def __init__(self, window):
        super().__init__(window)
        self.setFixedHeight(68)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(24,8,22,0); lay.setSpacing(12)
        skin = skins.current()
        if skin:   # logo + "Win" / "Optimizer" em duas cores, como no desenho do estilo
            logo = QLabel(); logo.setPixmap(skins.logo_pixmap(46)); logo.setFixedSize(50, 50); lay.addWidget(logo)
            first, second, color = skin["title"]
            title = QLabel(f"<span style='color:{skin.get('title_first', '#ffffff')}'>{first}</span><span style='color:{color}'>{second}</span>")
            title.setTextFormat(Qt.RichText); title.setFont(QFont(FONT["gothic"],26)); lay.addWidget(title); lay.addSpacing(18)
            sub = QLabel("Windows 10 / 11"); sub.setStyleSheet("color:#d6d6e2;font-size:15px;padding-top:8px;")
        else:
            title = QLabel("WinOptimizer"); title.setFont(QFont(FONT["gothic"],20)); lay.addWidget(title)
            sub = QLabel("Windows 10 / 11"); sub.setStyleSheet(f"color:{MUTED};font-size:12px;padding-top:6px;")
        lay.addWidget(sub); lay.addStretch()
        if skin:   # sombra leve no texto, para ler bem sobre as flores do cenário
            from PySide6.QtWidgets import QGraphicsDropShadowEffect
            for lbl in (title, sub):
                fx = QGraphicsDropShadowEffect(lbl); fx.setBlurRadius(10); fx.setOffset(0, 1); fx.setColor(QColor(255, 255, 255, 220) if skin.get("theme") == "light" else QColor(0, 0, 0, 230)); lbl.setGraphicsEffect(fx)
        box = lay
        if skin:   # cápsula escura com os três botões
            pill = WinPill(); pill.setFixedHeight(38)
            pl = QHBoxLayout(pill); pl.setContentsMargins(22, 0, 22, 0); pl.setSpacing(22)
            lay.addWidget(pill); box = pl
        # Engrenagem (abre as Configurações): só aparece depois do login
        self.gear = WinButton("gear"); self.gear.setToolTip(T("Configurações")); self.gear.hide()
        self.gear.clicked.connect(getattr(window, "open_settings", lambda: None)); box.addWidget(self.gear)
        mn = WinButton("min"); mn.clicked.connect(getattr(window, "minimize_window", window.showMinimized)); box.addWidget(mn)
        cl = WinButton("close"); cl.clicked.connect(window.close); box.addWidget(cl)
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            handle = self.window().windowHandle()
            if handle: handle.startSystemMove()


class FramelessWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("WinOptimizer")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground)
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(.5,.5,-.5,-.5)
        path = QPainterPath(); path.addRoundedRect(r,26,26)
        p.fillPath(path,QColor(BG))
        if skins.active():   # Neon / Sakura: cenário ilustrado e borda do estilo
            skins.paint_window(p, r, path); return
        k = glow_strength() * (0.45 if get_theme() == "light" and glow_strength() > 1 else 1)   # esquemas de cor: brilho mais vivo
        glow = QRadialGradient(QPointF(r.right()-120,r.top()+40),460*(1 if k == 1 else 1.45))
        glow.setColorAt(0,QColor(*accent_rgb((110,30,220),0),min(255,int(55*k))))
        glow.setColorAt(.5,QColor(*accent_rgb((100,32,236),1),min(255,int(26*k))))
        glow.setColorAt(1,QColor(*accent_rgb((90,34,255),1),0))
        p.fillPath(path,QBrush(glow))
        p.setPen(QPen(QColor("#2a1f45"),1)); p.setBrush(Qt.NoBrush); p.drawPath(path)


def fade_in(widget, ms=220):
    """Entrada suave de uma página (some o efeito no fim, para não pesar)."""
    from PySide6.QtCore import QEasingCurve, QPropertyAnimation
    from PySide6.QtWidgets import QGraphicsOpacityEffect
    old = getattr(widget, "_fade", None)
    if old is not None:
        try: old.stop()
        except RuntimeError: pass
    effect = QGraphicsOpacityEffect(widget); effect.setOpacity(0.0); widget.setGraphicsEffect(effect)
    anim = QPropertyAnimation(effect, b"opacity", widget)
    anim.setDuration(ms); anim.setStartValue(0.0); anim.setEndValue(1.0); anim.setEasingCurve(QEasingCurve.OutCubic)
    def finished():
        try: widget.setGraphicsEffect(None)
        except RuntimeError: pass
    anim.finished.connect(finished); widget._fade = anim; anim.start()


class PillButton(QPushButton):
    """Botão de menu/opção: quando marcado, nos estilos, desenha fundo e borda em degradê."""
    def paintEvent(self, event):
        if skins.active() and self.isChecked():
            p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
            skins.paint_checked(p, QRectF(self.rect()).adjusted(1, 1, -1, -1))
            p.end()
        super().paintEvent(event)


class NavHeader(QPushButton):
    """Título de grupo do menu lateral: clica para recolher ou abrir o grupo."""
    def __init__(self, title, collapsed=False, parent=None):
        super().__init__(parent)
        self.title = title; self.collapsed = collapsed
        self.setCursor(Qt.PointingHandCursor); self.setFlat(True); self.setFocusPolicy(Qt.NoFocus)
        self.setObjectName("navHeader"); self._refresh()
    def _refresh(self):
        self.setText(f"{'▸' if self.collapsed else '▾'}  {T(self.title).upper()}")
    def set_collapsed(self, value):
        self.collapsed = bool(value); self._refresh()


class SnapScroll(QScrollArea):
    """Lista que rola de item em item: a área visível é sempre um número exato de itens,
    então nenhum ícone ou nome fica cortado pela metade na borda."""
    def __init__(self, pitch, parent=None):
        super().__init__(parent)
        self.pitch = pitch; self._busy = False
        bar = self.verticalScrollBar(); bar.setSingleStep(pitch)
        bar.valueChanged.connect(self._snap)
    def _snap(self, value):
        if self._busy: return
        target = round(value / self.pitch) * self.pitch
        if target != value:
            self._busy = True; self.verticalScrollBar().setValue(min(target, self.verticalScrollBar().maximum())); self._busy = False
    def resizeEvent(self, event):
        extra = max(0, self.height() % self.pitch)
        self.setViewportMargins(0, 0, 0, extra)   # altura útil = múltiplo exato do item
        super().resizeEvent(event)
        self.verticalScrollBar().setPageStep(max(self.pitch, (self.height() - extra) // self.pitch * self.pitch))
    def wheelEvent(self, event):
        bar = self.verticalScrollBar()
        steps = -1 if event.angleDelta().y() > 0 else 1
        bar.setValue(bar.value() + steps * self.pitch * 2)
        event.accept()


class GlassCard(QFrame):
    """Cartão: no estilo padrão usa o QSS; nos estilos Neon/Sakura é desenhado como vidro."""
    def paintEvent(self, event):
        if skins.active():
            p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
            skins.paint_card(p, QRectF(self.rect()).adjusted(1, 1, -1, -1), widget=self)
        else:
            super().paintEvent(event)


class SideGlass(QFrame):
    """Menu lateral: vidro fosco nos estilos, QSS no padrão."""
    def paintEvent(self, event):
        if skins.active():
            p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
            skins.paint_card(p, QRectF(self.rect()).adjusted(1, 1, -1, -1), skins.current()["radius"] + 2, widget=self)
        else:
            super().paintEvent(event)


def card():
    f=GlassCard(); f.setObjectName("card"); return f


def divider():
    line=QFrame(); line.setFixedHeight(1); line.setStyleSheet(f"background:{LINE};border:none;"); return line


class CheckBox(QCheckBox):
    """Caixa de seleção própria: quando marcada, mostra um visto (✓) branco sobre o degradê."""
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor); self.setFont(QFont(UI_FONT, 9))

    def sizeHint(self):
        return QSize(32 + self.fontMetrics().horizontalAdvance(self.text()) + 6, 26)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        box = QRectF(2, (self.height() - 20) / 2, 20, 20)
        if self.isChecked():
            p.setPen(Qt.NoPen); p.setBrush(QBrush(gradient(box.topLeft(), box.bottomRight())))
        else:
            p.setPen(QPen(QColor("#3a2a5c"), 1.5)); p.setBrush(QColor("#12101a"))
        p.drawRoundedRect(box, 6, 6)
        if self.isChecked():
            p.setPen(QPen(QColor("white"), 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(Qt.NoBrush)
            tick = QPainterPath()
            tick.moveTo(box.left() + 5.2, box.center().y() + 0.5)
            tick.lineTo(box.left() + 8.8, box.center().y() + 4.2)
            tick.lineTo(box.right() - 4.6, box.top() + 6.2)
            p.drawPath(tick)
        p.setPen(QColor(MUTED)); p.setFont(self.font())
        p.drawText(QRectF(32, 0, max(0, self.width() - 32), self.height()), Qt.AlignVCenter | Qt.AlignLeft, self.text())


class InfoButton(QWidget):
    """Ícone "i" (informação): ao clicar, abre uma janela com o aviso."""
    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._hover = False
        self.setFixedSize(30, 30)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Clique para ver informações importantes")

    def enterEvent(self, e):
        self._hover = True; self.update()

    def leaveEvent(self, e):
        self._hover = False; self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        if self._hover:
            p.setPen(Qt.NoPen); p.setBrush(QBrush(gradient(r.topLeft(), r.bottomRight())))
        else:
            p.setPen(QPen(QColor(PURPLE), 1.6)); p.setBrush(QColor("#14111d"))
        p.drawEllipse(r)
        f = QFont(UI_FONT); f.setPixelSize(16); f.setWeight(QFont.Weight.Bold)
        p.setFont(f); p.setPen(QColor("white"))
        p.drawText(r, Qt.AlignCenter, "i")


def _show_page_info(widget, info):
    from .dialogs import MessageDialog   # import tardio: dialogs também importa este módulo
    MessageDialog.info(widget.window(), info[0], info[1], "Entendi")


class FlowLayout(QLayout):
    """Layout que quebra linha sozinho (como texto): os itens nunca empurram a janela para os lados."""
    def __init__(self, parent=None, spacing=8):
        super().__init__(parent); self._items=[]; self._sp=spacing; self.setContentsMargins(0,0,0,0)
    def addItem(self, item): self._items.append(item)
    def count(self): return len(self._items)
    def itemAt(self, i): return self._items[i] if 0<=i<len(self._items) else None
    def takeAt(self, i): return self._items.pop(i) if 0<=i<len(self._items) else None
    def expandingDirections(self): return Qt.Orientation(0)
    def hasHeightForWidth(self): return True
    def heightForWidth(self, width): return self._place(QRect(0,0,width,0), True)
    def setGeometry(self, rect): super().setGeometry(rect); self._place(rect, False)
    def sizeHint(self): return self.minimumSize()
    def minimumSize(self):
        size=QSize()
        for it in self._items: size=size.expandedTo(it.minimumSize())
        m=self.contentsMargins(); return size+QSize(m.left()+m.right(), m.top()+m.bottom())
    def _place(self, rect, test):
        m=self.contentsMargins(); r=rect.adjusted(m.left(),m.top(),-m.right(),-m.bottom())
        x,y,line=r.x(),r.y(),0
        for it in self._items:
            if it.widget() is not None and it.widget().isHidden(): continue
            hint=it.sizeHint(); nx=x+hint.width()+self._sp
            if nx-self._sp>r.right()+1 and line>0:
                x=r.x(); y=y+line+self._sp; nx=x+hint.width()+self._sp; line=0
            if not test: it.setGeometry(QRect(QPoint(x,y),hint))
            x=nx; line=max(line,hint.height())
        return y+line-rect.y()+m.bottom()


def page_shell(title, subtitle, info=None):
    scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
    inner=QWidget(); inner.setObjectName("pageInner"); inner.setStyleSheet("#pageInner{background:transparent;}")
    lay=QVBoxLayout(inner); lay.setContentsMargins(6,0,14,18); lay.setSpacing(16)
    h=QLabel(title); h.setFont(QFont(FONT["gothic"],30))
    s=QLabel(subtitle); s.setStyleSheet(f"color:{MUTED};font-size:13px;")
    skin=skins.current()
    if skin or info:
        head=QHBoxLayout(); head.setSpacing(14)
        if skin:   # ícone grande ao lado do título (estilos)
            ic=QLabel(); name=skins.nav_icon_name(title)
            ic.setPixmap(skins.logo_pixmap(46) if (name=="flower" and skin["scene"] in ("red","pink")) else skins.icon(name,skin["accent_icon"],44,1.7)); ic.setFixedSize(48,48); head.addWidget(ic)
        head.addWidget(h)
        if info:
            ib=InfoButton(); ib.clicked.connect(lambda: _show_page_info(scroll,info))
            head.addWidget(ib,0,Qt.AlignVCenter)
        head.addStretch(); lay.addLayout(head)
    else:
        lay.addWidget(h)
    lay.addWidget(s); lay.addSpacing(4)
    scroll.setWidget(inner); inner.setAutoFillBackground(False); scroll.viewport().setAutoFillBackground(False)
    return scroll,lay


def stat_card(name, value, fraction, sub=""):
    c=card(); lay=QVBoxLayout(c); lay.setContentsMargins(20,18,20,18); lay.setSpacing(6)
    n=QLabel(name); n.setStyleSheet(f"color:{MUTED};font-size:12px;")
    v=QLabel(value); v.setFont(QFont(UI_FONT,20,QFont.Weight.Bold))
    s=QLabel(sub); s.setWordWrap(True); s.setStyleSheet(f"color:{MUTED};font-size:11px;")
    bar=GradientBar(fraction)
    lay.addWidget(n); lay.addWidget(v); lay.addWidget(s); lay.addWidget(bar)
    c.value_label=v; c.sub_label=s; c.bar=bar
    return c


FEEDBACK_MS = 5000   # tempo que uma mensagem de retorno (verde/vermelha) fica na tela


def show_feedback(label, text, color=None, idle_text="", idle_style="", persistent=False):
    """Mostra uma mensagem de retorno e a faz desaparecer sozinha depois de 5 segundos.
    Ao sumir, o texto/estilo original do rótulo (idle_*) volta. persistent=True é para
    mensagens de andamento (\"Aplicando...\"), que ficam até chegar o resultado."""
    timer = getattr(label, "_feedback_timer", None)
    if timer is None:
        timer = QTimer(label); timer.setSingleShot(True); label._feedback_timer = timer
        def restore():
            label.setStyleSheet(label._idle_style); label.setText(label._idle_text)
        timer.timeout.connect(restore)
    label._idle_text = _translate_text(idle_text); label._idle_style = idle_style
    timer.stop()
    label.setText(_translate_text(text))
    if color:
        label.setStyleSheet(color)
    if not persistent:
        timer.start(FEEDBACK_MS)


def clear_layout(layout):
    while layout.count():
        item=layout.takeAt(0)
        widget=item.widget()
        if widget is not None:
            widget.hide()   # esconde antes de soltar: sem isso o Qt pode mostrar o widget solto como uma janelinha
            widget.setParent(None); widget.deleteLater()


def make_app_icon():
    """Ícone do programa (letra W metálica), embutido no próprio script."""
    base = QPixmap()
    base.loadFromData(base64.b64decode(APP_ICON_B64))
    icon = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(base.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation))
    return icon
