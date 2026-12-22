# INSTALA O ATALHO guilex:// NO WINDOWS (22/12/2026). Roda uma vez por computador, no PowerShell, de
# dentro da pasta do GuiLex:
#   powershell -ExecutionPolicy Bypass -File _nucleo\axis\instalar-atalho-windows.ps1
#
# Depois disso, o botao "Abrir no GuiLex" da Temis abre uma janela do PowerShell nesta pasta ja com /axis
# e o id do pedido. Fica so no usuario (HKCU): nao precisa de administrador.

$ErrorActionPreference = "Stop"
$abrir = (Resolve-Path (Join-Path $PSScriptRoot "abrir.ps1")).Path
$chave = "HKCU:\Software\Classes\guilex"

New-Item -Path $chave -Force | Out-Null
Set-ItemProperty -Path $chave -Name "(Default)" -Value "URL:GuiLex Axis"
Set-ItemProperty -Path $chave -Name "URL Protocol" -Value ""
New-Item -Path "$chave\shell\open\command" -Force | Out-Null
$comando = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$abrir`" `"%1`""
Set-ItemProperty -Path "$chave\shell\open\command" -Name "(Default)" -Value $comando

Write-Host "Pronto. O botao 'Abrir no GuiLex' da Temis agora abre o GuiLex neste computador."
Write-Host "Na primeira vez, o navegador pergunta se pode abrir o link: marque para sempre permitir."
