# O QUE O ATALHO guilex:// RODA NO WINDOWS (22/12/2026). Recebe o link inteiro e so aceita o id do
# pedido no formato fechado: qualquer outra coisa e recusada, para que um link de fora nunca rode
# comando neste computador. Abre o PowerShell na pasta do GuiLex com o Claude ja em /axis <id>.

param([string]$Link)

$m = [regex]::Match($Link, '^guilex://pedido/([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})/?$')
if (-not $m.Success) {
  Add-Type -AssemblyName PresentationFramework
  [System.Windows.MessageBox]::Show("Este link nao e um pedido do Axis.", "GuiLex") | Out-Null
  exit 1
}
$id = $m.Groups[1].Value
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Start-Process powershell.exe -WorkingDirectory $raiz -ArgumentList @("-NoExit", "-Command", "claude '/axis $id'")
