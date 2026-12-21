"""Aba Reparar o Windows."""

from PySide6.QtCore import (
    Qt,
)
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QVBoxLayout,
)
from ..appearance import (
    _translate_text,
    T,
    Tf,
)
from ..config import (
    MUTED,
    REPAIR_TASKS,
)
from ..dialogs import MessageDialog
from ..system import is_admin, log_action
from ..widgets import (
    card,
    divider,
    GradientButton,
    page_shell,
)
from ..workers import CommandRunner
from .base import SettingRow


class RepairPage(QWidget):
    """sfc, DISM e chkdsk com barra de progresso."""
    def __init__(self, parent_window):
        super().__init__()
        self.window_ref=parent_window; self.runner=None; self.current=None; self.buttons={}
        scroll,lay=page_shell("Reparar o Windows","Procure e conserte arquivos e o disco do Windows (requer administrador)")
        root=QVBoxLayout(self); root.setContentsMargins(0,0,0,0); root.addWidget(scroll)
        c=card(); cl=QVBoxLayout(c); cl.setContentsMargins(22,10,22,10); cl.setSpacing(0)
        for i,(tid,(title,desc,button,args,stdin,confirm)) in enumerate(REPAIR_TASKS.items()):
            if i: cl.addWidget(divider())
            row=SettingRow(title,desc,False,tid,button,None,None)
            row.button.clicked.connect(lambda checked=False,k=tid:self.start(k)); self.buttons[tid]=row.button; cl.addWidget(row)
        lay.addWidget(c)
        pc=card(); pl=QVBoxLayout(pc); pl.setContentsMargins(22,16,22,16); pl.setSpacing(8)
        self.status=QLabel("Escolha uma verificação acima."); self.status.setStyleSheet(f"color:{MUTED};font-size:12px;"); self.status.setWordWrap(True)
        self.bar=QProgressBar(); self.bar.setRange(0,100); self.bar.setValue(0); self.bar.setFixedHeight(14); self.bar.setTextVisible(False)
        self.log=QPlainTextEdit(); self.log.setReadOnly(True); self.log.setFixedHeight(150)
        self.log.setStyleSheet("QPlainTextEdit{background:#0d0d13;color:#d6d6e2;border:1px solid #1c1730;border-radius:12px;padding:8px;font-family:Consolas;font-size:11px;}")
        self.log.setPlaceholderText(_translate_text("O resultado aparece aqui."))
        self.cancel_btn=GradientButton("Cancelar",False); self.cancel_btn.setFixedHeight(38); self.cancel_btn.clicked.connect(self.cancel); self.cancel_btn.hide()
        pl.addWidget(self.status); pl.addWidget(self.bar); pl.addWidget(self.log); pl.addWidget(self.cancel_btn,0,Qt.AlignLeft)
        lay.addWidget(pc); lay.addStretch()

    def start(self,tid):
        if self.runner is not None: return
        if not is_admin():
            self.window_ref.ask_admin("O reparo do Windows exige administrador."); return
        title,desc,button,args,stdin,confirm=REPAIR_TASKS[tid]
        if confirm and not MessageDialog.ask(self,title,desc+"\n\n"+T("O reparo só começa na próxima reinicialização do computador."),"Agendar","Cancelar"):
            return
        self.current=tid; self.log.clear(); self.bar.setValue(0)
        log_action(f"Reparar o Windows: {T(title)} iniciado")
        self.status.setText(Tf("Executando: {t}...",t=T(title)))
        for b in self.buttons.values(): b.setEnabled(False)
        self.cancel_btn.show()
        self.runner=CommandRunner(args,stdin,self)
        self.runner.progress.connect(self.on_progress); self.runner.line.connect(self.on_line); self.runner.done.connect(self.on_done)
        self.runner.start()

    def on_progress(self,value):
        self.bar.setValue(value)

    def on_line(self,text):
        self.log.appendPlainText(text)

    def cancel(self):
        if self.runner is not None: self.runner.cancel()

    def wait_finished(self):
        if self.runner is not None: self.runner.wait(3000)

    def on_done(self,code):
        runner=self.runner; self.runner=None
        if runner is not None: runner.wait(2000)
        for b in self.buttons.values(): b.setEnabled(True)
        self.cancel_btn.hide()
        if code==-2: msg,ok="Cancelado."," "
        elif code==0:
            msg="Concluído. Veja o resultado abaixo."; ok="1"
            self.bar.setValue(100)
        elif self.current=="chkdsk_scan" and code==1:
            msg="O disco tem erros. Use \"Reparar o disco\" para corrigir."; ok=""
        elif self.current=="chkdsk_fix":
            msg="Reparo agendado. Reinicie o computador para executá-lo."; ok="1"
        else:
            msg=Tf("O comando terminou com o código {c}. Veja o texto abaixo.",c=code); ok=""
        log_action(f"Reparar o Windows: {self.current} — {msg}", code in (0,-2) or (self.current=="chkdsk_fix"))
        self.status.setText(_translate_text(msg))
        self.status.setStyleSheet(("color:#6ee7a8;" if ok=="1" else (f"color:{MUTED};" if ok==" " else "color:#ff5a7a;"))+"font-size:12px;font-weight:600;")
