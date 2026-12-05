Option Explicit
Dim shell, fso, scriptDir, command, comSpec, exitCode, processEnv
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
comSpec = shell.ExpandEnvironmentStrings("%ComSpec%")
If comSpec = "%ComSpec%" Or Len(comSpec) = 0 Then comSpec = "cmd.exe"
If Not fso.FileExists(scriptDir & "\run_windows.bat") Then
    shell.Popup "run_windows.bat 파일을 찾을 수 없습니다. 프로그램 폴더의 파일 구성을 확인해 주세요.", 0, "Beat Grid Analyzer 실행 오류", 16
    WScript.Quit 1
End If
Set processEnv = shell.Environment("Process")
processEnv("BGA_HIDDEN_LAUNCH") = "1"
command = Chr(34) & comSpec & Chr(34) & " /d /c " & Chr(34) & Chr(34) & scriptDir & "\run_windows.bat" & Chr(34) & Chr(34)
exitCode = shell.Run(command, 0, True)
processEnv.Remove "BGA_HIDDEN_LAUNCH"
If exitCode <> 0 Then
    shell.Popup "프로그램 실행 준비에 실패했습니다." & vbCrLf & vbCrLf & _
                "launcher.log 위치를 확인해 주세요:" & vbCrLf & _
                "%LOCALAPPDATA%\BeatGridAnalyzer\logs\launcher.log" & vbCrLf & _
                "또는 %TEMP%\BeatGridAnalyzer\logs\launcher.log", _
                0, "Beat Grid Analyzer 실행 오류", 16
    WScript.Quit exitCode
End If
