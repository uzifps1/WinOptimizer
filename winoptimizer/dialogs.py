"""Janelas de mensagem, escolha, confirmação e progresso."""

from PySide6.QtCore import (
    Qt,
    Slot,
)
from PySide6.QtGui import (
    QFont,
)
from PySide6.QtWidgets import (
    
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
)
from .config import (
    BLUE,
    CARD,
    CARD_BORDER,
    FONT,
    MUTED,
    PURPLE,
    TEXT,
)
from .widgets import GradientButton, Orb


class ConfirmOptimizationDialog(QDialog):
    """Confirmação visual integrada ao tema do WinOptimizer."""
    def __init__(self, warnings=None, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        self.setFixedWidth(470)

        root = QVBoxLayout(self)
        root.setContentsMargins(1, 1, 1, 1)
        panel = QFrame()
        panel.setObjectName("confirmPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(25, 21, 25, 23)
        layout.setSpacing(15)

        header = QHBoxLayout()
        orb = Orb(48, "W", glow=False)
        header.addWidget(orb)
        heading = QVBoxLayout()
        heading.setSpacing(3)
        title = QLabel("Confirmar otimizações")
        title.setStyleSheet(f"color:{TEXT};font-size:19px;font-weight:600;")
        subtitle = QLabel("WinOptimizer • Aplicação de ajustes")
        subtitle.setStyleSheet(f"color:{MUTED};font-size:11px;")
        heading.addWidget(title)
        heading.addWidget(subtitle)
        header.addLayout(heading, 1)
        close = QPushButton("×")
        close.setFixedSize(30, 30)
        close.setCursor(Qt.PointingHandCursor)
        close.setStyleSheet(f"QPushButton{{color:{MUTED};background:transparent;border:0;font-size:22px;}} QPushButton:hover{{color:{TEXT};background:#211a30;border-radius:9px;}}")
        close.clicked.connect(self.reject)
        header.addWidget(close, 0, Qt.AlignTop)
        layout.addLayout(header)

        message = QLabel("As opções ativadas serão aplicadas em sequência.")
        message.setWordWrap(True)
        message.setStyleSheet(f"color:{TEXT};font-size:13px;")
        layout.addWidget(message)

        for text in warnings or []:
            warning = QFrame()
            warning.setStyleSheet("QFrame{background:#24151d;border:1px solid #633044;border-radius:11px;}")
            warning_layout = QHBoxLayout(warning)
            warning_layout.setContentsMargins(12, 10, 12, 10)
            warning_icon = QLabel("!")
            warning_icon.setFixedSize(22, 22)
            warning_icon.setAlignment(Qt.AlignCenter)
            warning_icon.setStyleSheet("background:#8d2948;color:white;border-radius:11px;font-weight:700;")
            warning_text = QLabel(text)
            warning_text.setWordWrap(True)
            warning_text.setStyleSheet("color:#f2c6d2;font-size:12px;border:0;background:transparent;")
            warning_layout.addWidget(warning_icon)
            warning_layout.addWidget(warning_text, 1)
            layout.addWidget(warning)

        question = QLabel("Deseja continuar?")
        question.setStyleSheet(f"color:{MUTED};font-size:12px;")
        layout.addWidget(question)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        buttons.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.setCursor(Qt.PointingHandCursor)
        cancel.setFixedSize(112, 39)
        cancel.setStyleSheet(f"QPushButton{{background:#171420;color:#c5c1d0;border:1px solid #30283e;border-radius:11px;font-size:12px;font-weight:600;}} QPushButton:hover{{background:#211b2d;border-color:#51416b;color:{TEXT};}}")
        cancel.clicked.connect(self.reject)
        proceed = GradientButton("Continuar", primary=True)
        proceed.setFixedSize(125, 39)
        proceed.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(proceed)
        layout.addLayout(buttons)
        root.addWidget(panel)
        panel.setStyleSheet(f"QFrame#confirmPanel{{background:{CARD};border:1px solid {CARD_BORDER};border-radius:20px;}}")


class OptimizationDialog(QDialog):
    """Janela de progresso própria, alinhada ao tema roxo/azul do app."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        self.setFixedWidth(510)
        root = QVBoxLayout(self)
        root.setContentsMargins(1, 1, 1, 1)
        panel = QFrame()
        panel.setObjectName("optimizationPanel")
        outer = QVBoxLayout(panel)
        outer.setContentsMargins(26, 24, 26, 24)
        outer.setSpacing(14)

        top = QHBoxLayout()
        orb = Orb(54, "W", glow=False)
        top.addWidget(orb)
        heading = QVBoxLayout()
        heading.setSpacing(2)
        title = QLabel("Otimizando seu sistema")
        title.setFont(QFont(FONT["gothic"], 22))
        subtitle = QLabel("O WinOptimizer está aplicando os ajustes selecionados.")
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet(f"color:{MUTED};font-size:12px;")
        heading.addWidget(title)
        heading.addWidget(subtitle)
        top.addLayout(heading, 1)
        outer.addLayout(top)

        self.step_label = QLabel("Preparando otimizações...")
        self.step_label.setStyleSheet("color:#d8c8ff;font-size:12px;font-weight:600;")
        outer.addWidget(self.step_label)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(10)
        outer.addWidget(self.progress)

        self.counter = QLabel("0%")
        self.counter.setAlignment(Qt.AlignRight)
        self.counter.setStyleSheet(f"color:{MUTED};font-size:11px;")
        outer.addWidget(self.counter)

        self.detail = QLabel("Não feche o programa enquanto os ajustes estiverem sendo aplicados.")
        self.detail.setWordWrap(True)
        self.detail.setStyleSheet(f"color:{MUTED};font-size:11px;")
        outer.addWidget(self.detail)

        self.close_btn = GradientButton("Aguarde...", primary=False)
        self.close_btn.setEnabled(False)
        self.close_btn.setMinimumWidth(130)
        self.close_btn.clicked.connect(self.accept)
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(self.close_btn)
        outer.addLayout(buttons)
        root.addWidget(panel)
        panel.setStyleSheet(f"""
            QFrame#optimizationPanel {{ background:{CARD}; border:1px solid {CARD_BORDER}; border-radius:22px; }}
            QProgressBar {{ background:#211a30; border:0; border-radius:5px; }}
            QProgressBar::chunk {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {PURPLE},stop:1 {BLUE}); border-radius:5px; }}
        """)

    def reject(self):
        if self.close_btn.isEnabled():   # Esc não fecha a janela enquanto os ajustes estão sendo aplicados
            super().reject()

    @Slot(int, int, str)
    def update_progress(self, current, total, message):
        percent = int(current * 100 / max(total, 1))
        self.progress.setValue(percent)
        self.counter.setText(f"{percent}%  •  {current}/{total}")
        self.step_label.setText(message)

    def show_results(self, results):
        successes = sum(1 for ok, _, _ in results if ok)
        failures = len(results) - successes
        lines = sorted((("✓ " if ok else "✕ ") + f"{name}: {message}"[:160] for ok, name, message in results),
                       key=lambda l: not l.startswith("✕"))   # falhas primeiro; a janela não passa do tamanho da tela
        self.progress.setValue(100)
        self.counter.setText("100%  •  Processo finalizado")
        self.step_label.setText("Otimização concluída" if not failures else "Otimização concluída com avisos")
        self.detail.setText(f"{successes} ajuste(s) concluído(s) e {failures} com falha.\n\n" +
                            "\n".join(lines[:14]) + (f"\n… +{len(lines) - 14}" if len(lines) > 14 else ""))
        self.close_btn.setText("Fechar")
        self.close_btn.setEnabled(True)


class MessageDialog(QDialog):
    """Janela de mensagem no estilo do WinOptimizer (substitui o QMessageBox)."""
    KINDS = {
        "question": ("?", False),
        "info": ("i", False),
        "warning": ("!", True),
        "error": ("×", True),
    }

    def __init__(self, kind, title, text, yes_text="OK", no_text=None, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        self.setFixedWidth(450)
        glyph, danger = self.KINDS.get(kind, ("i", False))

        root = QVBoxLayout(self)
        root.setContentsMargins(1, 1, 1, 1)
        panel = QFrame()
        panel.setObjectName("msgPanel")
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(26, 24, 26, 24)
        lay.setSpacing(16)

        top = QHBoxLayout()
        top.setSpacing(14)
        icon = QLabel(glyph)
        icon.setFixedSize(44, 44)
        icon.setAlignment(Qt.AlignCenter)
        if danger:
            icon.setStyleSheet("background:#8d2948;color:white;border-radius:22px;font-size:22px;font-weight:700;")
        else:
            icon.setStyleSheet(
                f"background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {PURPLE},stop:1 {BLUE});"
                "color:white;border-radius:22px;font-size:22px;font-weight:700;")
        heading = QLabel(title)
        heading.setWordWrap(True)
        heading.setStyleSheet(f"color:{TEXT};font-size:18px;font-weight:600;")
        if kind != "question":  # perguntas ficam sem ícone
            top.addWidget(icon, 0, Qt.AlignTop)
        else:
            icon.deleteLater()
        top.addWidget(heading, 1, Qt.AlignVCenter)
        lay.addLayout(top)

        message = QLabel(text)
        message.setWordWrap(True)
        message.setTextInteractionFlags(Qt.TextSelectableByMouse)
        message.setStyleSheet("color:#c9c6d6;font-size:13px;")
        lay.addWidget(message)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        buttons.addStretch()
        if no_text:
            cancel = QPushButton(no_text)
            cancel.setCursor(Qt.PointingHandCursor)
            cancel.setFixedHeight(40)
            cancel.setMinimumWidth(110)
            cancel.setStyleSheet(
                "QPushButton{background:#171420;color:#c5c1d0;border:1px solid #30283e;border-radius:12px;"
                "font-size:12px;font-weight:600;padding:0 18px;}"
                "QPushButton:hover{background:#211b2d;border-color:#51416b;color:"+TEXT+";}")
            cancel.clicked.connect(self.reject)
            buttons.addWidget(cancel)
        confirm = GradientButton(yes_text, primary=True)
        confirm.setFixedHeight(40)
        confirm.setMinimumWidth(120)
        confirm.clicked.connect(self.accept)
        confirm.setDefault(True)
        buttons.addWidget(confirm)
        lay.addLayout(buttons)
        root.addWidget(panel)
        panel.setStyleSheet(
            f"QFrame#msgPanel{{background:{CARD};border:1px solid {CARD_BORDER};border-radius:20px;}}")

    @staticmethod
    def ask(parent, title, text, yes="Continuar", no="Cancelar"):
        return MessageDialog("question", title, text, yes, no, parent).exec() == QDialog.Accepted

    @staticmethod
    def info(parent, title, text, ok="OK"):
        MessageDialog("info", title, text, ok, None, parent).exec()

    @staticmethod
    def warn(parent, title, text, ok="OK"):
        MessageDialog("warning", title, text, ok, None, parent).exec()

    @staticmethod
    def error(parent, title, text, ok="OK"):
        MessageDialog("error", title, text, ok, None, parent).exec()
