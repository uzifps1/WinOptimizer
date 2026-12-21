"""Janela principal: login e painel numa só janela."""

import json
from PySide6.QtCore import (
    QSize,
    Qt,
    QThread,
    QTimer,
    Slot,
)
from PySide6.QtGui import (
    QAction,
    QFont,
    QIcon,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)
from . import skins
from .accounts import (
    clear_remember,
    request_admin,
    save_remember,
)
from .appearance import T, Tf, translate_tree
from .config import (
    ADMIN_SETTINGS,
    DESTRUCTIVE,
    MUTED,
    PREFS,
    SESSION,
    ONE_SHOT,
    SETTING_GROUPS,
    UI_FONT,
)
from .navigation import NAV_GROUPS, build_index, group_of, search as nav_search
from .dialogs import (
    ConfirmOptimizationDialog,
    MessageDialog,
    OptimizationDialog,
)
from .login import LoginPage
from .pages import (
    AppsPage,
    AppSettingsPage,
    Dashboard,
    RepairPage,
    DiagnosticsPage,
    HistoryPage, RestorePage,
    SettingsPage,
)
from .styles import apply_account_look
from .storage import (
    clear_toggles,
    
    load_user_prefs,
    save_prefs,
)
from .system import friendly_error, is_admin, log, log_action
from .tweaks import describe_restore, restore_all
from .widgets import (
    SideGlass, SnapScroll, PillButton, NavHeader, fade_in,
    Avatar,
    divider,
    FramelessWindow,
    GradientButton,
    make_app_icon,
    TitleBar,
)
from .workers import OptimizationWorker, run_async


# ---------------------------------------------------------------------------
# JANELA PRINCIPAL
# ---------------------------------------------------------------------------
class MainWindow(FramelessWindow):
    """Janela única: login, ativação e painel ficam todos aqui dentro."""
    def __init__(self, skip_login=False):
        super().__init__(); self.user = {}; self._workers = []; self.panel = None; self.tray = None
        self.resize(1080, 700); self.setMinimumSize(940, 640)
        root = QVBoxLayout(self); root.setContentsMargins(0, 0, 0, 0); root.setSpacing(0); self.title_bar = TitleBar(self); root.addWidget(self.title_bar)
        self.pages = QStackedWidget(); root.addWidget(self.pages, 1)
        self.stack = QStackedWidget(); self._anim_ready = False   # vazio até o login (fechar na tela de login não dá erro)
        if not skip_login:
            self.show_login()

    def _show_page(self, page):
        self.pages.addWidget(page); self.pages.setCurrentWidget(page)
        translate_tree(page)

    def show_login(self):
        SESSION["name"] = None; SESSION["role"] = None
        self.title_bar.gear.hide()   # a engrenagem só existe com o usuário conectado
        self._show_page(LoginPage(self.start_session))

    def open_settings(self):
        """Engrenagem da barra de título: abre a aba Configurações."""
        if self.panel is not None and "Configurações" in getattr(self, "page_names", []):
            self.go_to("Configurações")

    def start_session(self, user, remember=None, start="Painel"):
        """Depois de um login verificado: abre o painel (sem key, as opções ficam bloqueadas)."""
        if remember is True and user.get("name"):
            try: save_remember(user["name"])
            except Exception as exc: log(f"Manter conectado: {exc}")
        elif remember is False:
            clear_remember()
        # cada conta tem o seu tema, estilo, cor e idioma: se forem outros, recria a janela com eles
        if apply_account_look(load_user_prefs(user.get("name", ""))):
            SESSION["name"] = user.get("name"); SESSION["role"] = user.get("role"); save_prefs()
            new = MainWindow(skip_login=True)
            if self.isVisible(): new.setGeometry(self.geometry())   # janela ainda não mostrada (entrada automática) fica centralizada
            QApplication.instance().main_window = new
            new.build_panel(user, start); new.show()
            self.hide(); QTimer.singleShot(0, self.close)
            return
        self.build_panel(user, start)

    def build_panel(self, user, start="Painel"):
        user = user or {}; self.user = user
        username = user.get("name", "")
        SESSION["name"] = username; SESSION["role"] = user.get("role")
        panel = QWidget()
        body = QHBoxLayout(panel); body.setContentsMargins(16, 6, 10, 16); body.setSpacing(18)
        side = SideGlass(); side.setObjectName("sidebar"); side.setFixedWidth(220)
        sl = QVBoxLayout(side); sl.setContentsMargins(14, 16, 14, 12); sl.setSpacing(4)
        if username:
            prof = QHBoxLayout(); prof.setContentsMargins(6, 0, 6, 8); prof.setSpacing(12); prof.addWidget(Avatar(username, 46))
            info = QVBoxLayout(); info.setSpacing(0); shown = username if len(username) <= 12 else username[:11] + "…"
            nm = QLabel(shown); nm.setFont(QFont(UI_FONT, 11, QFont.Weight.DemiBold))
            info.addStretch(); info.addWidget(nm); info.addStretch(); prof.addLayout(info, 1)
            sl.addLayout(prof); sl.addWidget(divider()); sl.addSpacing(6)
        self.nav_search = QLineEdit(); self.nav_search.setPlaceholderText(T("Buscar no menu…")); self.nav_search.setClearButtonEnabled(True)
        self.nav_search.setFixedHeight(34); self.nav_search.setStyleSheet("QLineEdit{border-radius:17px;padding:0 12px;font-size:13px;}"); self.nav_search.textChanged.connect(self._on_nav_search); self.nav_search.returnPressed.connect(self._open_first_result)
        sl.addWidget(self.nav_search)
        self.nav_results = QListWidget(); self.nav_results.setObjectName("navResults"); self.nav_results.setFrameShape(QFrame.NoFrame)
        self.nav_results.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); self.nav_results.setWordWrap(True); self.nav_results.setCursor(Qt.PointingHandCursor)
        self.nav_results.setStyleSheet("QListWidget#navResults{background:transparent;border:none;outline:none;} QListWidget#navResults::item{padding:7px 8px;border-radius:10px;} QListWidget#navResults::item:hover,QListWidget#navResults::item:selected{background:rgba(124,92,255,60);}")
        self.nav_results.itemClicked.connect(self._open_result); self.nav_results.hide(); sl.addWidget(self.nav_results, 1)
        self._anim_ready = False
        self.stack = QStackedWidget(); self.stack.currentChanged.connect(self._page_changed); group = QButtonGroup(self); group.setExclusive(True); self.nav_group = group
        nav_box = QWidget(); nav_box.setObjectName("navBox"); nav_box.setStyleSheet("#navBox{background:transparent;}")
        nav_lay = QVBoxLayout(nav_box); nav_lay.setContentsMargins(0, 0, 4, 4); nav_lay.setSpacing(4)
        nav_scroll = SnapScroll(44 if skins.active() else 40); nav_scroll.setWidgetResizable(True); nav_scroll.setObjectName("navScroll"); nav_scroll.setFrameShape(QFrame.NoFrame)
        nav_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        nav_scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        nav_scroll.setWidget(nav_box); nav_scroll.viewport().setAutoFillBackground(False)
        # Ordem das abas: Painel, Proteção, Diagnóstico e as demais
        groups = list(SETTING_GROUPS)
        protection = [g for g in groups if g[0] == "Proteção"]
        others = [g for g in groups if g[0] != "Proteção"]
        page_specs = [("Painel", None)]
        for title, subtitle, rows in protection: page_specs.append((title, (subtitle, rows)))
        page_specs.append(("Diagnóstico", "diagnostics"))
        for title, subtitle, rows in others:
            page_specs.append((title, (subtitle, rows)))
            if title == "Limpeza":   # ferramentas novas ficam logo depois da Limpeza
                page_specs.append(("Reparar o Windows", "repair")); page_specs.append(("Remover apps", "apps"))
        page_specs.append(("Desfazer alterações", "undo"))
        page_specs.append(("Histórico", "history"))
        page_specs.append(("Configurações", "config"))
        self.page_names = [n for n, _ in page_specs]
        pitch_h = 40 if skins.active() else 36
        buttons = {}; self._nav_headers = []
        for index, (name, data) in enumerate(page_specs):
            if data != "config":   # Configurações só abre pela engrenagem da barra de título, não fica na lista
                btn = PillButton(name); btn.setObjectName("nav"); btn.setCheckable(True); btn.setCursor(Qt.PointingHandCursor); btn.setFixedHeight(36)
                if skins.active():   # ícone de cada aba (claro quando a aba está marcada)
                    skin = skins.current(); icon_name = skins.nav_icon_name(name)
                    qicon = QIcon(); qicon.addPixmap(skins.icon(icon_name, skin["icon_idle"], 20), QIcon.Normal, QIcon.Off)
                    qicon.addPixmap(skins.icon(icon_name, "#ffffff", 20), QIcon.Normal, QIcon.On)
                    btn.setIcon(qicon); btn.setIconSize(QSize(20, 20)); btn.setFixedHeight(40)
                btn.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed); group.addButton(btn, index); buttons[name] = btn
                btn.clicked.connect(lambda checked=False, i=index: self.stack.setCurrentIndex(i))
            if data is None: page = Dashboard(self)
            elif data == "diagnostics": page = DiagnosticsPage(self)
            elif data == "config": page = AppSettingsPage(self)
            elif data == "repair": page = RepairPage(self)
            elif data == "apps": page = AppsPage(self)
            elif data == "history": page = HistoryPage(self)
            elif data == "undo": page = RestorePage(self)
            else: page = SettingsPage(self, name, *data)
            self.stack.addWidget(page)
        # Grupos recolhíveis: cada título tem a mesma altura de um item, então a rolagem continua certinha
        collapsed = set(PREFS.get("nav_fechados", []))
        by_group = {}
        for name in buttons: by_group.setdefault(group_of(name), []).append(name)
        for gtitle, order in NAV_GROUPS:
            names = [n for n in order if n in buttons] + [n for n in by_group.get(gtitle, []) if n not in order]
            if not names: continue
            header = NavHeader(gtitle, gtitle in collapsed); header.setFixedHeight(pitch_h); header.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            header.group_buttons = [buttons[n] for n in names]
            header.clicked.connect(lambda checked=False, h=header: self._toggle_group(h))
            nav_lay.addWidget(header); self._nav_headers.append(header)
            for n in names: nav_lay.addWidget(buttons[n])
            for b in header.group_buttons: b.setVisible(gtitle not in collapsed)   # só depois de entrar no layout (senão vira janela solta)
        nav_lay.addStretch(); self.nav_scroll = nav_scroll; sl.addWidget(nav_scroll, 1)
        self._nav_index = build_index([n for n in self.page_names if n in buttons or n == "Configurações"], SETTING_GROUPS, T)
        logout = GradientButton("Sair da conta", False, icon_name="logout"); logout.setFixedHeight(31 if skins.active() else 34); logout.setMinimumWidth(80); logout.clicked.connect(self.logout)
        sl.addWidget(logout)
        admin_label = QLabel(T("Criador") + ": uzifps1")
        admin_label.setAlignment(Qt.AlignCenter); admin_label.setStyleSheet(f"color:{MUTED};font-size:10px;")
        sl.addWidget(admin_label)
        ver = QLabel("v0.69 (" + T("beta") + ") • WinOptimizer"); ver.setAlignment(Qt.AlignCenter); ver.setStyleSheet(f"color:{MUTED};font-size:11px;"); sl.addWidget(ver)
        body.addWidget(side); body.addWidget(self.stack, 1)
        self.panel = panel
        self._show_page(panel)
        self.title_bar.gear.show()
        self.go_to(start if start in self.page_names else "Painel")
        QTimer.singleShot(0, lambda: setattr(self, "_anim_ready", True))   # só anima as trocas feitas depois da montagem
        self.setup_tray()

    def dashboard(self):
        for index in range(self.stack.count()):
            if isinstance(self.stack.widget(index), Dashboard):
                return self.stack.widget(index)
        return None

    def running_task(self):
        for index in range(self.stack.count()):
            page = self.stack.widget(index)
            if isinstance(page, RepairPage) and page.runner is not None:
                return page
        return None

    def busy_threads(self):
        """Threads que ainda estão alterando o Windows (otimização, remover apps, desfazer, ativar...)."""
        found = []
        def alive(t):
            try: return t is not None and t.isRunning()
            except RuntimeError: return False   # a thread já terminou e foi apagada
        if alive(getattr(self, "optimization_thread", None)):
            found.append(self.optimization_thread)
        for holder in [self] + [self.stack.widget(i) for i in range(self.stack.count())]:
            for entry in list(getattr(holder, "_workers", [])):
                try:
                    if getattr(entry[0], "critical", False) and alive(entry[0]): found.append(entry[0])
                except RuntimeError:
                    pass
        return found

    def confirm_leave_task(self):
        """Pergunta antes de algo que interrompa uma tarefa em andamento (reparo, otimização, remoção de apps...)."""
        if self.running_task() is None and self.busy_threads():
            if not MessageDialog.ask(self, "Tarefa em andamento",
                    T("O programa ainda está aplicando mudanças no Windows. Se fechar agora, elas podem ficar pela metade.") + "\n\n" + T("Deseja continuar?"),
                    "Fechar mesmo assim", "Aguardar terminar"):
                return False
            return True
        page = self.running_task()
        if page is None:
            return True
        if MessageDialog.ask(self, "Reparo em andamento",
                T("Há um reparo do Windows em andamento. Se continuar, ele será cancelado e pode ficar incompleto.") + "\n\n" + T("Deseja continuar?"),
                "Cancelar o reparo", "Continuar aqui"):
            return True
        return False

    def closeEvent(self, event):
        if not self.confirm_leave_task():
            event.ignore(); return
        page = self.running_task()
        if page is not None:
            page.cancel(); page.wait_finished()
        for thread in self.busy_threads():   # dá um tempo para a tarefa terminar o passo atual, sem travar o fechamento
            try: thread.wait(6000)
            except RuntimeError: pass
        super().closeEvent(event)

    def _page_changed(self, index):
        if self._anim_ready and self.isVisible():
            page = self.stack.widget(index)
            if page is not None: fade_in(page)

    def _toggle_group(self, header):
        header.set_collapsed(not header.collapsed)
        for b in header.group_buttons: b.setVisible(not header.collapsed)
        PREFS["nav_fechados"] = [h.title for h in self._nav_headers if h.collapsed]; save_prefs()

    def _on_nav_search(self, text):
        found = nav_search(text, self._nav_index) if text.strip() else []
        self.nav_results.clear()
        for tab, sid, shown in found:
            item = QListWidgetItem(shown); item.setData(Qt.UserRole, (tab, sid)); self.nav_results.addItem(item)
        if text.strip() and not found:
            item = QListWidgetItem(T("Nada encontrado")); item.setFlags(Qt.NoItemFlags); self.nav_results.addItem(item)
        searching = bool(text.strip())
        self.nav_results.setVisible(searching); self.nav_scroll.setVisible(not searching)

    def _open_first_result(self):
        item = self.nav_results.item(0)
        if item is not None and item.data(Qt.UserRole): self._open_result(item)

    def _open_result(self, item):
        data = item.data(Qt.UserRole)
        if not data: return
        tab, sid = data
        self.nav_search.clear()
        if tab in self.page_names:
            self.go_to(tab)
            page = self.stack.currentWidget()
            if sid and hasattr(page, "focus_setting"):
                QTimer.singleShot(60, lambda: page.focus_setting(sid))
            btn = self.nav_group.button(self.page_names.index(tab))
            if btn is not None:   # abre o grupo se estiver recolhido e mostra o item na lista
                for h in self._nav_headers:
                    if btn in h.group_buttons and h.collapsed: self._toggle_group(h)
                QTimer.singleShot(0, lambda: self.nav_scroll.ensureWidgetVisible(btn))

    def go_to(self, name):
        index = self.page_names.index(name)
        self.stack.setCurrentIndex(index)
        button = self.nav_group.button(index)
        if button is not None:
            button.setChecked(True)
        else:   # página sem botão na lista (Configurações): nenhum item da lista fica marcado
            self.nav_group.setExclusive(False)
            for b in self.nav_group.buttons(): b.setChecked(False)
            self.nav_group.setExclusive(True)

    # ---- bandeja do sistema (perto do relógio)
    def setup_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        tray = QSystemTrayIcon(make_app_icon(), self); tray.setToolTip("WinOptimizer")
        menu = QMenu()
        open_action = QAction(T("Abrir WinOptimizer"), menu); open_action.triggered.connect(self.restore_from_tray)
        quit_action = QAction(T("Fechar o WinOptimizer"), menu); quit_action.triggered.connect(QApplication.quit)
        menu.addAction(open_action); menu.addSeparator(); menu.addAction(quit_action)
        self.tray_menu = menu; tray.setContextMenu(menu)
        tray.activated.connect(lambda reason: self.restore_from_tray()
                               if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick) else None)
        QApplication.instance().aboutToQuit.connect(tray.hide)
        tray.show(); self.tray = tray

    def minimize_window(self):
        if self.tray is not None and PREFS.get("tray", True) and self.pages.currentWidget() is self.panel:
            self.hide()
            self.tray.showMessage("WinOptimizer", T("O WinOptimizer continua em execução aqui."), QSystemTrayIcon.Information, 2500)
        else:
            self.showMinimized()

    def restore_from_tray(self):
        self.showNormal(); self.raise_(); self.activateWindow()

    # ---- sair da conta / recriar a janela (tema e idioma)
    def shutdown_panel(self):
        if self.panel is None:
            return
        for index in range(self.stack.count()):   # reparo em andamento é cancelado ao fechar o painel
            page = self.stack.widget(index)
            if isinstance(page, RepairPage): page.cancel(); page.wait_finished()
        dash = self.dashboard()
        if hasattr(dash, "shutdown"):
            dash.shutdown()   # pode ser chamado mais de uma vez; a ligação com aboutToQuit some junto com o painel
        if self.tray is not None:
            self.tray.hide(); self.tray.deleteLater(); self.tray = None

    def logout(self):
        if not MessageDialog.ask(self, "Sair da conta?", "Você voltará para a tela de login.", "Sair", "Cancelar"):
            return
        if not self.confirm_leave_task():
            return
        clear_remember(); self.shutdown_panel()
        panel, self.panel = self.panel, None
        if panel is not None:
            self.pages.removeWidget(panel); panel.deleteLater()
        self.stack = QStackedWidget()   # o painel antigo foi apagado junto com as páginas dele
        self.user = {}; self.show_login()

    def rebuild_ui(self, start="Configurações"):
        """Recria a janela com o tema/idioma novos, mantendo a conta conectada."""
        user = self.user; geometry = self.geometry()
        new = MainWindow(skip_login=True); new.setGeometry(geometry)
        QApplication.instance().main_window = new
        self.shutdown_panel()
        new.start_session(user, start=start); new.show()
        self.close()

    def ask_admin(self, reason="Alguns ajustes exigem administrador."):
        if MessageDialog.ask(
                self, "Permissão de administrador",
                reason + "\n\nPara continuar, o WinOptimizer precisa ser reiniciado como administrador.",
                "Reiniciar", "Agora não"):
            if request_admin(SESSION.get("name")):
                QApplication.quit()
            else:
                MessageDialog.error(self, "Não foi possível elevar", "O Windows não liberou a permissão de administrador.")

    def collect_toggles(self):
        """Estado atual de todos os botões liga/desliga das abas de opções."""
        state={}
        for index in range(self.stack.count()):
            page=self.stack.widget(index)
            if isinstance(page,SettingsPage):
                for sid,row in page.rows.items():
                    if row.toggle is not None: state[sid]=row.toggle.isChecked()
        return state

    def set_toggle(self,sid,value):
        for index in range(self.stack.count()):
            page=self.stack.widget(index)
            if isinstance(page,SettingsPage) and sid in page.rows and page.rows[sid].toggle is not None:
                page.rows[sid].toggle.setChecked(value,emit=False)
                page.remember(sid,value)

    def selected_settings(self):
        selected=[]
        for index in range(self.stack.count()):
            page=self.stack.widget(index)
            if isinstance(page,SettingsPage):
                for sid,row in page.rows.items():
                    if row.toggle is not None and row.toggle.isChecked():
                        selected.append(sid)
        # Antes de otimizar, cria um ponto de restauração (quando está como administrador)
        if selected and is_admin():
            selected.insert(0,"restore_point")
        return selected

    # ---------- Exportar / importar configurações ----------
    def _portable_toggles(self):
        """Opções liga/desliga que podem ir para um arquivo (sem as ações de uma vez só)."""
        return {sid: on for sid, on in self.collect_toggles().items() if sid not in ONE_SHOT}

    def export_setup(self):
        on = sorted(sid for sid, v in self._portable_toggles().items() if v)
        if not on:
            MessageDialog.info(self, "Nada para exportar", "Nenhuma opção está ativada nas abas. Ative o que você usa e exporte de novo.")
            return
        path, _ = QFileDialog.getSaveFileName(self, T("Exportar configurações"), "winoptimizer.config", T("Configurações (*.config)"))
        if not path:
            return
        if not path.lower().endswith(".config"):
            path += ".config"
        data = {"app": "WinOptimizer", "formato": 1, "settings": {sid: True for sid in on}}
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError as exc:
            MessageDialog.error(self, "Não foi possível salvar", friendly_error(exc)); return
        log_action(f"Configurações exportadas ({len(on)} opções)")
        MessageDialog.info(self, "Configurações exportadas", Tf("{n} opções salvas em:\n{p}", n=len(on), p=path))

    def import_setup(self):
        path, _ = QFileDialog.getOpenFileName(self, T("Importar configurações"), "", T("Configurações (*.config *.json)"))
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            wanted = data["settings"] if data.get("app") == "WinOptimizer" else None
            if not isinstance(wanted, dict):
                raise ValueError("formato")
        except (OSError, ValueError, KeyError, AttributeError):
            MessageDialog.error(self, "Arquivo inválido", "Este arquivo não é uma configuração do WinOptimizer.")
            return
        known = self._portable_toggles()
        chosen = [sid for sid, v in wanted.items() if v is True and sid in known]
        skipped = sum(1 for sid, v in wanted.items() if v is True and sid not in known)
        if not chosen:
            MessageDialog.info(self, "Nada para importar", "O arquivo não tem nenhuma opção que este programa reconheça.")
            return
        if not MessageDialog.ask(self, "Importar configurações",
                Tf("O arquivo tem {n} opções. Elas serão ativadas e aplicadas agora (um ponto de restauração é criado antes, se você for administrador).", n=len(chosen))
                + (Tf("\n{k} opções do arquivo não existem nesta versão e foram ignoradas.", k=skipped) if skipped else ""),
                "Importar e aplicar", "Cancelar"):
            return
        for sid in chosen:
            self.set_toggle(sid, True)
        log_action(f"Configurações importadas ({len(chosen)} opções)")
        self.optimize_selected()

    def optimize_selected(self):
        selected = self.selected_settings()
        if not selected:
            MessageDialog.info(self, "Nada para otimizar", "Nenhuma otimização está ativada nas páginas.")
            return

        if any(sid in ADMIN_SETTINGS for sid in selected) and not is_admin():
            self.ask_admin("Algumas opções ativadas (como ponto de restauração, logs e políticas) exigem administrador.")
            return

        warnings = [DESTRUCTIVE[sid] for sid in selected if sid in DESTRUCTIVE]
        confirmation = ConfirmOptimizationDialog(warnings, self)
        if confirmation.exec() != QDialog.Accepted:
            return

        dashboard = self.dashboard()
        if hasattr(dashboard, "optimize_btn"):
            dashboard.optimize_btn.setEnabled(False)
        self.optimization_dialog = OptimizationDialog(self)
        self.optimization_dialog.show()
        self.optimization_thread = QThread(self)
        self.optimization_worker = OptimizationWorker(selected)
        self.optimization_worker.moveToThread(self.optimization_thread)
        self.optimization_thread.started.connect(self.optimization_worker.run)
        self.optimization_worker.progress.connect(self.optimization_dialog.update_progress)
        self.optimization_worker.finished.connect(self.on_optimization_finished)
        self.optimization_thread.finished.connect(self.optimization_worker.deleteLater)
        self.optimization_thread.finished.connect(self.optimization_thread.deleteLater)
        self.optimization_thread.start()

    @Slot(object)
    def on_optimization_finished(self, results):
        self.optimization_dialog.show_results(results)
        dashboard = self.dashboard()
        if hasattr(dashboard, "optimize_btn"):
            dashboard.optimize_btn.setEnabled(True)
        self.optimization_thread.quit()

    def restore_settings(self):
        """Desfazer tudo: devolve ao Windows os valores originais de tudo que o programa alterou."""
        if getattr(self, "_restoring", False):
            return
        info = describe_restore()
        if info["total"] == 0:
            MessageDialog.info(self, "Desfazer tudo", T("Não há nada para desfazer. O WinOptimizer ainda não alterou nada neste computador."))
            return
        if not is_admin():
            self.ask_admin("A restauração pode exigir privilégios administrativos.")
            return
        lines = []
        if info["registry"]: lines.append(Tf("{n} ajuste(s) do Windows", n=info["registry"]))
        if info["power"]: lines.append(T("Plano de energia original"))
        if info["defrag"]: lines.append(T("Desfragmentação agendada"))
        if info["dns"]: lines.append("DNS")
        if info["fso"]: lines.append(Tf("Tela cheia otimizada de {n} jogo(s)", n=info["fso"]))
        if info["xbox"]: lines.append(T("Serviços do Xbox"))
        text = T("Isto devolve ao Windows os valores originais de:") + "\n" + "\n".join("• " + l for l in lines) \
            + "\n\n" + T("Apps removidos e arquivos já limpos não voltam.") \
            + "\n\n" + T("Atenção: será necessário reiniciar o computador para algumas configurações voltarem ao normal.")
        if not MessageDialog.ask(self, "Desfazer tudo", text, "Desfazer", "Cancelar"):
            return
        self._restoring = True
        def done(errors):
            self._restoring = False
            if errors:
                log_action("Desfazer tudo: parcial — " + "; ".join(errors)[:200], False)
                MessageDialog.warn(self, "Restauração parcial", "\n".join(errors))
            else:
                clear_toggles()
                for index in range(self.stack.count()):
                    page = self.stack.widget(index)
                    if isinstance(page, SettingsPage): page.reset_toggles()
                log_action("Desfazer tudo: concluído")
                MessageDialog.info(self, "Restauração concluída", "Configurações anteriores restauradas. Reinicie o computador para que todas voltem ao normal: algumas mudanças (animações, menus, mouse, rede) só valem depois de reiniciar.")
            for index in range(self.stack.count()):
                page = self.stack.widget(index)
                if hasattr(page, "refresh_restore"): page.refresh_restore()
        def failed(message):
            self._restoring = False
            log_action(f"Desfazer tudo: falhou ({message})", False)
            MessageDialog.error(self, "Erro ao restaurar", message)
        run_async(self, restore_all, done, failed, critical=True)
