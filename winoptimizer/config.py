"""Constantes e dados fixos (cores, caminhos, listas de opções, avisos)."""

import os
import re
import sys
import winreg
from pathlib import Path


# ---------------------------------------------------------------------------
# CONFIGURAÇÃO
# ---------------------------------------------------------------------------
BG = "#050507"


CARD = "#0d0d13"


CARD_BORDER = "#1c1730"


LINE = "#1a1726"


PURPLE = "#9b22d6"


BLUE = "#5a22ff"


TEXT = "#f2f2f5"


MUTED = "#8a8a99"


OFF_A = "#c6c6c6"


OFF_B = "#b2b2b2"


KNOB = "#e2e2e2"


UI_FONT = "Segoe UI"


FONT = {"gothic": UI_FONT}   # fonte de títulos (main troca se achar uma fonte gótica instalada)


APP_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "WinOptimizer"


USERS_FILE = APP_DIR / "users.json"


RESTORE_FILE = APP_DIR / "restore.json"


LOG_FILE = APP_DIR / "optimizer.log"


SECRET_FILE = APP_DIR / "integrity.bin"


RELOGIN_FILE = APP_DIR / "relogin.json"


TOGGLES_FILE = APP_DIR / "toggles.json"


PREFS_FILE = APP_DIR / "prefs.json"


REMEMBER_FILE = APP_DIR / "remember.json"


REMEMBER_TTL = 7 * 24 * 3600   # "manter conectado" vale por 7 dias


PREFS = {"theme": "dark", "lang": "pt", "accent": "roxo", "skin": "none", "tray": True, "onboarded": [], "nav_fechados": []}


# A conta só entra no computador onde foi criada: bate pelo menos este número de itens entre
# processador, placa-mãe e placa de vídeo (3 = exigir todos; 2 = tolera trocar um deles).
HW_MATCH_MIN = 2



RELOGIN_TTL = 120      # segundos de validade do relogin automático ao reiniciar como administrador


MAX_ACCOUNTS = 3


MAX_FAILS = 5          # tentativas erradas seguidas antes de bloquear


LOCK_SECONDS = 300     # duração do bloqueio (5 minutos)


MIN_PASSWORD = 6       # tamanho mínimo da senha em contas novas


USERNAME_RE = re.compile(r"^[\w .\-]{3,32}$")


IS_WINDOWS = sys.platform == "win32"


# Sessão atual (preenchida só depois de um login verificado)
SESSION = {"name": None, "role": None}


# Pastas/arquivos do sistema usados com caminho absoluto (evita executar
# um programa "falso" que esteja na pasta atual ou no PATH).
SYS32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"


POWERSHELL_EXE = SYS32 / "WindowsPowerShell" / "v1.0" / "powershell.exe"


# Opções que precisam de administrador
ADMIN_SETTINGS = {"menu_delay_all", "restore_point", "logs", "dns", "telemetry", "activity", "hibernate",
                  "wu_disable", "onedrive_disable", "onedrive_uninstall", "defrag",
                  "wu_cache", "crash_files", "dism_cleanup", "dns_cloudflare", "dns_google",
                  "net_reset", "delivery_opt", "widgets", "edge_boost",
                  "teams_remove", "xbox_recording", "xbox_services", "gpu_priority"}


# Opções que só "fazem uma ação" (desmarcar não desfaz nada)
ONE_SHOT = {"restore_point", "cache", "temp", "logs", "recycle", "dns", "browser_cache", "wu_cache", "crash_files"}


# Limpezas de um clique: viram botão "Limpar" e, ao terminar, mostram um aviso na tela
CLEAN_ACTIONS = {"cache", "temp", "logs", "recycle", "dns", "browser_cache", "wu_cache", "crash_files"}


# Opções destrutivas / delicadas: pedem confirmação
DESTRUCTIVE = {
    "recycle": "A Lixeira será esvaziada permanentemente.",
    "logs": "Todos os logs do Visualizador de Eventos serão apagados (irreversível).",
    "wu_disable": "Desativar o Windows Update pode pausar as atualizações do Windows, "
                  "incluindo correções de segurança. Você pode reativá-lo a qualquer momento.",
    "onedrive_uninstall": "O OneDrive será desinstalado deste computador. Arquivos que estiverem "
                          "apenas na nuvem (somente online) continuarão disponíveis apenas pelo site do OneDrive.",
    "browser_cache": "O cache do Chrome, Edge e Firefox será apagado. Senhas e histórico não são removidos.",
    "wu_cache": "O cache de download do Windows Update será apagado e o serviço reiniciado. "
                "Atualizações pendentes serão baixadas de novo.",
    "crash_files": "Os despejos de memória e relatórios de falhas do Windows serão apagados (servem só para diagnóstico).",
    "dism_cleanup": "A limpeza de componentes pode levar vários minutos. Não desligue o computador durante o processo.",
    "net_reset": "As configurações de rede (Winsock e TCP/IP) serão reiniciadas. É preciso reiniciar o computador depois.",
    "teams_remove": "O Microsoft Teams será desinstalado deste computador. Para usá-lo de novo será preciso "
                    "reinstalar pelo site da Microsoft ou pela Microsoft Store.",
    "xbox_services": "Os serviços de login e de jogos salvos do Xbox serão desativados. Quem usa Xbox Cloud Gaming, "
                     "Game Pass ou jogos da Microsoft Store pode perder o login e os salvamentos na nuvem.",
}


POWER_PLANS = ("power_high", "power_balanced", "power_saver")
DNS_CHOICES = ("dns_cloudflare", "dns_google")
# Grupos em que só uma opção pode ficar ligada ao mesmo tempo
EXCLUSIVE_GROUPS = (POWER_PLANS, DNS_CHOICES)


def exclusive_group(sid):
    """Retorna o grupo exclusivo da opção (ou None)."""
    for group in EXCLUSIVE_GROUPS:
        if sid in group:
            return group
    return None


# Opções que são um botão único (sem liga/desliga). "Ir" = abre uma janela do Windows.
ACTIONS = {
    "restore_point": "Criar agora",
    "open_restore": "Ir", "disk_cleanup": "Ir",
    "mouse_precision": "Ir", "mouse_pointer": "Ir", "mouse_panel": "Ir",
    "startup": "Ir", "services": "Ir", "graphics_settings": "Ir",
    "driver_nvidia": "Ir", "driver_amd": "Ir",
    "wu_check": "Ir", "notif_settings": "Ir",
    "onedrive_uninstall": "Desinstalar",
    "scan_cleanup": "Calcular", "dism_cleanup": "Executar", "net_reset": "Executar",
    "teams_remove": "Remover",
    **{sid: "Limpar" for sid in sorted(CLEAN_ACTIONS)},
}


OPEN_ACTIONS = {sid for sid, label in ACTIONS.items() if label == "Ir"}


# Avisos exibidos em texto, logo abaixo da descrição da opção
WARNINGS = {
    "defrag": "Aviso: desfragmente o disco apenas se ainda usar HD em vez de SSD ou NVMe. "
              "Quem usa HD não deve desativar a desfragmentação.",
    "wu_disable": "Aviso: desativar o Windows Update pode pausar as atualizações do Windows.",
}


# Ícone "i" (informação) antes do botão: título e texto do aviso
INFO = {
    "gamemode": (
        "Sobre a gravação de jogos",
        "Esta opção ativa o Modo Jogo e desativa a gravação em segundo plano da Xbox Game Bar, "
        "o que pode melhorar o desempenho durante os jogos.\n\n"
        "Atenção: quem utiliza a Xbox Game Bar para gravar a tela ou salvar os últimos momentos "
        "de uma partida deve ter cuidado, pois, ao desligar esse recurso, a gravação pode deixar "
        "de funcionar. Caso você precise gravar, mantenha esta opção desativada ou utilize "
        "\"Restaurar alterações\" para devolver a configuração original."),
}


INFO.update({
    "dism_cleanup": (
        "O que esta limpeza apaga",
        "Quando o Windows se atualiza, ele guarda uma cópia das versões antigas dos componentes do sistema "
        "(a pasta WinSxS). Essas cópias servem para desinstalar uma atualização ou reparar o Windows. "
        "Com o tempo elas podem ocupar vários gigabytes.\n\n"
        "Esta opção NÃO apaga a pasta WinSxS: ela apaga só as versões antigas que já foram substituídas, "
        "usando a limpeza oficial da Microsoft. Os componentes em uso não são mexidos, "
        "o Windows continua funcionando normalmente e você ganha espaço no disco.\n\n"
        "A Restauração do Sistema não é afetada: os pontos de restauração ficam guardados em outro lugar "
        "e continuam funcionando.\n\n"
        "Atenção: depois da limpeza não dá para desinstalar as atualizações que já estavam instaladas "
        "nem voltar a esses componentes antigos, e isso não pode ser desfeito. Pode levar alguns minutos "
        "e precisa de administrador. Se o PC estiver com problemas, rode antes \"Reparar o Windows\"."),
    "graphics_settings": (
        "Como usar os Elementos gráficos",
        "Abre a página \"Elementos gráficos\" do Windows. Ali você clica em \"Adicionar um aplicativo\" "
        "(ou \"Procurar\"), escolhe o arquivo .exe do seu jogo e depois em \"Opções\" para marcar "
        "\"Alto desempenho\".\n\n"
        "Assim o Windows passa a usar a sua placa de vídeo mais potente nesse jogo. É especialmente útil "
        "em notebooks e PCs com vídeo integrado mais uma placa dedicada, onde o jogo às vezes roda na "
        "placa errada."),
    "fullscreen_opt": (
        "Sobre as otimizações de tela cheia",
        "O Windows aplica as \"otimizações de tela cheia\" a jogos em tela cheia: ele troca o modo "
        "exclusivo por uma janela sem borda para facilitar alt+tab e a Game Bar. Em alguns jogos isso "
        "causa quedas de FPS, travadas ou atraso nos comandos.\n\n"
        "Ao adicionar um jogo aqui, o programa marca na compatibilidade dele \"Desativar otimizações de "
        "tela cheia\", o mesmo que você faria em Propriedades > Compatibilidade. Só esse jogo é "
        "afetado, e você pode reativar a qualquer momento."),
    "gpu_priority": (
        "Sobre priorizar a GPU nos jogos",
        "Ajusta o perfil de jogos do Windows para dar prioridade alta (GPU e processador) ao que está "
        "rodando como jogo. Pode ajudar a deixar os FPS mais estáveis quando há outros programas "
        "abertos.\n\n"
        "O ganho costuma ser pequeno e depende do PC. Para forçar um jogo a usar a placa de vídeo "
        "dedicada, use também \"Elementos gráficos do Windows\" logo acima. Ao desativar, os valores "
        "voltam ao padrão. Pode ser preciso reiniciar o jogo (ou o PC) para valer."),
    "dns_cloudflare": (
        "O que muda: DNS da Cloudflare",
        "Troca o servidor DNS das suas conexões de internet ativas para 1.1.1.1 e 1.0.0.1.\n\n"
        "O DNS é quem \"traduz\" o endereço de um site (como google.com) para o endereço real dele. "
        "Em muitas conexões, um DNS rápido faz as páginas começarem a carregar um pouco mais cedo. "
        "Não aumenta a velocidade de download.\n\n"
        "Ao desativar, o computador volta a usar o DNS automático do seu provedor."),
    "dns_google": (
        "O que muda: DNS do Google",
        "Troca o servidor DNS das suas conexões de internet ativas para 8.8.8.8 e 8.8.4.4.\n\n"
        "O DNS é quem \"traduz\" o endereço de um site (como google.com) para o endereço real dele. "
        "Em muitas conexões, um DNS rápido faz as páginas começarem a carregar um pouco mais cedo. "
        "Não aumenta a velocidade de download.\n\n"
        "Ao desativar, o computador volta a usar o DNS automático do seu provedor."),
    "net_reset": (
        "O que muda: reiniciar a rede",
        "Reinicia o Winsock e o TCP/IP do Windows e limpa o cache DNS. É a solução clássica para "
        "quedas de internet, páginas que não abrem e erros de conexão sem causa clara.\n\n"
        "Atenção: configurações de rede personalizadas, como IP fixo, podem voltar ao padrão, e é "
        "preciso reiniciar o computador para concluir."),
    "delivery_opt": (
        "O que muda: compartilhamento de atualizações",
        "Por padrão, o Windows pode usar a sua internet para enviar partes de atualizações para outros "
        "computadores (a chamada Otimização de Entrega).\n\n"
        "Ao ativar esta opção, o seu PC só baixa as atualizações da Microsoft e para de enviá-las a "
        "outros PCs. Isso economiza internet e evita lentidão em jogos online. As atualizações do "
        "Windows continuam funcionando normalmente."),
    "hibernate": (
        "Sobre a hibernação",
        "A hibernação salva tudo o que está aberto em um arquivo (hiberfil.sys) para o computador "
        "poder desligar por completo e voltar exatamente de onde parou. Esse arquivo costuma ocupar "
        "de 40% a 75% da memória RAM do PC: em um computador com 16 GB de RAM, por exemplo, ele "
        "passa de 5 GB, e em outros casos pode ocupar ainda mais.\n\n"
        "Ao desativar a hibernação, esse arquivo é apagado e esse espaço no disco é liberado.\n\n"
        "Atenção: sem a hibernação, a opção \"Hibernar\" some do menu de desligar e a Inicialização "
        "Rápida do Windows também deixa de funcionar (o computador pode demorar um pouco mais para "
        "ligar). Em notebooks, quem costuma hibernar para economizar bateria deve manter ligada."),
    "teams_remove": (
        "Sobre a remoção do Microsoft Teams",
        "Esta opção encerra e desinstala o Microsoft Teams (a versão nova, a versão clássica e o "
        "aplicativo de Chat que vem junto com o Windows 11).\n\n"
        "Se você usa o Teams para reuniões, trabalho ou estudos, não remova. Se nunca usa, a remoção "
        "libera espaço e evita que ele inicie e rode em segundo plano.\n\n"
        "A remoção não pode ser desfeita pelo WinOptimizer: para voltar a usar, é preciso reinstalar "
        "pelo site da Microsoft ou pela Microsoft Store."),
    "web_search": (
        "O que muda: sugestões da web na pesquisa",
        "Ao ativar, a pesquisa da barra de tarefas mostra só resultados do seu computador (apps, "
        "arquivos e configurações). Deixam de aparecer sugestões da internet, resultados do Bing e "
        "listas de \"tendências de pesquisas\"."),
    "search_highlights": (
        "O que muda: destaques da pesquisa",
        "Os \"destaques da pesquisa\" são aquelas ilustrações, datas comemorativas, notícias e "
        "curiosidades que aparecem ao clicar na barra de pesquisa, como \"jogos para você\".\n\n"
        "Ao ativar, esse conteúdo deixa de ser exibido e deixa de ser carregado da internet toda vez "
        "que a pesquisa abre, o que a deixa mais leve."),
    "search_history": (
        "O que muda: histórico de pesquisa",
        "Ao ativar, o Windows deixa de guardar neste computador o histórico do que você pesquisa na "
        "barra de tarefas, e as pesquisas recentes param de aparecer na lista.\n\n"
        "O histórico do navegador (como o do Edge) é separado e não é apagado por esta opção."),
    "search_cloud": (
        "O que muda: pesquisa em contas na nuvem",
        "Ao ativar, a pesquisa do Windows deixa de procurar conteúdo ligado à sua conta Microsoft ou "
        "de trabalho/escola (como e-mails e arquivos online). Ela passa a buscar só no seu PC."),
    "search_icon": (
        "O que muda: pesquisa só com ícone",
        "Troca a caixa de pesquisa larga da barra de tarefas por um ícone de lupa simples. A pesquisa "
        "continua funcionando do mesmo jeito (clique na lupa ou use a tecla Windows e digite). "
        "Ao desativar, a caixa de pesquisa volta ao normal."),
    "start_recent": (
        "O que muda: arquivos recentes no Iniciar",
        "Ao ativar, o menu Iniciar deixa de guardar e mostrar os arquivos e documentos abertos "
        "recentemente na área de \"Recomendado\"."),
    "start_most_used": (
        "O que muda: apps mais usados no Iniciar",
        "Ao ativar, o menu Iniciar deixa de acompanhar e mostrar os aplicativos que você mais usa."),
    "start_recs": (
        "O que muda: recomendações do Iniciar",
        "Ao ativar, o menu Iniciar deixa de mostrar dicas, atalhos, promoções e sugestões de aplicativos "
        "novos na área de \"Recomendado\". As alterações do Iniciar podem exigir sair e entrar de novo "
        "no Windows (ou reiniciar o Explorador de Arquivos)."),
    "xbox_gamebar": (
        "Sobre a Xbox Game Bar",
        "Impede que a Xbox Game Bar abra pelo botão do controle e que o painel de boas-vindas dela "
        "apareça. Quem usa o botão Xbox do controle para abrir a Game Bar deve manter desativado."),
    "xbox_recording": (
        "Sobre o gravador do Xbox",
        "Desliga a gravação e a transmissão de jogos do Windows (Game DVR): o recurso \"gravar os "
        "últimos momentos\" e as capturas de tela e vídeo da Game Bar deixam de funcionar. "
        "Se você grava seus jogos, mantenha desativado."),
    "xbox_services": (
        "Sobre os serviços do Xbox",
        "Desativa os serviços que fazem login na conta Xbox, salvam jogos na nuvem e conectam "
        "acessórios e a rede Xbox. Quem usa Xbox Cloud Gaming, Game Pass ou jogos da Microsoft Store "
        "pode perder o login e os salvamentos na nuvem. Só desative se você não usa nenhum recurso Xbox. "
        "Ao desligar a opção, os serviços voltam ao estado anterior."),
})


# Ícone "i" ao lado do título da página (explica a aba inteira): título e texto
PAGE_INFO = {
    "Proteção": (
        "Por que criar um ponto de restauração",
        "O ponto de restauração é uma \"foto\" das configurações do Windows naquele momento. Se você "
        "fizer alterações com o WinOptimizer (ou qualquer outro programa) e não gostar do resultado, "
        "ou se algo passar a funcionar de forma estranha, é possível voltar o sistema exatamente a "
        "como estava antes.\n\n"
        "Por isso, crie um ponto de restauração antes de mexer no sistema. Ele não apaga seus "
        "arquivos pessoais e é a forma mais segura de desfazer alterações maiores. "
        "Para voltar a um ponto, use \"Abrir Restauração do Sistema\" nesta aba."),
    "Energia": (
        "Entenda os planos de energia",
        "Alto desempenho: mantém o processador pronto para trabalhar o tempo todo. Dá mais "
        "desempenho em jogos e programas pesados, mas gasta mais energia e, em notebooks, "
        "descarrega a bateria mais rápido e esquenta mais.\n\n"
        "Equilibrado: o padrão do Windows. Ajusta o desempenho conforme a necessidade e é a "
        "melhor escolha para o dia a dia.\n\n"
        "Economia de energia: reduz a velocidade do processador e da tela para gastar menos. "
        "Ideal para prolongar a bateria, mas deixa o computador mais lento.\n\n"
        "Só um plano pode ficar ativo por vez."),
    "Xbox": (
        "Antes de desativar os recursos do Xbox",
        "Desativar recursos do Xbox pode causar efeitos como:\n\n"
        "• Parar o gravador do Xbox: ele deixa de gravar e de salvar os últimos momentos da partida.\n"
        "• Perder o atalho da Xbox Game Bar pelo botão do controle.\n"
        "• Perder o login na conta Xbox e os salvamentos de jogos na nuvem.\n\n"
        "Quem usa o Xbox Cloud Gaming, o Game Pass ou jogos da Microsoft Store não deve desativar "
        "esses recursos. Quem não usa nenhuma função do Xbox pode desativar sem problemas, e tudo "
        "pode ser religado depois."),
}


# Apps pré-instalados que podem ser removidos (nome do pacote, nome exibido, descrição).
# Fica de fora tudo que o Windows precisa (Microsoft Store, Calculadora, Fotos, Terminal, Edge...).
APPX_APPS = [
    ("Clipchamp.Clipchamp", "Clipchamp", "Editor de vídeo da Microsoft"),
    ("Microsoft.BingNews", "Notícias", "Aplicativo de notícias do Bing"),
    ("Microsoft.BingWeather", "Clima", "Aplicativo de previsão do tempo"),
    ("Microsoft.GetHelp", "Obter Ajuda", "Suporte e ajuda da Microsoft"),
    ("Microsoft.Getstarted", "Dicas", "Dicas e introdução ao Windows"),
    ("Microsoft.MicrosoftOfficeHub", "Office (hub)", "Atalho para o Microsoft 365"),
    ("Microsoft.MicrosoftSolitaireCollection", "Microsoft Solitaire Collection", "Jogos de paciência"),
    ("Microsoft.MixedReality.Portal", "Portal de Realidade Misturada", "Realidade virtual do Windows"),
    ("Microsoft.People", "Pessoas", "Lista de contatos"),
    ("Microsoft.PowerAutomateDesktop", "Power Automate", "Automação de tarefas"),
    ("Microsoft.SkypeApp", "Skype", "Chamadas de voz e vídeo"),
    ("Microsoft.Todos", "Microsoft To Do", "Lista de tarefas"),
    ("Microsoft.WindowsFeedbackHub", "Central de Comentários", "Envio de comentários à Microsoft"),
    ("Microsoft.WindowsMaps", "Mapas", "Mapas do Windows"),
    ("Microsoft.YourPhone", "Vínculo com o Celular", "Conecta o PC ao celular"),
    ("Microsoft.ZuneMusic", "Media Player / Groove Música", "Player de música da Microsoft"),
    ("Microsoft.ZuneVideo", "Filmes e TV", "Player de vídeo da Microsoft"),
    ("Microsoft.windowscommunicationsapps", "Email e Calendário", "Aplicativos de e-mail e calendário"),
    ("Microsoft.549981C3F5F10", "Cortana", "Assistente de voz antigo"),
    ("Microsoft.Microsoft3DViewer", "Visualizador 3D", "Abre modelos 3D"),
    ("Microsoft.Print3D", "Print 3D", "Impressão 3D"),
    ("Microsoft.OneConnect", "Planos Móveis", "Planos de celular"),
    ("SpotifyAB.SpotifyMusic", "Spotify (pré-instalado)", "Atalho do Spotify que vem com alguns PCs"),
    ("Disney.37853FC22B2CE", "Disney+ (pré-instalado)", "Atalho do Disney+ que vem com alguns PCs"),
    ("king.com.CandyCrush*", "Candy Crush", "Jogos que vêm instalados em alguns PCs"),
]


# Reparo do Windows: id -> (título, descrição, botão, comando, texto enviado ao programa, precisa confirmar)
def _repair_tasks():
    drive = os.environ.get("SystemDrive", "C:")
    if not re.fullmatch(r"[A-Za-z]:", drive):
        drive = "C:"
    return {
        "sfc": ("Verificar arquivos do sistema",
                "Procura arquivos do Windows corrompidos e repara automaticamente (sfc /scannow). Leva de 5 a 20 minutos.",
                "Verificar", [str(SYS32 / "sfc.exe"), "/scannow"], None, False),
        "dism_scan": ("Verificar a imagem do Windows",
                      "Confere se a imagem do Windows tem problemas, sem alterar nada (DISM /ScanHealth).",
                      "Verificar", [str(SYS32 / "Dism.exe"), "/Online", "/Cleanup-Image", "/ScanHealth"], None, False),
        "dism_restore": ("Reparar a imagem do Windows",
                         "Repara a imagem do Windows (DISM /RestoreHealth). Precisa de internet e pode levar mais de 20 minutos.",
                         "Reparar", [str(SYS32 / "Dism.exe"), "/Online", "/Cleanup-Image", "/RestoreHealth"], None, False),
        "chkdsk_scan": ("Verificar o disco",
                        f"Procura erros no disco {drive} sem alterar nada (chkdsk, somente leitura).",
                        "Verificar", [str(SYS32 / "chkdsk.exe"), drive], None, False),
        "chkdsk_fix": ("Reparar o disco",
                       f"Agenda o reparo do disco {drive} (chkdsk /f) para a próxima vez que o computador for reiniciado.",
                       "Agendar", [str(SYS32 / "chkdsk.exe"), drive, "/f"], "Y\n", True),
    }


REPAIR_TASKS = _repair_tasks()


# Únicos endereços que o programa abre no navegador
OFFICIAL_URLS = {
    "driver_nvidia": "https://www.nvidia.com/Download/index.aspx",
    "driver_amd": "https://www.amd.com/en/support",
}


# Únicos valores do registro que o programa altera ou restaura (HKCU/HKLM)
_CDM = r"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"


REG_ALLOWLIST = {(r, s.lower(), n.lower()) for r, s, n in [
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", "VisualFXSetting"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency"),
    ("HKCU", r"Control Panel\Desktop", "UserPreferencesMask"),
    ("HKCU", r"Control Panel\Desktop", "MenuShowDelay"),
    # opção removida na v0.64; fica só para "Desfazer alterações" devolver o valor de quem já usou
    ("HKLM", r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\SoftwareProtectionPlatform\Activation", "Manual"),
    ("HKCU", r"Control Panel\Desktop\WindowMetrics", "MinAnimate"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarAnimations"),
    ("HKCU", r"Control Panel\Mouse", "MouseSpeed"),
    ("HKCU", r"Control Panel\Mouse", "MouseThreshold1"),
    ("HKCU", r"Control Panel\Mouse", "MouseThreshold2"),
    ("HKCU", r"Control Panel\Mouse", "MouseSensitivity"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications", "GlobalUserDisabled"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Search", "BackgroundAppGlobalToggle"),
    ("HKCU", r"Software\Microsoft\GameBar", "AutoGameModeEnabled"),
    ("HKCU", r"System\GameConfigStore", "GameDVR_Enabled"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled"),
    ("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\DataCollection", "AllowTelemetry"),
    ("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\System", "PublishUserActivities"),
    ("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\System", "UploadUserActivities"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\AdvertisingInfo", "Enabled"),
    ("HKCU", _CDM, "SubscribedContent-338389Enabled"),
    ("HKCU", _CDM, "SubscribedContent-338388Enabled"),
    ("HKCU", _CDM, "SubscribedContent-310093Enabled"),
    ("HKCU", _CDM, "SystemPaneSuggestionsEnabled"),
    ("HKCU", _CDM, "SoftLandingEnabled"),
    ("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU", "NoAutoUpdate"),
    ("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\OneDrive", "DisableFileSyncNGSC"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\PushNotifications", "ToastEnabled"),
    ("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\DeliveryOptimization", "DODownloadMode"),
    ("HKLM", r"SOFTWARE\Policies\Microsoft\Dsh", "AllowNewsAndInterests"),
    ("HKCU", r"Software\Policies\Microsoft\Windows\Explorer", "DisableSearchBoxSuggestions"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Search", "BingSearchEnabled"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Search", "SearchboxTaskbarMode"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\SearchSettings", "IsDynamicSearchBoxEnabled"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\SearchSettings", "IsDeviceSearchHistoryEnabled"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\SearchSettings", "IsAADCloudSearchEnabled"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\SearchSettings", "IsMSACloudSearchEnabled"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "Start_TrackDocs"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "Start_TrackProgs"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "Start_IrisRecommendations"),
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "Start_AccountNotifications"),
    ("HKCU", r"Software\Microsoft\GameBar", "UseNexusForGameBarEnabled"),
    ("HKCU", r"Software\Microsoft\GameBar", "ShowStartupPanel"),
    ("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\GameDVR", "AllowGameDVR"),
    ("HKLM", r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games", "GPU Priority"),
    ("HKLM", r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games", "Priority"),
    ("HKLM", r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games", "Scheduling Category"),
    ("HKLM", r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games", "SFIO Priority"),
    ("HKLM", r"SOFTWARE\Policies\Microsoft\Edge", "StartupBoostEnabled"),
    ("HKLM", r"SOFTWARE\Policies\Microsoft\Edge", "BackgroundModeEnabled"),
]}


GUID_RE = r"[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}"


HKCU = winreg.HKEY_CURRENT_USER


HKLM = winreg.HKEY_LOCAL_MACHINE


# Identificador, título, descrição, estado inicial
SETTING_GROUPS = [
    ("Proteção","Crie um ponto de restauração antes de mexer no sistema",[
        ("restore_point","Criar ponto de restauração","Salva o estado atual do Windows agora (requer administrador).",False),
        ("open_restore","Abrir Restauração do Sistema","Abre o assistente do Windows para voltar a um ponto anterior",False),
    ]),
    ("Limpeza","Remova arquivos que ocupam espaço à toa",[
        ("cache","Cache do usuário","Remove caches temporários, miniaturas e relatórios de erro antigos",False),
        ("temp","Arquivos temporários","Remove arquivos temporários com mais de 2 dias",True),
        ("logs","Logs de eventos","Apaga todos os logs do Visualizador de Eventos (irreversível, requer administrador)",False),
        ("recycle","Lixeira","Esvazia a Lixeira (ação irreversível)",False),
        ("dns","Cache DNS","Limpa o cache de resolução de nomes da internet (requer administrador)",False),
        ("disk_cleanup","Limpeza de disco","Abre a ferramenta de Limpeza de Disco do Windows para a unidade do sistema",False),
        ("scan_cleanup","Calcular espaço a liberar","Mede quanto cada limpeza vai liberar, sem apagar nada",False),
        ("browser_cache","Cache dos navegadores","Chrome, Edge e Firefox: só o cache; senhas e histórico ficam",False),
        ("wu_cache","Cache do Windows Update","Apaga os arquivos já baixados de atualizações (requer administrador)",False),
        ("crash_files","Relatórios de falhas","Apaga despejos de memória e relatórios de erro (requer administrador)",False),
        ("dism_cleanup","Limpeza de componentes do Windows","Remove versões antigas de componentes (DISM); pode demorar alguns minutos (requer administrador)",False),
    ]),
    ("Visual","Deixe o Windows mais leve e rápido de usar",[
        ("visual","Efeitos visuais","Prioriza desempenho em vez de animações e sombras",False),
        ("transparency","Transparência","Desativa os efeitos de transparência do Windows",False),
        ("animations","Animações","Desativa animações de janelas, menus, barra de tarefas e rolagem",False),
        ("menu_delay","Menus instantâneos","Remove o atraso para abrir menus",False),
        ("menu_delay_all","Menus e pastas instantâneos (todas as chaves)","Zera o MenuShowDelay em todas as chaves do Windows (menus e propriedades de pastas). Requer administrador",False),
    ]),
    ("Mouse","Ajustes de precisão e ponteiro do mouse",[
        ("mouse_precision","Ajuste de precisão do ponteiro","Abre as propriedades do mouse na aba Opções do ponteiro (precisão e velocidade)",False),
        ("mouse_pointer","Ponteiro","Abre as propriedades do mouse na aba Ponteiros (aparência e tamanho)",False),
        ("mouse_panel","Abrir propriedades do mouse","Abre o painel do mouse do Windows para ajustes manuais",False),
    ]),
    ("Desempenho","Ajustes de desempenho do Windows",[
        ("startup","Programas na inicialização","Abre as opções nativas do Windows para gerenciar a inicialização",False),
        ("services","Serviços do Windows","Abre o console de serviços; nenhum serviço é desativado automaticamente",False),
        ("background","Aplicativos em segundo plano","Impede que apps rodem em segundo plano sem você abrir",False),
        ("gamemode","Modo Jogo","Liga o Modo Jogo e desativa a gravação em segundo plano da Xbox Game Bar",False),
        ("graphics_settings","Elementos gráficos do Windows","Abre as configurações gráficas para adicionar o seu jogo e escolher a placa de vídeo dele",False),
        ("gpu_priority","Priorizar a GPU nos jogos","Dá mais prioridade de processamento e de GPU aos jogos (requer administrador)",False),
        ("defrag","Desativar desfragmentação do disco","Desativa a desfragmentação automática agendada do Windows (requer administrador)",False),
    ]),
    ("Energia","Escolha o plano de energia do computador",[
        ("power_high","Alto desempenho","Prioriza desempenho e pode aumentar o consumo",False),
        ("power_balanced","Equilibrado","Equilíbrio entre desempenho e consumo",True),
        ("power_saver","Economia de energia","Reduz consumo de energia",False),
        ("hibernate","Desativar hibernação","Liberar espaço em disco",False),
    ]),
    ("Privacidade","Controle algumas configurações de privacidade",[
        ("telemetry","Telemetria","Configura a política de dados de diagnóstico (requer administrador)",False),
        ("activity","Histórico de atividades","Configura a política de histórico de atividades (requer administrador)",False),
        ("ads","Anúncios personalizados","Desativa o identificador de publicidade",True),
        ("tips","Dicas e sugestões","Desativa sugestões e anúncios do Windows no menu Iniciar e notificações",False),
    ]),
    ("Rede","Ajustes de DNS e conexão",[
        ("dns_cloudflare","Usar DNS da Cloudflare","Troca o DNS das conexões ativas para 1.1.1.1; desativar volta ao automático (requer administrador)",False),
        ("dns_google","Usar DNS do Google","Troca o DNS das conexões ativas para 8.8.8.8; desativar volta ao automático (requer administrador)",False),
        ("net_reset","Reiniciar a rede","Reinicia Winsock e TCP/IP e limpa o DNS; exige reiniciar o PC (requer administrador)",False),
        ("delivery_opt","Não compartilhar atualizações","Impede o Windows de enviar atualizações a outros PCs pela sua internet (requer administrador)",False),
    ]),
    ("Extras","Recursos do Windows que pesam sem você pedir",[
        ("widgets","Desativar Widgets e Notícias","Remove o painel de Widgets e Notícias da barra de tarefas (requer administrador)",False),
        ("edge_boost","Edge em segundo plano","Impede o Edge de iniciar com o Windows e de rodar em segundo plano (requer administrador)",False),
    ]),
    ("Drivers","Atualize os drivers da sua placa de vídeo pelos sites oficiais",[
        ("driver_nvidia","Site oficial da NVIDIA","Abre a página oficial de download de drivers da NVIDIA no navegador",False),
        ("driver_amd","Site oficial da AMD","Abre a página oficial de drivers e suporte da AMD no navegador",False),
    ]),
    ("Windows Update","Verifique ou pause as atualizações do Windows",[
        ("wu_check","Verificar atualizações","Abre o Windows Update para buscar as atualizações disponíveis",False),
        ("wu_disable","Desativar o Windows Update","Interrompe as atualizações automáticas; elas passam a ser manuais (requer administrador)",False),
    ]),
    ("OneDrive","Controle o OneDrive neste computador",[
        ("onedrive_disable","Desativar OneDrive","Impede o OneDrive de iniciar e sincronizar arquivos (requer administrador)",False),
        ("onedrive_uninstall","Desinstalar OneDrive","Remove o programa do computador (requer administrador)",False),
    ]),
    ("Notificações","Ative ou desative as notificações do Windows",[
        ("notif_disable","Desativar notificações","Desliga os avisos de aplicativos e do sistema",False),
        ("notif_settings","Configurações de notificações","Abre as configurações de notificações do Windows",False),
    ]),
    ("Pesquisa e Iniciar","Deixe a pesquisa da barra de tarefas e o menu Iniciar mais simples e leves",[
        ("web_search","Pesquisa sem sugestões da web","A pesquisa mostra só resultados do seu PC, sem sugestões da internet e tendências de pesquisas",False),
        ("search_highlights","Sem destaques da pesquisa","Remove notícias, curiosidades e \"jogos para você\" que aparecem ao abrir a pesquisa",False),
        ("search_history","Sem histórico de pesquisa neste PC","Impede o Windows de guardar e mostrar o histórico do que você pesquisa",False),
        ("search_cloud","Sem pesquisa em contas na nuvem","A pesquisa não procura conteúdo da sua conta Microsoft ou de trabalho/escola",False),
        ("search_icon","Pesquisa só com ícone","Troca a caixa de pesquisa da barra de tarefas por uma lupa simples",False),
        ("start_recent","Iniciar sem arquivos recentes","Não mostra os arquivos abertos recentemente no menu Iniciar",False),
        ("start_most_used","Iniciar sem apps mais usados","Não mostra os aplicativos que você mais usa no menu Iniciar",False),
        ("start_recs","Iniciar sem recomendações","Remove dicas, promoções e sugestões de aplicativos do menu Iniciar",False),
    ]),
    ("Microsoft Teams","Remova o Microsoft Teams deste computador",[
        ("teams_remove","Remover o Microsoft Teams","Encerra e desinstala o Teams, inclusive o Chat do Windows 11 (requer administrador)",False),
    ]),
    ("Xbox","Desative os recursos do Xbox que você não usa",[
        ("xbox_gamebar","Desativar a Xbox Game Bar","Impede a Game Bar de abrir pelo botão do controle e de mostrar o painel de boas-vindas",False),
        ("xbox_recording","Desativar o gravador do Xbox","Desliga a gravação e a transmissão de jogos (Game DVR); não grava os últimos momentos (requer administrador)",False),
        ("xbox_services","Desativar os serviços do Xbox","Para o login Xbox, os salvamentos na nuvem e os acessórios do Xbox (requer administrador)",False),
    ]),
]


