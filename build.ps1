$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$iscc = @(
    (Get-Command ISCC.exe -ErrorAction SilentlyContinue).Source
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
) | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1
if (!$iscc) { throw 'Install Inno Setup 6 to build the EXE installer.' }
$version = '2.2.15'
python -c "import sys; assert sys.version_info[:2] == (3,12) and sys.maxsize > 2**32, 'Use x64 Python 3.12'"
if ($LASTEXITCODE) { exit $LASTEXITCODE }
if (!(Test-Path 'src/engine/stockfish.exe')) {
    $archive = Join-Path $env:TEMP ('chesscade-stockfish-' + [guid]::NewGuid() + '.zip')
    try {
        Invoke-WebRequest 'https://github.com/official-stockfish/Stockfish/releases/download/sf_19/stockfish-windows-x86-64-universal.zip' -OutFile $archive
        if ((Get-FileHash $archive).Hash -ne '3C8BF1F9EA66A09350A40DF4F632288285AC206D99F33AB5842C408FC30B48A7') {throw 'Stockfish checksum mismatch'}
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $zip = [IO.Compression.ZipFile]::OpenRead($archive)
        try {
            [IO.Compression.ZipFileExtensions]::ExtractToFile($zip.GetEntry('stockfish/stockfish-windows-x86-64-universal.exe'), (Join-Path $PSScriptRoot 'src/engine/stockfish.exe'))
        } finally {$zip.Dispose()}
    } finally {if (Test-Path $archive) {Remove-Item -LiteralPath $archive}}
}
python -m pip install -r requirements.txt
if ($LASTEXITCODE) { exit $LASTEXITCODE }
$musicArgs = @()
Get-ChildItem -File -Filter 'ambient*.wav' | ForEach-Object {
    $musicArgs += @('--add-data', ($_.Name + ';music'))
}
python -m PyInstaller @musicArgs --add-data "pirates-ambient.wav;music" --add-data "knight-ambient.wav;music" --add-data "queen-main-theme.wav;music" --noconfirm --clean --onefile --windowed --distpath build/package --name Chesscade --add-data "src/engine;engine" --icon src/chesscade.ico --add-data "src/ChesscadeEncounter.class;." --add-data "src/chesscade.ico;." --add-data "logo;logo" --add-data "src/courtyard;courtyard" --add-data "src/queen_atlas.png;." --add-data "src/regular_queen.png;." --add-data "src/player-kings.png;." --add-data "src/defeat-king.png;." --add-data "src/defeat-chess.png;." --add-data "src/draughts-king.png;." --add-data "src/draughts-sword.png;." --add-data "src/draughts-dagger.png;." --add-data "licenses;licenses" src/main.py
if ($LASTEXITCODE) { exit $LASTEXITCODE }
python tools/installer.py $version
if ($LASTEXITCODE) { exit $LASTEXITCODE }

& $iscc "/DGameVersion=$version" tools/chesscade.iss
if ($LASTEXITCODE) { exit $LASTEXITCODE }

$latest = Join-Path $PSScriptRoot 'latest'
$package = Join-Path $PSScriptRoot 'build/package'
$runningExe = Join-Path $latest 'Chesscade.exe'
$instances = @(Get-Process Chesscade -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $runningExe })
foreach ($instance in $instances) {
    if ($instance.MainWindowHandle) { [void]$instance.CloseMainWindow() }
}
foreach ($instance in $instances) {
    if (!$instance.WaitForExit(10000)) { throw 'Close Chesscade and rebuild.' }
}
python tools/publish_package.py
exit $LASTEXITCODE
