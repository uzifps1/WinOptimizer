"""Páginas do painel, uma por arquivo. Os nomes abaixo continuam importáveis de `winoptimizer.pages`."""
from .base import SettingRow
from .dashboard import Dashboard
from .fullscreen import FullscreenCard
from .apps import AppsPage
from .repair import RepairPage
from .settings import SettingsPage
from .diagnostics import DiagnosticsPage
from .history import HistoryPage
from .restore import RestorePage
from .appsettings import AppSettingsPage

__all__ = ["SettingRow", "Dashboard", "FullscreenCard", "AppsPage", "RepairPage", "SettingsPage",
           "DiagnosticsPage", "HistoryPage", "RestorePage", "AppSettingsPage"]
