"""Abas de opções (Limpeza, Rede, Mouse…)."""

from PySide6.QtCore import (
    QTimer,
)
from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
)
from ..config import (
    ACTIONS,
    ADMIN_SETTINGS,
    CLEAN_ACTIONS,
    DESTRUCTIVE,
    INFO,
    MUTED,
    ONE_SHOT,
    OPEN_ACTIONS,
    PAGE_INFO,
    exclusive_group,
    SESSION,
    WARNINGS,
)
from ..dialogs import MessageDialog
from ..storage import (
    load_toggles,
    save_toggle,
)
from ..system import friendly_error, is_admin, log, log_action
from ..tweaks import actual_state, apply_setting
from ..widgets import (
    card,
    divider,
    GradientButton,
    page_shell,
    show_feedback,
)
from ..workers import run_async
from .base import SettingRow
from .fullscreen import FullscreenCard


class SettingsPage(QWidget):
    def __init__(self, parent_window, title, subtitle, rows):
        super().__init__()
        self.window_ref=parent_window
        self.rows={}
        self.defaults={}
        scroll,lay=page_shell({"Drivers":"Drivers da GPU"}.get(title,title),subtitle,PAGE_INFO.get(title))
        root=QVBoxLayout(self); root.setContentsMargins(0,0,0,0); root.addWidget(scroll)
        c=card(); cl=QVBoxLayout(c); cl.setContentsMargins(22,10,22,10); cl.setSpacing(0)
        saved=load_toggles(SESSION.get("name") or "")   # estado salvo desta conta
        for i,(sid,name,desc,default) in enumerate(rows):
            if i: cl.addWidget(divider())
            state=saved.get(sid,default)
            real=actual_state(sid)
            if real is not None: state=real
            row=SettingRow(name,desc,state,sid,ACTIONS.get(sid),INFO.get(sid),WARNINGS.get(sid))
            self.rows[sid]=row
            self.defaults[sid]=default
            if row.button is not None:
                row.button.clicked.connect(lambda checked=False, key=sid: self.on_action(key))
            else:
                row.toggle.toggled.connect(lambda checked, key=sid: self.on_toggle(key,checked))
            cl.addWidget(row)
        lay.addWidget(c)
        self._scroll=scroll   # usado para rolar até a opção vinda da busca
        if title == "Desempenho":
            lay.addWidget(FullscreenCard())
        has_toggles=any(row.toggle is not None for row in self.rows.values())
        # Dica fixa (só nas abas com botões liga/desliga); as mensagens de retorno voltam a ela depois de 5 s
        self._idle="As opções são aplicadas ao alternar o botão." if has_toggles else ""
        self._idle_style=f"color:{MUTED};font-size:12px;"
        self.status=QLabel(self._idle)
        self.status.setWordWrap(True); self.status.setStyleSheet(self._idle_style)
        lay.addWidget(self.status)
        if has_toggles:   # "Restaurar alterações" só onde existe algo para desfazer
            footer=QHBoxLayout(); footer.addStretch()
            restore=GradientButton("Restaurar alterações",False); restore.clicked.connect(self.window_ref.restore_settings)
            footer.addWidget(restore); lay.addLayout(footer)
        lay.addStretch()

    def focus_setting(self, sid):
        """Vindo da busca: rola até a opção e a destaca por um instante."""
        row = self.rows.get(sid)
        if row is None:
            return
        self._scroll.ensureWidgetVisible(row, 0, 80)
        row.setStyleSheet("#settingRow{background:rgba(124,178,255,46);border-radius:12px;}")
        QTimer.singleShot(1600, lambda: row.setStyleSheet(""))

    def set_status(self, text, ok=None):
        color = MUTED if ok is None else ("#6ee7a8" if ok else "#ff5a7a")
        show_feedback(self.status, text, f"color:{color};font-size:12px;",
                      self._idle, self._idle_style, persistent=str(text).endswith("..."))

    def on_action(self,sid):
        row=self.rows[sid]
        if sid in ADMIN_SETTINGS and not is_admin():
            self.window_ref.ask_admin("Esta opção exige administrador.")
            return
        if sid in DESTRUCTIVE and not MessageDialog.ask(
                self,"Confirmar ação",DESTRUCTIVE[sid]+"\n\nDeseja continuar?","Continuar","Cancelar"):
            return
        if sid in OPEN_ACTIONS:   # só abre uma janela do Windows: roda direto, sem espera
            try:
                self.set_status(apply_setting(sid,True),True)
                log_action(f"{row.title}: aberto")
            except Exception as exc:
                log(f"Falha ao abrir {sid}: {exc}")
                log_action(f"{row.title}: falhou ({friendly_error(exc)})",False)
                self.set_status(f"Falha: {friendly_error(exc)}",False)
                MessageDialog.error(self,"Não foi possível abrir",friendly_error(exc))
            return
        label=row.button.text()
        row.button.setEnabled(False); row.button.setText("Aguarde...")
        self.set_status("Aplicando...")
        def finish():
            row.button.setEnabled(True); row.button.setText(label)
        def success(message):
            finish(); self.set_status(message,True)
            log_action(f"{row.title}: {message}")
            if sid in CLEAN_ACTIONS:   # aviso na tela: a limpeza terminou
                MessageDialog.info(self.window(),"Limpeza concluída",message)
        def failure(message):
            finish(); self.set_status(f"Falha: {message}",False)
            log_action(f"{row.title}: falhou ({message})",False)
            MessageDialog.error(self,"Não foi possível concluir",message)
        run_async(self,lambda:apply_setting(sid,True),success,failure,critical=True)

    def remember(self,sid,value):
        try: save_toggle(sid,value,SESSION.get("name") or "")
        except Exception as exc: log(f"Não foi possível salvar o estado de {sid}: {exc}")

    def reset_toggles(self):
        for sid,row in self.rows.items():
            if row.toggle is not None:
                row.toggle.setChecked(self.defaults.get(sid,False),emit=False)

    def on_toggle(self,sid,checked):
        row=self.rows[sid]
        if not checked and sid in ONE_SHOT:
            self.set_status("Desmarcado. Nenhuma alteração foi feita.")
            self.remember(sid,False)
            return
        if sid in ADMIN_SETTINGS and not is_admin():
            row.toggle.setChecked(not checked,emit=False)
            self.window_ref.ask_admin("Esta opção exige administrador.")
            return
        if checked and sid in DESTRUCTIVE:
            if not MessageDialog.ask(self,"Confirmar ação",DESTRUCTIVE[sid]+"\n\nDeseja continuar?","Continuar","Cancelar"):
                row.toggle.setChecked(False,emit=False)
                return
        group=exclusive_group(sid)
        before={o:self.rows[o].toggle.isChecked() for o in (group or ()) if o!=sid and o in self.rows and self.rows[o].toggle is not None}
        if checked and group:
            for other in group:
                if other!=sid and other in self.rows:
                    self.rows[other].toggle.setChecked(False,emit=False)
        row.toggle.setEnabled(False)
        self.set_status("Aplicando...")
        def operation():
            return apply_setting(sid,checked)
        def success(message):
            row.toggle.setEnabled(True)
            self.set_status(message,True)
            log_action(f"{row.title}: {'ativado' if checked else 'desativado'}")
            self.remember(sid,checked)
            if checked and group:
                for other in group:
                    if other!=sid and other in self.rows: self.remember(other,False)
        def failure(message):
            row.toggle.setEnabled(True)
            row.toggle.setChecked(not checked,emit=False)
            for other,was in before.items(): self.rows[other].toggle.setChecked(was,emit=False)
            self.set_status(f"Falha: {message}",False)
            log_action(f"{row.title}: falhou ({message})",False)
            MessageDialog.error(self,"Não foi possível aplicar",message)
        run_async(self,operation,success,failure,critical=True)
