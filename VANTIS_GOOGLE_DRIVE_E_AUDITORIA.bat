@echo off
title VANTIS - Gerenciador Google Drive e Auditoria Geral
color 0B
cd /d "%~dp0"

:menu
cls
echo =====================================================================
echo    VANTIS / CENTRAL DE INTELIGENCIA DE CONTEUDO
echo    GESTAO DO GOOGLE DRIVE E AUDITORIA DE INTEGRIDADE
echo =====================================================================
echo.
echo [1] Conectar Google Drive (OAuth 2.0 5 TB)
echo [2] Verificar conexao com Google Drive e Cota
echo [3] Executar auditoria completa do VANTIS
echo [4] Executar auditoria de integridade do banco de dados
echo [5] Verificar dependencias e ferramentas (Python, FFmpeg, yt-dlp)
echo [6] Verificar arquivos, renders e backups
echo [7] Executar testes automatizados (pytest)
echo [8] Gerar relatorio consolidado em reports/auditorias/
echo [9] Sair
echo.
set /p "opcao=Escolha uma opcao [1-9]: "

if "%opcao%"=="1" goto opt1
if "%opcao%"=="2" goto opt2
if "%opcao%"=="3" goto opt3
if "%opcao%"=="4" goto opt4
if "%opcao%"=="5" goto opt5
if "%opcao%"=="6" goto opt6
if "%opcao%"=="7" goto opt7
if "%opcao%"=="8" goto opt8
if "%opcao%"=="9" goto sair

echo.
echo Opcao invalida! Pressione qualquer tecla para tentar novamente.
pause > nul
goto menu

:opt1
cls
echo =====================================================================
echo    CONECTAR GOOGLE DRIVE
echo =====================================================================
echo.
python auth_drive.py
echo.
echo Pressione qualquer tecla para retornar ao menu...
pause > nul
goto menu

:opt2
cls
echo =====================================================================
echo    VERIFICAR CONEXAO COM GOOGLE DRIVE
echo =====================================================================
echo.
python check_gdrive.py
echo.
echo Pressione qualquer tecla para retornar ao menu...
pause > nul
goto menu

:opt3
cls
echo =====================================================================
echo    AUDITORIA COMPLETA DO VANTIS
echo =====================================================================
echo.
python core/audit_runner.py --full
echo.
echo Pressione qualquer tecla para retornar ao menu...
pause > nul
goto menu

:opt4
cls
echo =====================================================================
echo    AUDITORIA DE INTEGRIDADE DO BANCO DE DADOS
echo =====================================================================
echo.
python core/audit_runner.py --db
echo.
echo Pressione qualquer tecla para retornar ao menu...
pause > nul
goto menu

:opt5
cls
echo =====================================================================
echo    VERIFICAR DEPENDENCIAS E FERRAMENTAS
echo =====================================================================
echo.
python core/audit_runner.py --deps
echo.
echo Pressione qualquer tecla para retornar ao menu...
pause > nul
goto menu

:opt6
cls
echo =====================================================================
echo    VERIFICAR ARQUIVOS, RENDERS E BACKUPS
echo =====================================================================
echo.
python core/audit_runner.py --assets
echo.
echo Pressione qualquer tecla para retornar ao menu...
pause > nul
goto menu

:opt7
cls
echo =====================================================================
echo    EXECUTAR TESTES AUTOMATIZADOS (PYTEST)
echo =====================================================================
echo.
python -m pytest
echo.
echo Pressione qualquer tecla para retornar ao menu...
pause > nul
goto menu

:opt8
cls
echo =====================================================================
echo    GERAR RELATORIO CONSOLIDADO
echo =====================================================================
echo.
python core/audit_runner.py --full
echo Relatorios salvos na pasta reports/auditorias/
echo.
echo Pressione qualquer tecla para retornar ao menu...
pause > nul
goto menu

:sair
echo.
echo Encerrando o sistema Vantis. Ate logo!
timeout /t 2 > nul
exit
