Write-Host "Creating Python 3.11 embeddable environment..."
$dir = "c:\AI-CRM(HCP)\python_env"
if (!(Test-Path $dir)) {
    New-Item -ItemType Directory -Path $dir
}

Write-Host "Downloading Python 3.11.9..."
Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip" -OutFile "$dir\python-embed.zip"

Write-Host "Extracting Python..."
Expand-Archive -Path "$dir\python-embed.zip" -DestinationPath $dir -Force
Remove-Item "$dir\python-embed.zip"

Write-Host "Enabling site-packages in path configuration..."
$pth_file = "$dir\python311._pth"
$content = Get-Content $pth_file
$new_content = $content -replace '#import site', 'import site'
$new_content | Out-File $pth_file -Encoding utf8

Write-Host "Downloading pip bootstrapping script..."
Invoke-WebRequest -Uri "https://bootstrap.pypa.io/get-pip.py" -OutFile "$dir\get-pip.py"

Write-Host "Installing pip..."
& "$dir\python.exe" "$dir\get-pip.py"
Remove-Item "$dir\get-pip.py"

Write-Host "Installing requirements..."
& "$dir\Scripts\pip.exe" install -r "c:\AI-CRM(HCP)\backend\requirements.txt"

Write-Host "Setup completed successfully!"
