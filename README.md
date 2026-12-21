<div align="center">

<img src="docs/icone.png" alt="Ícone do WinOptimizer" width="110">

# WinOptimizer

**Otimizador gratuito e de código aberto para Windows 10 e 11, feito em Python.**

Limpeza, desempenho, modo jogo e privacidade em um painel só, com tudo reversível.

[![Download](https://img.shields.io/github/v/release/SEU-USUARIO/WinOptimizer?label=download&style=for-the-badge&color=7B2FF7)](https://github.com/SEU-USUARIO/WinOptimizer/releases/latest/download/WinOptimizer_Setup.exe)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-uso%20gratuito%2C%20venda%20proibida-2F80FF?style=for-the-badge)](LICENSE)
[![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?style=for-the-badge&logo=windows)](#)
[![YouTube](https://img.shields.io/badge/YouTube-uzifps-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://www.youtube.com/@uzifps1)

<img src="docs/print.png" alt="Painel do WinOptimizer" width="820">

</div>

---

## ⬇️ Download

Baixe o instalador mais recente:

**[WinOptimizer_Setup.exe](https://github.com/SEU-USUARIO/WinOptimizer/releases/latest/download/WinOptimizer_Setup.exe)**

Prefere usar sem instalar? Na página de [Releases](https://github.com/SEU-USUARIO/WinOptimizer/releases) também tem a versão **portátil (.zip)**.

> **O Windows mostrou "O Windows protegeu o computador"?**
> Isso acontece com todo programa novo que ainda não tem assinatura digital paga. Clique em **Mais informações › Executar assim mesmo**. O código inteiro está aqui no repositório para qualquer pessoa conferir, e você também pode verificar o arquivo no [VirusTotal](https://www.virustotal.com/).

O programa é **100% gratuito**. Se ele te ajudar, se inscreva no canal [uzifps](https://www.youtube.com/@uzifps1) e deixe seu like ❤

---

## ✨ Funções

| Aba | O que faz |
|---|---|
| **Painel** | Uso real de CPU, memória e disco e temperatura do processador, em tempo real |
| **Proteção** | Cria um ponto de restauração do Windows antes de qualquer mudança |
| **Diagnóstico** | Verifica o sistema sem alterar nada |
| **Limpeza** | Cache do usuário, temporários, logs de eventos, lixeira, cache DNS, cache dos navegadores, cache do Windows Update, relatórios de falhas e limpeza de componentes |
| **Reparar o Windows** | `sfc`, `DISM` e `chkdsk` com barra de progresso |
| **Remover apps** | Remove aplicativos pré-instalados, com opção de reinstalar depois |
| **Desempenho** | Programas na inicialização, serviços, apps em segundo plano, Modo Jogo, prioridade da GPU e tela cheia otimizada por jogo |
| **Energia** | Alto desempenho, equilibrado, economia de energia e desativar hibernação |
| **Rede** | DNS da Cloudflare ou do Google, reiniciar a rede, não compartilhar atualizações |
| **Mouse** | Tira a aceleração do ponteiro (ajuste de precisão) |
| **Visual** | Efeitos visuais, transparência, animações e menus instantâneos |
| **Privacidade** | Telemetria, histórico de atividades, anúncios personalizados e dicas |
| **Pesquisa e Iniciar** | Pesquisa sem sugestões da web e Iniciar sem recomendações |
| **Notificações** | Ativar ou desativar as notificações do Windows |
| **Xbox** | Game Bar, gravador e serviços do Xbox |
| **Windows Update** | Verificar atualizações ou pausar o Windows Update |
| **Drivers** | Atalhos para os sites oficiais da NVIDIA e da AMD |
| **OneDrive e Teams** | Desativar ou remover |
| **Desfazer alterações** | Devolve ao Windows os valores originais de tudo que o programa mudou |
| **Histórico** | Registro de tudo que foi alterado, com data e hora |

Ainda tem **5 idiomas** (português, inglês, espanhol, chinês e russo), **tema claro e escuro**, **estilos visuais** (Neon, Sakura Vermelha e Flor de Cerejeira) e **contas separadas**, cada uma com suas próprias opções e histórico.

---

## 🛡️ Segurança

- **Tudo é reversível:** antes de mudar qualquer coisa, o programa guarda o valor original, e a aba **Desfazer alterações** volta tudo ao normal.
- **Ponto de restauração:** é a primeira opção do programa, para você criar antes de otimizar.
- **Nada sai do seu computador:** o programa não envia dados para a internet. As contas e configurações ficam só em `%APPDATA%\WinOptimizer`.
- **Mexe só no que está na lista:** o registro do Windows só é alterado em chaves de uma lista fixa e conhecida (`registry.py`).
- **Arquivos protegidos:** os dados do programa são assinados e protegidos com a criptografia do próprio Windows (DPAPI).

> Arquivos limpos (lixeira, logs, caches) e apps removidos não voltam pela aba Desfazer. Os apps podem ser reinstalados pela aba **Remover apps**.

---

## 🧑‍💻 Rodar pelo código

Precisa do **Python 3.13 ou mais novo** no Windows.

```bash
git clone https://github.com/SEU-USUARIO/WinOptimizer.git
cd WinOptimizer
py -m pip install PySide6 psutil
py main.py
```

### Gerar o instalador

Dê dois cliques em **`gerar_exe.bat`**. Ele instala o que falta, gera o programa e cria em `dist`:

| Arquivo | Para que serve |
|---|---|
| `WinOptimizer_Setup.exe` | Instalador (o arquivo do download) |
| `WinOptimizer_vX.XX_portatil.zip` | Versão sem instalar |
| `WinOptimizer\WinOptimizer.exe` | Para testar no seu PC |

O `.exe` é gerado em pasta e sem compressão UPX, o que reduz bastante os falsos positivos de antivírus. Como alternativa, o `gerar_exe_nuitka.bat` compila com o Nuitka.

### Estrutura

```
WinOptimizer/
├── main.py                  ponto de entrada
├── gerar_exe.bat            gera o .exe, o .zip e o instalador
├── instalador.iss           script do instalador (Inno Setup)
├── versao.txt               nome, versão e autor gravados no .exe
└── winoptimizer/
    ├── config.py            cores, caminhos e lista de opções
    ├── tweaks.py            as otimizações e a restauração
    ├── registry.py          acesso ao registro (só chaves permitidas)
    ├── monitor.py           CPU, memória, disco e temperaturas
    ├── accounts.py          contas e login
    ├── security.py          assinatura e proteção dos arquivos
    ├── translations.py      textos nos outros idiomas
    ├── pages/               uma aba por arquivo
    └── skins/               imagens dos estilos visuais
```

Mais detalhes no [`LEIA-ME.txt`](LEIA-ME.txt).

---

## 🤝 Contribuir

Achou um bug ou tem uma ideia? Abra uma [issue](https://github.com/SEU-USUARIO/WinOptimizer/issues). Quer mexer no código? Faça um fork e mande um pull request.

Para pedir ajuda com um erro, mande junto o arquivo `%APPDATA%\WinOptimizer\optimizer.log`.

---

## 📄 Licença

O código é aberto para **ver, estudar e aprender**, mas o programa **não pode ser vendido**.

✅ **Pode:**
- Baixar e usar o WinOptimizer de graça, no seu PC
- Ler e estudar o código
- Modificar para uso pessoal
- Compartilhar o link oficial deste repositório

❌ **Não pode:**
- Vender, alugar ou cobrar de qualquer forma pelo WinOptimizer, original ou modificado
- Redistribuir o programa ou versões modificadas como se fossem seus, ou remover os créditos do criador
- Usar o código ou o nome WinOptimizer em produtos pagos

Todos os direitos reservados © 2026 uzifps1. Veja os termos completos no arquivo [LICENSE](LICENSE).

<div align="center">

Feito por **uzifps1** · [YouTube: uzifps](https://www.youtube.com/@uzifps1)

</div>
