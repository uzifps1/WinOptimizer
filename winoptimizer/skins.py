"""Estilos visuais completos: Neon, Sakura Vermelha e Flor de Cerejeira.

Cada estilo tem cenário de fundo desenhado em código, ícones do menu, logo, pílula dos botões da janela e
cartões de vidro. Se existir um arquivo winoptimizer/skins/<estilo>.png (ex.: sakura_red.png), ele é usado
como cenário no lugar do desenho em código (a imagem é ajustada à janela, sem distorcer).
"""

import math
import random
from pathlib import Path
from PySide6.QtCore import QByteArray, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtSvg import QSvgRenderer
from . import appearance

SKINS = {
    "glass_light": dict(
        label="Cristal Claro", scene="glass", theme="light", logo="gem", gear="gear", head_icon="shield-check",
        title=("Win", "Optimizer", "#3b82f6"), title_first="#1e2a44", ok_color="#16a34a", hl="#1e2a44",
        accent_icon="#3b82f6", border=("#b7d6ff", "#6aa5ff"), card_fill=(255, 255, 255, 120), side_fill=(255, 255, 255, 135),
        radius=26, icon_idle="#33415c", nav={}),
    "neon": dict(
        label="Neon", scene="neon", logo="gem", gear="gear", head_icon="shield-check", title=("Win", "Optimizer", "#4ea0ff"),
        ok_color="#22d3ee", hl="#ffffff", accent_icon="#6aa0ff", border=("#3fb8ff", "#9b5cff"), card_fill=(8, 14, 46, 150), side_fill=(6, 10, 36, 170),
        radius=26, icon_idle="#cfe0ff", nav={}),
    "sakura_red": dict(
        label="Sakura Vermelha", scene="red", logo="flower", gear="flower", head_icon="flower", title=("Win", "Optimizer", "#ff2d3d"),
        ok_color="#ff3b3b", hl="#ffffff", accent_icon="#ff2d3d", border=("#6e1620", "#d4202f"), card_fill=(12, 8, 10, 120), side_fill=(10, 6, 8, 125),
        radius=24, icon_idle="#e8dfe0", nav={"Visual": "monitor"}),
    "sakura_pink": dict(
        label="Flor de Cerejeira", scene="pink", logo="flower", gear="flower", head_icon="flower", title=("Win", "Optimizer", "#ff6ea8"),
        ok_color="#ff6ec7", hl="#ff8fd0", accent_icon="#ff8fd0", border=("#ff9ed2", "#ff5fae"), card_fill=(24, 8, 22, 115), side_fill=(22, 8, 20, 125),
        radius=24, icon_idle="#ffd9ee",
        nav={"Painel": "home", "Diagnóstico": "chart", "Limpeza": "star", "Visual": "palette"}),
}

_NAV = {
    "Painel": "grid", "Proteção": "shield", "Diagnóstico": "pulse", "Limpeza": "trash",
    "Reparar o Windows": "wrench", "Remover apps": "apps", "Visual": "palette", "Mouse": "mouse", "Desempenho": "gauge",
    "Energia": "bolt", "Privacidade": "lock", "Rede": "globe", "Extras": "star", "Drivers": "chip", "Drivers da GPU": "chip", "Windows Update": "refresh",
    "OneDrive": "cloud", "Notificações": "bell", "Pesquisa e Iniciar": "search", "Microsoft Teams": "users", "Xbox": "gamepad",
    "Configurações": "gear", "Histórico": "history", "Desfazer alterações": "undo",
}


def current():
    key = appearance.get_skin()
    return SKINS.get(key)


def active():
    return current() is not None


def nav_icon_name(page):
    skin = current()
    if skin and page in skin["nav"]:
        return skin["nav"][page]
    return _NAV.get(page, "grid")


# --------------------------------------------------------------------------- ícones (SVG de linhas)
def _flower_inner(filled=False):
    petal = "M12 12 C8.6 10.4 8 6.2 11.2 3.4 L12 4.4 L12.8 3.4 C16 6.2 15.4 10.4 12 12Z"
    parts = [f'<g transform="rotate({i * 72} 12 12)"><path d="{petal}"/></g>' for i in range(5)]
    parts.append('<circle cx="12" cy="12" r="1.3" fill="currentColor" stroke="none"/>')
    return "".join(parts)


_ICONS = {
    "grid": '<rect x="3" y="3" width="7.5" height="7.5" rx="1.8"/><rect x="13.5" y="3" width="7.5" height="7.5" rx="1.8"/><rect x="13.5" y="13.5" width="7.5" height="7.5" rx="1.8"/><rect x="3" y="13.5" width="7.5" height="7.5" rx="1.8"/>',
    "shield": '<path d="M12 3l8 3v6c0 4.5-3.2 8.2-8 9-4.8-.8-8-4.5-8-9V6l8-3z"/>',
    "shield-check": '<path d="M12 3l8 3v6c0 4.5-3.2 8.2-8 9-4.8-.8-8-4.5-8-9V6l8-3z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    "undo": '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
    "history": '<circle cx="12" cy="12" r="8.5"/><polyline points="12 7.5 12 12 15.5 14"/>',
    "pulse": '<polyline points="2.5 12 7 12 9.5 5 14 19 16.5 12 21.5 12"/>',
    "trash": '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/>',
    "wrench": '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
    "apps": '<rect x="3" y="3" width="7.5" height="7.5" rx="1.8"/><rect x="3" y="13.5" width="7.5" height="7.5" rx="1.8"/><rect x="13.5" y="13.5" width="7.5" height="7.5" rx="1.8"/><path d="M17.2 3v7.5M13.5 6.7h7.5"/>',
    "palette": '<path d="M12 3a9 9 0 1 0 0 18c1.2 0 2-.8 2-1.8 0-.6-.3-1-.6-1.4-.3-.4-.4-.8-.4-1.2 0-1 .8-1.6 1.8-1.6H17a4 4 0 0 0 4-4c0-4.4-4-8-9-8z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10.5" cy="7" r="1"/><circle cx="15.5" cy="7.5" r="1"/>',
    "mouse": '<rect x="6" y="3" width="12" height="18" rx="6"/><path d="M12 7v4"/>',
    "gauge": '<path d="M4 17a8 8 0 1 1 16 0"/><path d="M12 17l4-5"/><circle cx="12" cy="17" r="1"/>',
    "bolt": '<polygon points="13 2 4 14 11 14 10 22 20 9 13 9 13 2"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    "star": '<polygon points="12 3 14.8 9 21 9.7 16.4 14 17.7 20.5 12 17.3 6.3 20.5 7.6 14 3 9.7 9.2 9"/>',
    "chip": '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
    "refresh": '<path d="M20 11a8 8 0 0 0-14.5-3.5M4 4v4h4M4 13a8 8 0 0 0 14.5 3.5M20 20v-4h-4"/>',
    "cloud": '<path d="M7 18a4 4 0 0 1-.5-8A6 6 0 0 1 18 9a4.5 4.5 0 0 1 0 9H7z"/>',
    "bell": '<path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4l2-2zM10 21h4"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
    "users": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><circle cx="17" cy="9" r="2.5"/><path d="M17 14a5 5 0 0 1 4.5 5"/>',
    "gamepad": '<rect x="2.5" y="7" width="19" height="11" rx="5"/><path d="M7 10.5v4M5 12.5h4"/><circle cx="15.5" cy="11.5" r=".8"/><circle cx="18" cy="13.5" r=".8"/>',
    "gear": '<circle cx="12" cy="12" r="3.2"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/><circle cx="12" cy="12" r="6.6"/>',
    "logout": '<path d="M9 4H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h4M16 8l4 4-4 4M20 12H9"/>',
    "monitor": '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
    "crown": '<path d="M3 8l4 4 5-7 5 7 4-4-2 11H5L3 8z"/>',
    "key": '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M16 7l3 3M14 9l2 2"/>',
    "home": '<path d="M3 11l9-8 9 8M5 10v10h5v-6h4v6h5V10"/>',
    "chart": '<path d="M4 20V10M10 20V4M16 20v-7M21 20H3"/>',
    "flower": None,   # gerado abaixo
}
_ICONS["flower"] = _flower_inner()
_cache = {}


def icon(name, color="#ffffff", size=24, stroke=1.8, dpr=2.0):
    """QPixmap do ícone (linhas) na cor pedida."""
    key = (name, color, size, stroke, dpr)
    if key not in _cache:
        inner = _ICONS.get(name, _ICONS["grid"]).replace("currentColor", color)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
               f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">{inner}</svg>')
        px = int(size * dpr)
        image = QImage(px, px, QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        QSvgRenderer(QByteArray(svg.encode())).render(painter)
        painter.end()
        pix = QPixmap.fromImage(image)
        pix.setDevicePixelRatio(dpr)
        _cache[key] = pix
    return _cache[key]


_rocket_cache = []


def _rocket_art():
    """Ícone do programa (foguete com engrenagem), lido uma vez do ícone embutido."""
    if not _rocket_cache:
        import base64
        from .icon_data import APP_ICON_B64
        pm = QPixmap()
        pm.loadFromData(base64.b64decode(APP_ICON_B64))
        _rocket_cache.append(pm)
    return _rocket_cache[0]


def logo_pixmap(size=34, dpr=2.0):
    """Logo da barra de título: foguete (Neon e Cristal Claro) ou flor (Sakura)."""
    skin = current()
    px = int(size * dpr)
    image = QImage(px, px, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(px / 100.0, px / 100.0)
    if skin and skin["logo"] == "gem":   # Neon e Cristal Claro: o foguete do programa
        art = _rocket_art()
        if not art.isNull():
            p.resetTransform()
            art = art.scaled(px, px, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            p.drawPixmap((px - art.width()) // 2, (px - art.height()) // 2, art)
    else:
        art_name = "flower_red.png" if skin and skin["scene"] == "red" else "flower_pink.png"   # artes enviadas pelo dono
        art = QPixmap(str(Path(__file__).with_name("skins") / art_name))
        if not art.isNull():
            p.resetTransform()
            art = art.scaled(px, px, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            p.drawPixmap((px - art.width()) // 2, (px - art.height()) // 2, art)
        else:
            _blossom(p, 50, 50, 46, QColor("#d9141f" if skin and skin["scene"] == "red" else "#ff8fd0"), QColor("#ffffff") if not (skin and skin["scene"] == "red") else QColor("#ff4553"), 0, outline=False)
    p.end()
    pix = QPixmap.fromImage(image)
    pix.setDevicePixelRatio(dpr)
    return pix


# --------------------------------------------------------------------------- peças do cenário
def _rgba(color, alpha):
    c = QColor(color)
    c.setAlpha(int(max(0, min(255, alpha))))
    return c


def _blossom(p, x, y, r, base, light, rot, outline=True):
    """Flor de cerejeira de 5 pétalas com a ponta recortada."""
    p.save()
    p.translate(x, y)
    p.rotate(rot)
    for i in range(5):
        p.save()
        p.rotate(i * 72)
        path = QPainterPath()
        path.moveTo(0, 0)
        path.cubicTo(-r * 0.95, -r * 0.25, -r * 0.85, -r * 1.12, -r * 0.14, -r * 1.02)
        path.lineTo(0, -r * 0.86)
        path.lineTo(r * 0.14, -r * 1.02)
        path.cubicTo(r * 0.85, -r * 1.12, r * 0.95, -r * 0.25, 0, 0)
        grad = QRadialGradient(0, -r * 0.45, r * 0.95)
        grad.setColorAt(0, light)
        grad.setColorAt(1, base)
        p.setBrush(QBrush(grad))
        p.setPen(QPen(_rgba(base.darker(170), 150), max(0.5, r * 0.035)) if outline else Qt.NoPen)
        p.drawPath(path)
        p.restore()
    p.setPen(Qt.NoPen)
    p.setBrush(_rgba(base.darker(220), 230))
    p.drawEllipse(QPointF(0, 0), r * 0.13, r * 0.13)
    p.setBrush(_rgba(light.lighter(130), 230))
    for i in range(7):
        a = math.radians(i * 51 + 10)
        p.drawEllipse(QPointF(math.cos(a) * r * 0.3, math.sin(a) * r * 0.3), r * 0.045, r * 0.045)
    p.restore()


def _branch(p, pts, width, color):
    """Galho com espessura que diminui, passando por pontos (curva suave)."""
    path = QPainterPath(QPointF(*pts[0]))
    for i in range(1, len(pts) - 2, 2):
        path.quadTo(QPointF(*pts[i]), QPointF(*pts[i + 1]))
    if len(pts) % 2 == 0:
        path.lineTo(QPointF(*pts[-1]))
    n = 40
    last = path.pointAtPercent(0)
    for i in range(1, n + 1):
        t = i / n
        cur = path.pointAtPercent(t)
        pen = QPen(color, max(1.0, width * (1 - t * 0.85)), Qt.SolidLine, Qt.RoundCap)
        p.setPen(pen)
        p.drawLine(last, cur)
        last = cur
    return path


def _cluster(p, rng, path, t0, t1, count, size, base, light, spread):
    for _ in range(count):
        pt = path.pointAtPercent(rng.uniform(t0, t1))
        x = pt.x() + rng.uniform(-spread, spread)
        y = pt.y() + rng.uniform(-spread, spread)
        r = size * rng.uniform(0.6, 1.25)
        if rng.random() < 0.18:   # botão fechado
            p.setPen(Qt.NoPen); p.setBrush(base.darker(110)); p.drawEllipse(QPointF(x, y), r * 0.4, r * 0.5)
        else:
            _blossom(p, x, y, r, base, light, rng.uniform(0, 72))


def _petals(p, rng, w, h, color, count, size):
    p.setPen(Qt.NoPen)
    for _ in range(count):
        x, y = rng.uniform(0.03, 0.98) * w, rng.uniform(0.05, 0.95) * h
        p.save()
        p.translate(x, y)
        p.rotate(rng.uniform(0, 180))
        p.setBrush(_rgba(color, rng.uniform(110, 220)))
        p.drawEllipse(QPointF(0, 0), size * rng.uniform(0.5, 1.1), size * rng.uniform(0.28, 0.5))
        p.restore()


def _mountain(p, pts, top, bottom, rim=None):
    poly = QPolygonF([QPointF(x, y) for x, y in pts])
    ys = [y for _, y in pts]
    grad = QLinearGradient(0, min(ys), 0, max(ys))
    grad.setColorAt(0, top)
    grad.setColorAt(1, bottom)
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(grad))
    p.drawPolygon(poly)
    if rim is not None:
        p.setPen(QPen(rim, 1.6))
        p.setBrush(Qt.NoBrush)
        p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in pts[:-3]]))


def _torii(p, cx, base_y, width, color, glow):
    pw = width * 0.075
    height = width * 0.95
    left, right = cx - width * 0.36, cx + width * 0.36
    top = base_y - height
    for layer, (col, extra) in enumerate(((glow, 7), (color, 0))):
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        for x in (left, right):   # pilares
            p.drawRoundedRect(QRectF(x - pw / 2 - extra / 2, top + height * 0.12 - extra / 2, pw + extra, height * 0.88 + extra), 2, 2)
        beam = QPainterPath()   # kasagi (viga de cima, curva nas pontas)
        beam.moveTo(cx - width * 0.55, top + height * 0.04)
        beam.quadTo(cx, top + height * 0.2, cx + width * 0.55, top + height * 0.04)
        beam.lineTo(cx + width * 0.5, top + height * 0.16)
        beam.quadTo(cx, top + height * 0.3, cx - width * 0.5, top + height * 0.16)
        beam.closeSubpath()
        if extra:
            p.setPen(QPen(col, extra)); p.setBrush(Qt.NoBrush)
        p.drawPath(beam)
        p.setPen(Qt.NoPen); p.setBrush(col)
        p.drawRect(QRectF(left - pw * 0.6 - extra / 2, top + height * 0.34 - extra / 2, (right - left) + pw * 1.2 + extra, pw * 0.7 + extra))


def _pagoda(p, cx, base_y, width, height, body, roof, window):
    tiers = 5
    th = height / tiers
    for i in range(tiers):
        scale = 1 - i * 0.14
        w = width * scale
        y = base_y - (i + 1) * th
        p.setPen(Qt.NoPen)
        p.setBrush(body)
        p.drawRect(QRectF(cx - w * 0.34, y + th * 0.28, w * 0.68, th * 0.72))
        p.setBrush(window)
        for k in range(3):
            p.drawRect(QRectF(cx - w * 0.24 + k * w * 0.18, y + th * 0.46, w * 0.07, th * 0.3))
        eave = QPainterPath()
        eave.moveTo(cx - w * 0.62, y + th * 0.34)
        eave.quadTo(cx - w * 0.3, y + th * 0.3, cx, y + th * 0.02)
        eave.quadTo(cx + w * 0.3, y + th * 0.3, cx + w * 0.62, y + th * 0.34)
        eave.lineTo(cx + w * 0.5, y + th * 0.4)
        eave.lineTo(cx - w * 0.5, y + th * 0.4)
        eave.closeSubpath()
        p.setBrush(roof)
        p.drawPath(eave)
    p.setPen(QPen(roof, 2))
    p.drawLine(QPointF(cx, base_y - height - th * 0.1), QPointF(cx, base_y - height - th * 0.9))


# --------------------------------------------------------------------------- cenários
def _scene_neon(p, w, h):
    base = QLinearGradient(0, 0, w, h)
    base.setColorAt(0, QColor("#050816"))
    base.setColorAt(0.5, QColor("#0a1030"))
    base.setColorAt(1, QColor("#10163e"))
    p.fillRect(0, 0, w, h, QBrush(base))
    blobs = [(0.78, 0.10, 0.30, (96, 48, 220), 150), (0.52, 0.16, 0.22, (28, 70, 200), 110),
             (0.97, 0.42, 0.30, (120, 70, 240), 150), (0.70, 0.56, 0.22, (58, 112, 255), 105),
             (0.66, 0.90, 0.30, (28, 130, 255), 215), (0.99, 0.96, 0.32, (175, 92, 255), 235),
             (0.32, 0.97, 0.26, (30, 84, 205), 140), (0.22, 0.46, 0.30, (20, 40, 130), 80),
             (0.88, 0.72, 0.20, (150, 80, 250), 150)]
    rng = random.Random(7)
    for _ in range(16):   # manchas menores (bokeh)
        blobs.append((rng.uniform(0.3, 1.0), rng.uniform(0.05, 1.0), rng.uniform(0.04, 0.10),
                      rng.choice([(70, 90, 255), (140, 90, 255), (40, 150, 255)]), rng.uniform(40, 90)))
    for cx, cy, rad, col, alpha in blobs:
        g = QRadialGradient(QPointF(cx * w, cy * h), rad * w)
        g.setColorAt(0, QColor(col[0], col[1], col[2], int(alpha)))
        g.setColorAt(1, QColor(col[0], col[1], col[2], 0))
        p.fillRect(0, 0, w, h, QBrush(g))
    veil = QLinearGradient(0, 0, w * 0.45, 0)   # canto esquerdo mais escuro (atrás do menu)
    veil.setColorAt(0, QColor(3, 6, 20, 170))
    veil.setColorAt(1, QColor(3, 6, 20, 0))
    p.fillRect(0, 0, w, h, QBrush(veil))


def _scene_glass(p, w, h):
    """Cristal claro: céu azul-gelo com manchas de luz e bolhas de vidro."""
    base = QLinearGradient(0, 0, w, h)
    base.setColorAt(0, QColor("#eef5ff")); base.setColorAt(0.55, QColor("#d8e6fb")); base.setColorAt(1, QColor("#c2d6f5"))
    p.fillRect(0, 0, w, h, QBrush(base))
    blobs = [(0.12, 0.08, 0.42, (140, 190, 255), 150), (0.88, 0.12, 0.36, (190, 170, 255), 130), (0.62, 0.92, 0.46, (110, 200, 255), 140),
             (0.08, 0.92, 0.30, (255, 255, 255), 190), (0.92, 0.78, 0.30, (255, 195, 230), 100), (0.50, 0.40, 0.34, (255, 255, 255), 110)]
    for cx, cy, rad, col, alpha in blobs:
        g = QRadialGradient(QPointF(cx * w, cy * h), rad * w)
        g.setColorAt(0, QColor(col[0], col[1], col[2], int(alpha))); g.setColorAt(1, QColor(col[0], col[1], col[2], 0))
        p.fillRect(0, 0, w, h, QBrush(g))
    streak = QLinearGradient(0, h * 0.1, w, h * 0.7)   # faixa de luz diagonal
    streak.setColorAt(0, QColor(255, 255, 255, 0)); streak.setColorAt(0.5, QColor(255, 255, 255, 70)); streak.setColorAt(1, QColor(255, 255, 255, 0))
    p.fillRect(0, 0, w, h, QBrush(streak))
    rng = random.Random(5)
    for _ in range(14):   # bolhas de vidro
        r = rng.uniform(0.02, 0.09) * w; cx = rng.uniform(0.3, 1.0) * w; cy = rng.uniform(0.05, 1.0) * h
        g = QRadialGradient(QPointF(cx - r * 0.3, cy - r * 0.3), r * 1.1)
        g.setColorAt(0, QColor(255, 255, 255, 120)); g.setColorAt(1, QColor(180, 210, 255, 25))
        p.setBrush(QBrush(g)); p.setPen(QPen(QColor(255, 255, 255, 140), 1.2)); p.drawEllipse(QPointF(cx, cy), r, r)


def _scene_sakura(p, w, h, pink):
    S = w / 1672.0
    rng = random.Random(11 if not pink else 23)
    # céu
    sky = QLinearGradient(0, 0, 0, h)
    if pink:
        sky.setColorAt(0, QColor("#24102a")); sky.setColorAt(0.55, QColor("#32172e")); sky.setColorAt(1, QColor("#1a0c1b"))
    else:
        sky.setColorAt(0, QColor("#0d0c10")); sky.setColorAt(0.55, QColor("#1b1115")); sky.setColorAt(1, QColor("#0b090b"))
    p.fillRect(0, 0, w, h, QBrush(sky))
    accent = QColor("#ff2d3d") if not pink else QColor("#ff7fc0")
    petal_base = QColor("#c4142a") if not pink else QColor("#ff8ac8")
    petal_light = QColor("#ff5a68") if not pink else QColor("#ffe0f0")
    # lua
    mx, my, mr = (0.795 * w, 0.26 * h, 0.115 * w) if not pink else (0.808 * w, 0.64 * h, 0.078 * w)
    halo = QRadialGradient(QPointF(mx, my), mr * 2.4)
    halo.setColorAt(0, _rgba(accent, 120 if not pink else 150)); halo.setColorAt(1, _rgba(accent, 0))
    p.fillRect(0, 0, w, h, QBrush(halo))
    moon = QRadialGradient(QPointF(mx - mr * 0.3, my - mr * 0.3), mr * 1.3)
    if pink:
        moon.setColorAt(0, QColor("#ffe9f4")); moon.setColorAt(0.7, QColor("#ffb8dc")); moon.setColorAt(1, QColor("#f08ac0"))
    else:
        moon.setColorAt(0, QColor("#ff6a78")); moon.setColorAt(0.55, QColor("#c81e30")); moon.setColorAt(1, QColor("#6a0d19"))
    p.setPen(Qt.NoPen); p.setBrush(QBrush(moon)); p.drawEllipse(QPointF(mx, my), mr, mr)
    clip = QPainterPath(); clip.addEllipse(QPointF(mx, my), mr, mr)
    p.save(); p.setClipPath(clip)
    for _ in range(26):   # manchas da lua
        cx, cy = mx + rng.uniform(-mr, mr), my + rng.uniform(-mr, mr)
        rr = rng.uniform(0.05, 0.16) * mr
        p.setBrush(_rgba("#2a0509" if not pink else "#c0508a", rng.uniform(40, 110)))
        p.drawEllipse(QPointF(cx, cy), rr, rr * rng.uniform(0.6, 1.0))
    if not pink:   # nuvens escuras cobrindo parte da lua
        for k in range(7):
            p.setBrush(_rgba("#120b0d", rng.uniform(120, 200)))
            p.drawEllipse(QPointF(mx - mr * 0.9 + k * mr * 0.32, my + mr * 0.78 + rng.uniform(-8, 8) * S), mr * 0.5, mr * 0.2)
    p.restore()
    # montanhas
    if pink:
        _mountain(p, [(0.40 * w, 0.90 * h), (0.58 * w, 0.66 * h), (0.70 * w, 0.62 * h), (0.80 * w, 0.72 * h), (0.93 * w, 0.64 * h), (1.0 * w, 0.70 * h), (w, 0.9 * h)],
                  QColor("#5a2c54"), QColor("#2a1328"), QColor(255, 170, 215, 70))
        _mountain(p, [(0.25 * w, 0.92 * h), (0.50 * w, 0.76 * h), (0.78 * w, 0.84 * h), (w, 0.78 * h), (w, 0.92 * h)], QColor("#3a1c38"), QColor("#1d0d1d"))
    else:
        _mountain(p, [(0.22 * w, 0.90 * h), (0.43 * w, 0.72 * h), (0.58 * w, 0.62 * h), (0.665 * w, 0.585 * h), (0.74 * w, 0.64 * h), (0.86 * w, 0.78 * h), (w, 0.80 * h), (w, 0.92 * h)],
                  QColor("#43434c"), QColor("#16161a"), QColor(235, 235, 245, 70))
        snow = QPolygonF([QPointF(0.665 * w, 0.585 * h), QPointF(0.62 * w, 0.64 * h), QPointF(0.645 * w, 0.625 * h), QPointF(0.67 * w, 0.655 * h), QPointF(0.70 * w, 0.62 * h)])
        p.setPen(Qt.NoPen); p.setBrush(QColor(205, 205, 215, 150)); p.drawPolygon(snow)
        _mountain(p, [(0.18 * w, 0.95 * h), (0.40 * w, 0.82 * h), (0.60 * w, 0.88 * h), (0.80 * w, 0.84 * h), (w, 0.9 * h), (w, 0.95 * h)], QColor("#26262c"), QColor("#101013"))
    # névoa
    mist = QLinearGradient(0, 0.72 * h, 0, 0.92 * h)
    mist.setColorAt(0, QColor(220, 200, 215, 0)); mist.setColorAt(0.6, QColor(220, 190, 210, 46 if not pink else 70)); mist.setColorAt(1, QColor(0, 0, 0, 0))
    p.fillRect(0, int(0.7 * h), w, int(0.25 * h), QBrush(mist))
    # água
    water = QLinearGradient(0, 0.88 * h, 0, h)
    water.setColorAt(0, QColor(20, 10, 14, 0) if not pink else QColor(40, 14, 40, 0)); water.setColorAt(1, QColor(8, 4, 6, 235) if not pink else QColor(22, 8, 24, 235))
    p.fillRect(0, int(0.86 * h), w, h - int(0.86 * h), QBrush(water))
    tx = 0.72 * w if not pink else 0.64 * w
    for k in range(-2, 3):   # reflexos
        p.setPen(QPen(_rgba(accent, 70), 2 * S))
        p.drawLine(QPointF(tx + k * 18 * S, 0.88 * h), QPointF(tx + k * 18 * S, 0.99 * h))
    # torii
    _torii(p, tx, 0.885 * h, 0.17 * w if not pink else 0.13 * w, QColor("#150b0e") if not pink else QColor("#2a0f2c"), _rgba(accent, 120))
    # pagode sobre a rocha
    px = 0.905 * w if not pink else 0.85 * w
    base_y = 0.86 * h
    rock = QPolygonF([QPointF(px - 0.11 * w, h), QPointF(px - 0.07 * w, base_y), QPointF(px + 0.07 * w, base_y - 6 * S), QPointF(px + 0.12 * w, h)])
    p.setPen(Qt.NoPen); p.setBrush(QColor("#0f0b0d") if not pink else QColor("#25102a")); p.drawPolygon(rock)
    _pagoda(p, px, base_y, 0.11 * w, 0.27 * h, QColor("#0d0809") if not pink else QColor("#2a1230"),
            QColor("#16090c") if not pink else QColor("#3a1a3e"), _rgba("#ff3030" if not pink else "#ffb0dc", 230))
    # galhos com flores
    wood = QColor("#1a0e11") if not pink else QColor("#2a1428")
    if pink:
        br = _branch(p, [(w + 20 * S, 0.02 * h), (0.86 * w, 0.14 * h), (0.74 * w, 0.18 * h), (0.62 * w, 0.14 * h), (0.52 * w, 0.20 * h)], 14 * S, wood)
        _cluster(p, rng, br, 0.0, 1.0, 120, 26 * S, petal_base, petal_light, 54 * S)
        br2 = _branch(p, [(w + 10 * S, 0.12 * h), (0.93 * w, 0.30 * h), (0.86 * w, 0.40 * h)], 8 * S, wood)
        _cluster(p, rng, br2, 0.0, 1.0, 40, 22 * S, petal_base, petal_light, 40 * S)
    else:
        br = _branch(p, [(0.66 * w, 0.0), (0.56 * w, 0.06 * h), (0.46 * w, 0.05 * h), (0.36 * w, 0.10 * h), (0.31 * w, 0.07 * h)], 10 * S, wood)
        _cluster(p, rng, br, 0.0, 1.0, 64, 22 * S, petal_base, petal_light, 42 * S)
        br2 = _branch(p, [(-10 * S, 0.0), (0.03 * w, 0.10 * h), (0.012 * w, 0.24 * h)], 8 * S, wood)   # canto esquerdo
        _cluster(p, rng, br2, 0.0, 1.0, 22, 20 * S, petal_base, petal_light, 30 * S)
    # árvores no canto inferior esquerdo
    trunk = _branch(p, [(0.05 * w, h), (0.10 * w, 0.78 * h), (0.07 * w, 0.62 * h), (0.14 * w, 0.52 * h)], 18 * S, wood)
    _cluster(p, rng, trunk, 0.35, 1.0, 90, 26 * S, petal_base, petal_light, 80 * S)
    t2 = _branch(p, [(0.26 * w, h), (0.30 * w, 0.84 * h), (0.27 * w, 0.72 * h)], 12 * S, wood)
    _cluster(p, rng, t2, 0.3, 1.0, 40, 22 * S, petal_base, petal_light, 60 * S)
    _petals(p, rng, w, h, accent, 40, 9 * S)


# --------------------------------------------------------------------------- cache do cenário
_scene_cache = {}


def _user_image(skin_key):
    folder = Path(__file__).with_name("skins")
    for ext in (".png", ".jpg", ".jpeg"):
        path = folder / f"{skin_key}{ext}"
        if path.exists():
            return QPixmap(str(path))
    return None


def _scene_exact(skin_key, w, h, dpr=1.0):
    """Cenário do estilo no tamanho da janela (em cache)."""
    key = (skin_key, w, h, dpr)
    if key in _scene_cache:
        return _scene_cache[key]
    _scene_cache.clear()
    image = QImage(int(w * dpr), int(h * dpr), QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.scale(dpr, dpr)
    custom = _user_image(skin_key)
    if custom is not None and not custom.isNull():
        scaled = custom.scaled(int(w * dpr), int(h * dpr), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        p.resetTransform()
        p.drawPixmap((int(w * dpr) - scaled.width()) // 2, (int(h * dpr) - scaled.height()) // 2, scaled)
    elif skin_key == "neon":
        _scene_neon(p, w, h)
    elif skin_key == "glass_light":
        _scene_glass(p, w, h)
    else:
        _scene_sakura(p, w, h, skin_key == "sakura_pink")
    p.end()
    pix = QPixmap.fromImage(image)
    pix.setDevicePixelRatio(dpr)
    _scene_cache[key] = pix
    return pix


def paint_window(p, rect, path):
    """Fundo do estilo + borda da janela (usado pela janela principal)."""
    skin = current()
    key = appearance.get_skin()
    pix = scene_pixmap(key, int(rect.width()), int(rect.height()), p.device().devicePixelRatioF() if hasattr(p.device(), "devicePixelRatioF") else 1.0)
    p.save()
    p.setClipPath(path)
    p.drawPixmap(rect.topLeft(), pix)
    p.restore()
    c1, c2 = QColor(skin["border"][0]), QColor(skin["border"][1])
    grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
    grad.setColorAt(0, c1)
    grad.setColorAt(1, c2)
    p.setBrush(Qt.NoBrush)
    for width, alpha in ((7, 35), (4, 60)):   # brilho em volta da borda
        glow = QLinearGradient(rect.topLeft(), rect.bottomRight())
        glow.setColorAt(0, _rgba(c1, alpha)); glow.setColorAt(1, _rgba(c2, alpha))
        p.setPen(QPen(QBrush(glow), width))
        p.drawPath(path)
    p.setPen(QPen(QBrush(grad), 1.6))
    p.drawPath(path)


_blur_cache = {}
_lazy_cache = {}
_lazy = {"exact": False, "scheduled": False}


def _refine():
    """Depois que o redimensionamento para, refaz o cenário e o desfoque no tamanho certo."""
    from PySide6.QtWidgets import QApplication
    _lazy["scheduled"] = False; _lazy["exact"] = True
    try:
        for w in QApplication.topLevelWidgets():
            if w.isVisible(): w.repaint()
    finally:
        _lazy["exact"] = False


def _lazy_pixmap(name, exact_fn, key, w, h, dpr):
    """Durante o redimensionamento usa a imagem anterior esticada (rápido); a versão nítida vem ~0,2 s depois."""
    cached = _lazy_cache.get(name)
    if cached and cached[:4] == (key, w, h, dpr):
        return cached[4]
    if cached and cached[0] == key and not _lazy["exact"]:
        if not _lazy["scheduled"]:
            from PySide6.QtCore import QTimer
            _lazy["scheduled"] = True; QTimer.singleShot(200, _refine)
        approx = cached[4].scaled(int(w * dpr), int(h * dpr), Qt.IgnoreAspectRatio, Qt.FastTransformation)
        approx.setDevicePixelRatio(dpr)
        return approx
    pix = exact_fn(key, w, h, dpr)
    _lazy_cache[name] = (key, w, h, dpr, pix)
    return pix


def scene_pixmap(skin_key, w, h, dpr=1.0):
    return _lazy_pixmap("scene", _scene_exact, skin_key, w, h, dpr)


def blurred_pixmap(key, w, h, dpr=1.0):
    return _lazy_pixmap("blur", _blur_exact, key, w, h, dpr)


def _blur_exact(key, w, h, dpr=1.0):
    """Cenário desfocado (para o efeito de vidro fosco dos cartões e do menu)."""
    ck = (key, w, h, dpr)
    if ck in _blur_cache:
        return _blur_cache[ck]
    _blur_cache.clear()
    base = _scene_exact(key, w, h, dpr)
    from PySide6.QtWidgets import QGraphicsBlurEffect, QGraphicsPixmapItem, QGraphicsScene
    src = QPixmap(base); src.setDevicePixelRatio(1.0)
    scene = QGraphicsScene(); item = QGraphicsPixmapItem(src)
    fx = QGraphicsBlurEffect(); fx.setBlurRadius(18 * dpr); fx.setBlurHints(QGraphicsBlurEffect.QualityHint)
    item.setGraphicsEffect(fx); scene.addItem(item)
    big = QImage(src.width(), src.height(), QImage.Format_ARGB32_Premultiplied)
    big.fill(Qt.transparent)
    bp = QPainter(big); bp.setRenderHint(QPainter.SmoothPixmapTransform)
    scene.render(bp, QRectF(0, 0, src.width(), src.height()), QRectF(0, 0, src.width(), src.height()))
    bp.end()
    pix = QPixmap.fromImage(big)
    pix.setDevicePixelRatio(dpr)
    _blur_cache[ck] = pix
    return pix


def checked_colors():
    """Cores do item selecionado (menu e opções): preenchimento claro→escuro e borda também em degradê."""
    skin = current()
    if skin["scene"] == "glass":
        base = QColor("#3b82f6")
        return (base.darker(105), base, base.darker(135), base.lighter(140), base.lighter(115))
    base = QColor("#4a86ff") if skin["scene"] == "neon" else QColor(skin["border"][1])
    return (base.darker(112), base.darker(190), base.darker(310), base.lighter(135), base.darker(150))


def paint_checked(p, rect):
    """Pílula selecionada: fundo e borda em degradê horizontal (como no desenho)."""
    gl, gm, gd, el, er = checked_colors()
    r = rect.height() / 2
    g = QLinearGradient(rect.topLeft(), rect.topRight())
    g.setColorAt(0, gl); g.setColorAt(0.5, gm); g.setColorAt(1, gd)
    p.setPen(Qt.NoPen); p.setBrush(QBrush(g)); p.drawRoundedRect(rect, r, r)
    e = QLinearGradient(rect.topLeft(), rect.topRight())
    e.setColorAt(0, el); e.setColorAt(1, er)
    p.setBrush(Qt.NoBrush); p.setPen(QPen(QBrush(e), 1.5)); p.drawRoundedRect(rect, r, r)


def paint_card(p, rect, radius=None, widget=None):
    """Cartão de vidro: fundo desfocado do cenário + véu translúcido e borda em degradê."""
    skin = current()
    r = radius or skin["radius"]
    path = QPainterPath()
    path.addRoundedRect(rect, r, r)
    p.setPen(Qt.NoPen)
    if widget is not None and widget.window() is not None:
        win = widget.window()
        try:
            blur = blurred_pixmap(appearance.get_skin(), win.width(), win.height(), p.device().devicePixelRatioF())
            off = widget.mapTo(win, widget.rect().topLeft())
            p.save(); p.setClipPath(path)
            p.drawPixmap(QPointF(-off.x(), -off.y()), blur)
            p.restore()
        except Exception:
            pass
    p.setBrush(QColor(*skin["card_fill"]))
    p.drawPath(path)
    grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
    grad.setColorAt(0, QColor(skin["border"][0]))
    grad.setColorAt(1, QColor(skin["border"][1]))
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QBrush(grad), 1.5))
    p.drawPath(path)
    return path


def text_color():
    """Cor de ícones/textos desenhados à mão (clara nos estilos escuros, escura no Cristal Claro)."""
    skin = current()
    return skin["icon_idle"] if skin and skin.get("theme") == "light" else "#f2f2f5"
