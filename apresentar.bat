@echo off
rem Dois cliques aqui abrem o menu da apresentacao.
rem %~dp0 = pasta onde este .bat esta, entao funciona em qualquer PC.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0apresentacao\apresentar.ps1"
pause
