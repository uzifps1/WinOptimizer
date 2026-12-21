@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Alternativa ao gerar_exe.bat: compila o Python para C com o Nuitka.
rem Costuma ser o que menos dispara antivirus, mas demora mais (10 a 20 min na primeira vez).
rem Na primeira vez o Nuitka pergunta se pode baixar o compilador C: responda "Yes".

echo === 1/2 Instalando as bibliotecas (PySide6, psutil, Nuitka) ===
py -m pip install --upgrade PySide6 psutil nuitka ordered-set zstandard || goto erro
echo.

echo === 2/2 Compilando com o Nuitka ===
set EXTRA=
if exist fonts set EXTRA=--include-data-dir=fonts=fonts
py -m nuitka main.py --standalone --enable-plugin=pyside6 ^
  --windows-console-mode=disable --windows-icon-from-ico=icone_winoptimizer.ico ^
  --include-data-dir=winoptimizer\skins=winoptimizer\skins %EXTRA% ^
  --company-name=uzifps --product-name=WinOptimizer --file-description="WinOptimizer - otimizador do Windows" ^
  --file-version=0.68.0.0 --product-version=0.68.0.0 ^
  --output-dir=dist_nuitka --output-filename=WinOptimizer.exe --assume-yes-for-downloads || goto erro
echo.
echo Pronto! A pasta do programa esta em: dist_nuitka\main.dist
echo (para o instalador, troque "dist\WinOptimizer\*" por "dist_nuitka\main.dist\*" no instalador.iss)
pause
exit /b 0
:erro
echo.
echo Deu erro em algum passo acima. Leia a mensagem e me mande um print.
pause
exit /b 1
