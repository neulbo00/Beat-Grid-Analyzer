Option Explicit
Dim shell, fso, scriptDir, command, comSpec, exitCode, processEnv
Dim errorText, logPath, localData

Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
comSpec = shell.ExpandEnvironmentStrings("%ComSpec%")
If comSpec = "%ComSpec%" Or Len(comSpec) = 0 Then
    comSpec = "cmd.exe"
End If

If Not fso.FileExists(scriptDir & "\run_windows.bat") Then
    shell.Popup "run_windows.bat was not found. Check the program folder.", 0, "BGA Launch Error", 16
    WScript.Quit 1
End If

Set processEnv = shell.Environment("Process")
processEnv("BGA_HIDDEN_LAUNCH") = "1"

command = Chr(34) & comSpec & Chr(34)
command = command & " /d /c "
command = command & Chr(34) & Chr(34) & scriptDir
command = command & "\run_windows.bat" & Chr(34) & Chr(34)

exitCode = shell.Run(command, 0, True)
processEnv("BGA_HIDDEN_LAUNCH") = ""

If exitCode <> 0 Then
    localData = shell.ExpandEnvironmentStrings("%LOCALAPPDATA%")
    If localData = "%LOCALAPPDATA%" Or Len(localData) = 0 Then
        localData = shell.ExpandEnvironmentStrings("%TEMP%")
    End If
    logPath = localData & "\BeatGridAnalyzer\logs\launcher.log"
    errorText = "Program startup failed." & vbCrLf & vbCrLf
    errorText = errorText & "Check one of these log files:" & vbCrLf
    errorText = errorText & logPath & vbCrLf
    errorText = errorText & shell.ExpandEnvironmentStrings("%TEMP%")
    errorText = errorText & "\\BeatGridAnalyzer\\logs\\launcher.log"
    shell.Popup errorText, 0, "BGA Launch Error", 16
    WScript.Quit exitCode
End If
