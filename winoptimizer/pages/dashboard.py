"""Aba Painel."""

from PySide6.QtGui import (
    QFont,
)
from PySide6.QtWidgets import (
    QApplication,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)
from ..appearance import (
    T,
    Tf,
)
from ..config import (
    FONT,
    MUTED,
)
from ..monitor import (
    CpuSampler,
    PollThread,
    read_fast_stats,
    SlowSensors,
)
from ..widgets import (
    card,
    page_shell,
    stat_card,
)


class Dashboard(QWidget):
    """Painel de monitoramento: todos os números vêm de leituras reais do Windows."""
    def __init__(self, parent_window):
        super().__init__()
        self.window_ref=parent_window
        self._visible=False   # vira True quando a aba Painel é exibida
        self.last={}
        scroll,lay=page_shell("Painel","Monitoramento em tempo real do seu computador")
        root=QVBoxLayout(self); root.setContentsMargins(0,0,0,0); root.addWidget(scroll)
        hero=card(); hl=QHBoxLayout(hero); hl.setContentsMargins(26,20,26,20); hl.setSpacing(20)
        texts=QVBoxLayout(); texts.setSpacing(4)
        title=QLabel("Seu computador agora"); title.setFont(QFont(FONT["gothic"],22))
        self.description=QLabel("Os valores são lidos diretamente do Windows e atualizados automaticamente.")
        self.description.setWordWrap(True); self.description.setStyleSheet(f"color:{MUTED};font-size:13px;")
        texts.addWidget(title); texts.addWidget(self.description); hl.addLayout(texts,1)
        lay.addWidget(hero)
        wait="Aguardando leitura..."
        self.cpu=stat_card("Processador (uso)","--",0,wait)
        self.ram=stat_card("Memória RAM (uso)","--",0,wait)
        self.disk=stat_card("Disco do sistema (uso)","--",0,wait)
        self.gpu=stat_card("Placa de vídeo (uso)","--",0,wait)
        self.cpu_temp=stat_card("Temperatura do processador","--",0,wait)
        grid=QGridLayout(); grid.setHorizontalSpacing(16); grid.setVerticalSpacing(16)
        for i,w in enumerate((self.cpu,self.ram,self.disk,self.gpu,self.cpu_temp)):
            grid.addWidget(w,i//3,i%3)
        for col in range(3): grid.setColumnStretch(col,1)
        lay.addLayout(grid)
        info=card(); il=QVBoxLayout(info); il.setContentsMargins(20,16,20,16)
        self.analysis_label=QLabel("Coletando as primeiras leituras...")
        self.analysis_label.setWordWrap(True); self.analysis_label.setStyleSheet(f"color:{MUTED};font-size:12px;")
        il.addWidget(self.analysis_label); lay.addWidget(info); lay.addStretch()
        sampler=CpuSampler(); sensors=SlowSensors(); self.sampler=sampler
        self.fast=PollThread(lambda: read_fast_stats(sampler),1000,gate=lambda: self._visible,parent=self)
        self.slow=PollThread(sensors.read,8000,gate=lambda: self._visible,parent=self)
        self.fast.result.connect(self.on_fast); self.slow.result.connect(self.on_slow)
        self.fast.start(); self.slow.start()
        QApplication.instance().aboutToQuit.connect(self.shutdown)

    def showEvent(self,event):
        # só lê com a aba Painel aberta; ao voltar para ela, lê na hora em vez de esperar o intervalo
        self._visible=True
        self.sampler._prev=None   # a média do tempo em que ficou pausado não é o uso de agora
        self.fast.poke(); self.slow.poke()
        super().showEvent(event)

    def hideEvent(self,event):
        self._visible=False   # com outra aba aberta, pausa as leituras mais pesadas
        super().hideEvent(event)

    def shutdown(self):
        if getattr(self,"_down",False): return
        self._down=True
        self.fast.stop(); self.slow.stop()

    @staticmethod
    def _show(widget,text,fraction,sub):
        widget.value_label.setText(T(text)); widget.bar.setValue(max(0.0,min(1.0,fraction))); widget.sub_label.setText(T(sub))

    def on_fast(self,d):
        cpu=d.get("cpu"); mem=d.get("mem"); disk=d.get("disk")
        if cpu is not None:
            self.last["cpu"]=cpu
            self._show(self.cpu,f"{cpu:.0f}%",cpu/100,"Uso total de todos os núcleos")
        if mem is not None:
            self.last["mem"]=mem
            gb=1024**3
            self._show(self.ram,f"{mem:.0f}%",mem/100,Tf("{u:.1f} GB de {t:.1f} GB em uso",u=d['mem_used']/gb,t=d['mem_total']/gb))
        if disk is not None:
            self.last["disk"]=disk
            self._show(self.disk,f"{disk:.0f}%",disk/100,"Espaço ocupado na unidade do sistema")
        self.update_notes()

    def on_slow(self,d):
        for key in ("gpu_util","cpu_temp"):
            self.last[key]=d.get(key)
        name=d.get("gpu_name")
        util=d.get("gpu_util")
        if util is not None:
            self._show(self.gpu,f"{util:.0f}%",util/100,name or "Placa de vídeo")
        else:
            self._show(self.gpu,"Indisponível",0,(name+" — " if name else "")+T("o Windows não informou o uso da GPU"))
        ctemp=d.get("cpu_temp")
        if ctemp is not None:
            self._show(self.cpu_temp,f"{ctemp:.0f} °C",ctemp/100,Tf("Fonte: {s}",s=T(d.get('cpu_temp_src') or 'sensor')))
        else:
            self._show(self.cpu_temp,"Indisponível",0,"Requer sensor (ex.: LibreHardwareMonitor aberto)")
        self.update_notes()

    def update_notes(self):
        l=self.last; issues=[]
        if (l.get("cpu") or 0)>=90: issues.append("Uso de processador muito alto neste momento.")
        if (l.get("mem") or 0)>=85: issues.append("Uso de memória elevado.")
        if (l.get("disk") or 0)>=90: issues.append("Disco do sistema quase cheio.")
        if (l.get("gpu_util") or 0)>=95: issues.append("Placa de vídeo com uso muito alto.")
        if (l.get("cpu_temp") or 0)>=90: issues.append("Temperatura elevada.")
        self.analysis_label.setText(" • ".join(T(i) for i in issues) if issues else T("Nenhum indicador crítico no momento."))
