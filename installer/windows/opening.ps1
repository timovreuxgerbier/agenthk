# opening.ps1 - the small "Opening Shyft..." window, shown the moment the Shyft icon is double-clicked
# (Sphinx, Dec 2: for 8 seconds nothing showed, so she clicked again). Dot-sourced by open_shyft.ps1.
#   Show-Opening   shows it at once, on top, in the middle of the screen. No buttons, nothing moves.
#   Close-Opening  closes it: when Shyft's own window is up, or before any message box. It has no time limit of
#                  its own (Sphinx, Dec 4: a 4-minute first opening left a minute with nothing on screen).
# It runs on a thread of its own, so it stays responsive while Ollama and the app start.
# If Windows can't show it, Shyft opens as before: it never stops Shyft from opening.
# Must work in Windows PowerShell 5.1. Keep this file plain ASCII.

$script:Opening = [hashtable]::Synchronized(@{ Close = $false })

function Show-Opening {
  try {
    $rs = [runspacefactory]::CreateRunspace()
    $rs.ApartmentState = "STA"; $rs.ThreadOptions = "ReuseThread"; $rs.Open()
    $rs.SessionStateProxy.SetVariable("state", $script:Opening)
    $ps = [powershell]::Create(); $ps.Runspace = $rs
    [void]$ps.AddScript({
      Add-Type -AssemblyName System.Windows.Forms, System.Drawing
      $f = New-Object System.Windows.Forms.Form
      $f.Text = "Shyft"; $f.TopMost = $true; $f.StartPosition = "CenterScreen"
      $f.FormBorderStyle = "FixedDialog"; $f.ControlBox = $false; $f.ShowInTaskbar = $true
      $f.ClientSize = New-Object System.Drawing.Size(380, 160); $f.BackColor = [System.Drawing.Color]::White
      # The three buddies' colours, as three still dots (fixed order: Zippy, Rick, Bloop = blue, red, yellow)
      $x = 30
      foreach ($c in @("#2F7BEA", "#E63946", "#F7C531")) {
        $d = New-Object System.Windows.Forms.Panel
        $d.BackColor = [System.Drawing.ColorTranslator]::FromHtml($c)
        $d.SetBounds($x, 36, 18, 18)
        $path = New-Object System.Drawing.Drawing2D.GraphicsPath; $path.AddEllipse(0, 0, 18, 18)
        $d.Region = New-Object System.Drawing.Region($path)
        $f.Controls.Add($d); $x += 26
      }
      $t = New-Object System.Windows.Forms.Label
      $t.Text = "Opening Shyft"; $t.Font = New-Object System.Drawing.Font("Segoe UI", 14)
      $t.AutoSize = $true; $t.Location = New-Object System.Drawing.Point(28, 66); $f.Controls.Add($t)
      $s = New-Object System.Windows.Forms.Label
      $s.Text = "Its window opens soon. On some computers that takes a minute or two."; $s.Font = New-Object System.Drawing.Font("Segoe UI", 10)
      $s.ForeColor = [System.Drawing.Color]::FromArgb(90, 90, 90)
      $s.AutoSize = $true; $s.MaximumSize = New-Object System.Drawing.Size(330, 0); $s.Location = New-Object System.Drawing.Point(30, 100); $f.Controls.Add($s)
      $timer = New-Object System.Windows.Forms.Timer; $timer.Interval = 200
      $timer.Add_Tick({ if ($state.Close) { $timer.Stop(); $f.Close() } })
      $timer.Start()
      [void]$f.ShowDialog()
    })
    [void]$ps.BeginInvoke()
  } catch { }
}

function Close-Opening { $script:Opening.Close = $true }
