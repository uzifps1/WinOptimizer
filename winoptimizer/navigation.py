"""Menu lateral: grupos de abas e busca por abas e opções."""
import unicodedata

NAV_GROUPS = [
    ("Início", ["Painel"]),
    ("Manutenção", ["Proteção", "Diagnóstico", "Limpeza", "Reparar o Windows", "Remover apps", "Windows Update", "Drivers"]),
    ("Desempenho", ["Desempenho", "Energia", "Rede", "Mouse", "Xbox"]),
    ("Aparência e privacidade", ["Visual", "Privacidade", "Pesquisa e Iniciar", "Notificações"]),
    ("Extras", ["OneDrive", "Microsoft Teams", "Extras"]),
    ("Programa", ["Desfazer alterações", "Histórico", "Admin"]),
]

# Itens que não são linhas de aba, mas que o cliente procura (aba, texto, palavras extras)
EXTRA_ENTRIES = [
    ("Configurações", "Tema, estilo, idioma e cor", "aparencia visual claro escuro skin sakura neon cristal"),
    ("Desfazer alterações", "Desfazer tudo", "restaurar reverter voltar original desfazer alteracoes"),
    ("Configurações", "Restaurar visual padrão", "resetar padrao aparencia"),
    ("Configurações", "Manter conectado e bandeja", "login bandeja relogio"),
    ("Reparar o Windows", "Verificar arquivos do sistema (sfc)", "sfc scannow arquivos corrompidos"),
    ("Reparar o Windows", "Reparar a imagem do Windows (DISM)", "dism imagem componentes"),
    ("Reparar o Windows", "Verificar o disco (chkdsk)", "chkdsk disco erros"),
    ("Histórico", "Ver o que o programa alterou", "log registro acoes suporte copiar"),
]


def group_of(page_name):
    for title, names in NAV_GROUPS:
        if page_name in names:
            return title
    return NAV_GROUPS[-1][0]


def normalize(text):
    text = unicodedata.normalize("NFD", str(text).lower())
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


def build_index(page_names, setting_groups, translate=lambda s: s):
    """Lista de entradas pesquisáveis: (aba, id da opção ou None, texto mostrado, texto de busca)."""
    entries = []
    for name in page_names:
        entries.append((name, None, translate(name), normalize(translate(name)) + " " + normalize(name)))
    for tab, _subtitle, rows in setting_groups:
        for sid, title, desc, _default in rows:
            hay = " ".join(normalize(x) for x in (translate(title), translate(desc), title, desc, translate(tab), tab))
            entries.append((tab, sid, f"{translate(tab)} › {translate(title)}", hay))
    for tab, title, words in EXTRA_ENTRIES:
        if tab in page_names or tab == "Configurações":
            entries.append((tab, None, f"{translate(tab)} › {translate(title)}", " ".join(normalize(x) for x in (translate(title), title, words, tab))))
    return entries


def search(query, entries, limit=12):
    tokens = [t for t in normalize(query).split() if t]
    if not tokens:
        return []
    scored = []
    for tab, sid, shown, hay in entries:
        if all(t in hay for t in tokens):
            head = normalize(shown.split("›")[-1])
            score = 0 if head.startswith(tokens[0]) else (1 if tokens[0] in head else 2)
            scored.append((score, len(shown), tab, sid, shown))
    scored.sort()
    seen, out = set(), []
    for _s, _l, tab, sid, shown in scored:
        if shown not in seen:
            seen.add(shown); out.append((tab, sid, shown))
        if len(out) >= limit:
            break
    return out
