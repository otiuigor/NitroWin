# Windows Opt - instalador
param(
    [string]$InstallDir = (Join-Path $env:LOCALAPPDATA "Windows Opt")
)

$ErrorActionPreference = "Stop"

$SourceDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Instalando Windows Opt para: $InstallDir" -ForegroundColor Cyan

if (-not (Test-Path $SourceDir)) {
    Write-Host "Pasta de origem não encontrada: $SourceDir" -ForegroundColor Red
    exit 1
}

# Copia os arquivos do projeto (excluindo a própria pasta de backups)
Get-ChildItem -Path $SourceDir -Recurse -File | Where-Object { $_.FullName -notmatch "\\backups\\" } | ForEach-Object {
    $rel = $_.FullName.Substring($SourceDir.Length + 1)
    $dest = Join-Path $InstallDir $rel
    $destDir = Split-Path $dest -Parent
    if (-not (Test-Path $destDir)) { New-Item -ItemType Directory -Path $destDir -Force | Out-Null }
    Copy-Item $_.FullName $dest -Force
}

# Cria atalho na Área de Trabalho
$desktop = [Environment]::GetFolderPath("Desktop")
$shortcut = Join-Path $desktop "Windows Opt.lnk"
$ws = New-Object -ComObject WScript.Shell
$sh = $ws.CreateShortcut($shortcut)
$sh.TargetPath = "python.exe"
$sh.Arguments = "`"$InstallDir\gui.py`""
$sh.Save()

Write-Host "Instalação concluída." -ForegroundColor Green
Write-Host "Execute com: python $InstallDir\gui.py" -ForegroundColor Yellow
