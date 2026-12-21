# Instalador do WinOptimizer pelo PowerShell
# Uso:  irm https://raw.githubusercontent.com/uzifps1/WinOptimizer/main/install.ps1 | iex
# Baixa o instalador oficial e abre. Não altera nada no Windows por conta própria.

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

# Fontes do download, na ordem: GitHub (principal) e Dropbox (reserva).
# Versão nova: troque v0.69 pela tag da nova release.
$fontes = @(
    'https://github.com/uzifps1/WinOptimizer/releases/download/v0.69/WinOptimizer_Setup.exe',
    'https://www.dropbox.com/scl/fi/a1l4bvm5fa8lutdlukojc/WinOptimizer_Setup.exe?rlkey=xzyqn6llro8h6qix5yr4h5ltb&st=gq3dxqnj&dl=1'
)
$dest = Join-Path $env:TEMP 'WinOptimizer_Setup.exe'

Write-Host ''
Write-Host '  WinOptimizer - by uzifps1' -ForegroundColor Magenta

$ok = $false
$ProgressPreference = 'SilentlyContinue'   # deixa o download bem mais rápido
foreach ($url in $fontes) {
    $nome = if ($url -like '*github.com*') { 'GitHub' } else { 'Dropbox' }
    Write-Host "  Baixando o instalador ($nome)..." -ForegroundColor Cyan
    try {
        Invoke-WebRequest -Uri $url -OutFile $dest -UseBasicParsing
        if ((Get-Item $dest).Length -gt 1MB) { $ok = $true; break }
        Write-Host "  O arquivo veio incompleto pelo $nome. Tentando a outra fonte..." -ForegroundColor Yellow
    } catch {
        Write-Host "  Não deu pelo $nome. Tentando a outra fonte..." -ForegroundColor Yellow
    }
}

if (-not $ok) {
    Write-Host '  Não foi possível baixar o instalador agora.' -ForegroundColor Red
    Write-Host '  Baixe pelo GitHub: https://github.com/uzifps1/WinOptimizer/releases' -ForegroundColor Yellow
    return
}

Write-Host '  Abrindo o instalador...' -ForegroundColor Green
Start-Process -FilePath $dest
Write-Host '  Pronto! Siga os passos na janela do instalador.' -ForegroundColor Green
Write-Host ''
