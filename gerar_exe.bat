@echo off
chcp 65001 >nul
cd /d "%~dp0"
set VERSAO=0.68

echo === 1/4 Instalando as bibliotecas (PySide6, psutil, PyInstaller) ===
py -m pip install --upgrade PySide6 psutil pyinstaller || goto erro
echo.

echo === 2/4 Gerando o WinOptimizer (pasta, sem UPX) ===
if exist build rmdir /s /q build
if exist dist\WinOptimizer rmdir /s /q dist\WinOptimizer
set EXTRA=
if exist fonts set EXTRA=--add-data "fonts;fonts"
rem --onedir  : gera uma pasta em vez de um .exe unico que se descompacta sozinho (bem menos alarme de antivirus)
rem --noupx   : nao comprime com UPX (compressao UPX e um dos maiores motivos de falso positivo)
rem --version-file : grava nome, versao e autor no .exe (Propriedades > Detalhes), o que tambem ajuda
py -m PyInstaller --noconfirm --clean --onedir --noupx --windowed --name WinOptimizer ^
  --icon icone_winoptimizer.ico --version-file versao.txt ^
  --add-data "winoptimizer\skins;winoptimizer\skins" %EXTRA% main.py || goto erro
echo.

echo === 3/4 Criando o .zip portatil ===
if exist "dist\WinOptimizer_v%VERSAO%_portatil.zip" del /q "dist\WinOptimizer_v%VERSAO%_portatil.zip"
powershell -NoProfile -Command "Compress-Archive -Path 'dist\WinOptimizer' -DestinationPath 'dist\WinOptimizer_v%VERSAO%_portatil.zip' -Force" || goto erro
echo.

echo === 4/4 Criando o instalador (um arquivo so, para o link de download) ===
call :acha_iscc
if defined ISCC goto tem_iscc
echo Inno Setup nao encontrado. Instalando automaticamente pelo winget...
winget install -e --id JRSoftware.InnoSetup --silent --accept-package-agreements --accept-source-agreements
call :acha_iscc
if defined ISCC goto tem_iscc
echo Nao deu para instalar o Inno Setup. O .zip portatil ja esta pronto em dist.
echo Para ter o instalador, instale o Inno Setup 6 em jrsoftware.org e rode este arquivo de novo.
goto fim
:tem_iscc
%ISCC% /Q /DVersao=%VERSAO% instalador.iss || goto erro
echo.

:fim
echo ================================================================
echo Pronto! Arquivos em dist:
echo   dist\WinOptimizer_Setup.exe            ^<- este vai no link de download
echo   dist\WinOptimizer_v%VERSAO%_portatil.zip  ^<- versao sem instalar
echo   dist\WinOptimizer\WinOptimizer.exe     ^<- para testar no seu PC
echo ================================================================
pause
exit /b 0

:acha_iscc
set ISCC=
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set ISCC="%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set ISCC="%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
exit /b 0

:erro
echo.
echo Deu erro em algum passo acima. Leia a mensagem e me mande um print.
pause
exit /b 1
