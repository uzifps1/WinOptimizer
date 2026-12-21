# Instalador do WinOptimizer pelo PowerShell
# Uso:  irm https://raw.githubusercontent.com/uzifps1/WinOptimizer/main/install.ps1 | iex
# Baixa o instalador oficial e abre. Não altera nada no Windows por conta própria.

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$url  = 'https://www.dropbox.com/scl/fi/a1l4bvm5fa8lutdlukojc/WinOptimizer_Setup.exe?rlkey=xzyqn6llro8h6qix5yr4h5ltb&st=gq3dxqnj&dl=1'
$dest = Join-Path $env:TEMP 'WinOptimizer_Setup.exe'

Write-Host ''
Write-Host '  WinOptimizer - by uzifps1' -ForegroundColor Magenta
Write-Host '  Baixando o instalador...' -ForegroundColor Cyan

try {
    $ProgressPreference = 'SilentlyContinue'   # deixa o download bem mais rápido
    Invoke-WebRequest -Uri $url -OutFile $dest -UseBasicParsing
} catch {
    Write-Host "  Não foi possível baixar: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host '  Baixe pelo site ou pelo GitHub: https://github.com/uzifps1/WinOptimizer/releases' -ForegroundColor Yellow
    return
}

if ((Get-Item $dest).Length -lt 1MB) {
    Write-Host '  O arquivo baixado veio incompleto. Tente de novo em alguns minutos.' -ForegroundColor Red
    return
}

Write-Host '  Abrindo o instalador...' -ForegroundColor Green
Start-Process -FilePath $dest
Write-Host '  Pronto! Siga os passos na janela do instalador.' -ForegroundColor Green
Write-Host ''
