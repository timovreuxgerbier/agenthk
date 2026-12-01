' Open Shyft.vbs - what the Shyft icon on the Desktop starts. It runs open_shyft.ps1 with no window at all,
' so the person sees only Shyft's own window: never a terminal.
Set fso = CreateObject("Scripting.FileSystemObject")
here = fso.GetParentFolderName(WScript.ScriptFullName)
CreateObject("WScript.Shell").Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & here & "\open_shyft.ps1""", 0, False
