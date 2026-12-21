"""Etiquetas de impacto de cada opção: o cliente vê, antes de mexer, o que esperar."""

IMPACTS = {
    "safe": ("Seguro", "Não muda nada permanente: abre uma ferramenta do Windows, mede algo ou limpa só arquivos que o Windows recria.", "#6ee7a8"),
    "reversible": ("Reversível", "Dá para voltar atrás: desligue a opção ou use \"Desfazer tudo\" em Configurações.", "#7cb2ff"),
    "restart": ("Reiniciar o Computador", "O computador precisa ser reiniciado para a mudança valer.", "#f0c674"),
    "final": ("Não volta", "Não dá para desfazer: o que for apagado ou removido não retorna.", "#ff5a7a"),
}

_FINAL = {"logs", "recycle", "wu_cache", "crash_files", "dism_cleanup", "onedrive_uninstall", "teams_remove"}
_RESTART = {"menu_delay", "menu_delay_all", "net_reset", "xbox_recording", "gpu_priority", "wu_disable", "telemetry"}


def impact_for(setting_id, is_action):
    """Chave do impacto de uma opção (veja IMPACTS)."""
    if setting_id in _FINAL:
        return "final"
    if setting_id in _RESTART:
        return "restart"
    return "safe" if is_action else "reversible"
