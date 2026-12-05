Option Explicit
Dim shell, fso, scriptDir, command, comSpec, exitCode
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
comSpec = shell.ExpandEnvironmentStrings("%ComSpec%")
If comSpec = "%ComSpec%" Or Len(comSpec) = 0 Then comSpec = "cmd.exe"
command = Chr(34) & comSpec & Chr(34) & " /d /c " & Chr(34) & Chr(34) & scriptDir & "\run_windows.bat" & Chr(34) & Chr(34)
exitCode = shell.Run(command, 0, True)
If exitCode <> 0 Then WScript.Quit exitCode
