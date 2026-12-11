$files = @(".\__init__.py", ".\manifest.json", ".\README.md")
$zipPath = ".\auto-reveal.zip"
$addonPath = ".\auto-reveal.ankiaddon"

if (Test-Path $zipPath) { Remove-Item $zipPath }
if (Test-Path $addonPath) { Remove-Item $addonPath }

Compress-Archive -Path $files -DestinationPath $zipPath
Rename-Item -Path $zipPath -NewName "auto-reveal.ankiaddon"
Write-Host "Packed $addonPath successfully."