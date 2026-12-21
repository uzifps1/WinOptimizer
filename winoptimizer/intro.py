"""Animação de abertura."""

import base64
import math
from PySide6.QtCore import (
    QBuffer,
    QByteArray,
    QEasingCurve,
    QRectF,
    Qt,
    QVariantAnimation,
)
from PySide6.QtGui import (
    QMovie,
    QPainter,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
)
from .intro_data import INTRO_WEBP_B64


class IntroWindow(QWidget):
    """Intro: o foguete com a engrenagem (animado, sem fundo) aparece, segura um instante e some; depois abre o login."""
    DURATION = 3000  # ms

    def __init__(self, on_finish):
        super().__init__()
        self._on_finish = on_finish
        self._t = 0.0
        self._done = False
        self._started = False
        self._pixmap = QPixmap()
        self._bytes = QByteArray(base64.b64decode(INTRO_WEBP_B64))
        self._buffer = QBuffer(self._bytes, self)
        self._buffer.open(QBuffer.ReadOnly)
        self._movie = QMovie(self._buffer, QByteArray(b"webp"), self)
        self._movie.setCacheMode(QMovie.CacheAll)
        self._movie.frameChanged.connect(lambda _n: self.update())
        self.setWindowFlags(Qt.SplashScreen | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(460, 440)
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.center() - self.rect().center())
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(self.DURATION)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.valueChanged.connect(self._tick)
        self._anim.finished.connect(self.finish)

    def showEvent(self, event):
        super().showEvent(event)
        if not self._started:
            self._started = True
            self._movie.start()
            self._anim.start()

    def _tick(self, value):
        self._t = float(value)
        self.update()

    def mousePressEvent(self, event):  # clique para pular a intro
        self.finish()

    def finish(self):
        if self._done:
            return
        self._done = True
        self._anim.stop()
        self._movie.stop()
        self._on_finish()
        self.close()

    def paintEvent(self, _):
        t = self._t
        ease = QEasingCurve(QEasingCurve.OutCubic)
        if t < 0.25:                       # entrada: aparece e cresce
            k = ease.valueForProgress(t / 0.25)
            alpha, scale = k, 0.75 + 0.25 * k
        elif t < 0.8:                      # segura com uma leve pulsada
            alpha = 1.0
            scale = 1.0 + 0.015 * math.sin((t - 0.25) / 0.55 * math.pi * 2)
        else:                              # saída: some e cresce um pouco
            k = (t - 0.8) / 0.2
            alpha, scale = 1.0 - k, 1.0 + 0.08 * k

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setRenderHint(QPainter.TextAntialiasing)
        cx, cy = self.width() / 2, self.height() / 2

        frame = self._movie.currentPixmap()
        if not frame.isNull():
            size = 320 * scale
            p.setOpacity(alpha)
            p.drawPixmap(QRectF(cx - size / 2, cy - size / 2, size, size),
                         frame, QRectF(frame.rect()))
        p.end()
