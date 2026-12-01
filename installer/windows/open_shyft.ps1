# open_shyft.ps1 - Stage 4: what the Shyft icon on the Desktop starts (through "Open Shyft.vbs", so there is
# never a window of its own). It wraps the app; it changes none of it:
#   1. Ollama, restarted with its cloud off (as the test run does), with no window.
#   2. Shyft's app (app/shyft_app.py --launcher), with no window. It answers only this computer, with a key.
#   3. Shyft's own window: Microsoft Edge in app mode, with a profile of its own (in the Shyft folder):
#      no tabs, no address bar, and none of the person's extensions or sidebars can read the review (D38).
#   4. Closing that window closes Shyft completely: the app is asked to quit (it waits for any Apply or
#      Undo to finish first), then Ollama started here is stopped. Nothing keeps running.
# Problems are shown in a small message box: the person never sees a terminal.
# Must work in Windows PowerShell 5.1. Keep this file plain ASCII.
$ScriptName = "Open Shyft"
. (Join-Path $PSScriptRoot "common.ps1")
$WindowDir   = Join-Path $ShyftHome "shyft_window"       # Shyft's own window profile: removed with the Shyft folder
$LogFile   = Join-Path $KitDir "open_shyft.log"         # what happened, for the team: no user name or home path
$EdgeFlags = "--no-first-run --no-default-browser-check --disable-background-mode --disable-extensions --disable-sync --window-size=1100,820"

function Log($t) {
  $line = (Get-Date -Format "yyyy-MM-dd HH:mm:ss") + "  " + ("$t".Replace($HOME, "~").Replace($env:USERNAME, "<user>"))
  try { Add-Content -Path $LogFile -Value $line -Encoding ASCII } catch { }
}
function Show-Message($text) {
  Log ("Message: " + $text)
  try {
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.MessageBox]::Show($text, "Shyft") | Out-Null
  } catch { Write-Host $text }
}
Log "---- ${KitVersion}: opening"
$app = Join-Path $ShyftHome "app\shyft_app.py"
if (-not (Test-Path $app)) { Show-Message "Shyft isn't installed yet. Open the kit folder and double-click 'Install Shyft' first."; exit 1 }
if (@(Get-ShyftProcesses "python.exe" "shyft_app.py").Count -gt 0) {
  Show-Message "Shyft is already open. Look for its window (the yellow, red and blue buddies)."; exit 0
}
$edge = Find-Edge
if (-not $edge) {
  Show-Message "Shyft opens in its own window, made with Microsoft Edge, which isn't on this PC. Install Microsoft Edge from microsoft.com/edge, then open Shyft again."
  exit 1
}
$py = Find-Python
if (-not $py) { Show-Message "Shyft needs Python, which wasn't found. Run 'Install Shyft' again: it checks what's missing."; exit 1 }

# 1. Ollama with its cloud off. Started here, so stopped here when Shyft closes.
$serve = $null
$ol = Find-Ollama
if ($ol) {
  Get-Process -Name "ollama app", "ollama" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
  Start-Sleep 1
  $env:OLLAMA_CONTEXT_LENGTH = "16384"; $env:OLLAMA_NO_CLOUD = "1"
  $serve = Start-Process -FilePath $ol -ArgumentList "serve" -WindowStyle Hidden -PassThru
  if (Wait-Ollama) { Log "Ollama started with its cloud off" } else { Log "Ollama didn't answer in time (Shyft's setup screen will say so)" }
} else { Log "Ollama isn't installed (Shyft's setup screen will say so)" }

# 2. The app, with no window. Its first line is its address.
$info = New-Object System.Diagnostics.ProcessStartInfo
$info.FileName = $py
$info.Arguments = '-u "' + $app + '" --launcher'
$info.WorkingDirectory = $ShyftHome
$info.UseShellExecute = $false
$info.CreateNoWindow = $true
$info.RedirectStandardOutput = $true
$shyft = [System.Diagnostics.Process]::Start($info)
$read = $shyft.StandardOutput.ReadLineAsync()
$address = $null
if ($read.Wait(30000) -and $read.Result -and $read.Result.StartsWith("SHYFT_ADDRESS ")) { $address = $read.Result.Substring(14).Trim() }
if (-not $address) {
  Log "The app didn't start"
  if (-not $shyft.HasExited) { $shyft.Kill() }
  if ($serve) { Stop-Process -Id $serve.Id -Force -ErrorAction SilentlyContinue }
  Show-Message "Shyft couldn't start. Please tell the Shyft team (the file open_shyft.log in the kit's notes has what happened)."
  exit 1
}
Log "The app is answering"

# 3. Shyft's own window.
Start-Process -FilePath $edge -ArgumentList ('--app="' + $address + '" --user-data-dir="' + $WindowDir + '" ' + $EdgeFlags)
$seen = $false
for ($i = 0; $i -lt 30 -and -not $seen; $i++) { Start-Sleep 1; $seen = @(Get-ShyftProcesses "msedge.exe" $WindowDir).Count -gt 0 }
Log ("Window open: " + $seen)

# 4. Wait for the window to close (two quiet checks in a row), or for the app to stop by itself.
$quiet = 0
while ($seen -and $quiet -lt 2 -and -not $shyft.HasExited) {
  Start-Sleep 1
  if (@(Get-ShyftProcesses "msedge.exe" $WindowDir).Count -eq 0) { $quiet++ } else { $quiet = 0 }
}
Log "Closing"
if (-not $shyft.HasExited) {   # ask the app to quit: it finishes any Apply or Undo first (app_calls.LOCK)
  $origin = ([uri]$address).GetLeftPart([UriPartial]::Authority)
  $key = ([uri]$address).Query.TrimStart("?").Split("&") | Where-Object { $_.StartsWith("k=") } | ForEach-Object { $_.Substring(2) }
  try {
    Invoke-WebRequest -UseBasicParsing -Method Post -TimeoutSec 60 -Uri ($origin + "/api/quit") `
      -Headers @{ "X-Shyft-Key" = $key; "Origin" = $origin } -Body "" | Out-Null
  } catch { Log "Quit didn't answer" }
  if (-not $shyft.WaitForExit(15000)) { $shyft.Kill(); Log "The app was ended" }
}
# The app stopped by itself first? Then its window closes too.
Get-ShyftProcesses "msedge.exe" $WindowDir | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
if ($serve) { Stop-Process -Id $serve.Id -Force -ErrorAction SilentlyContinue; Log "Ollama stopped" }
Log "Closed"
