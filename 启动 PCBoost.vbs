' PCBoost 启动器：无控制台窗口，直接以 pythonw 拉起主程序
Option Explicit
Dim sh, fso, here, py

Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
here = fso.GetParentFolderName(WScript.ScriptFullName)

' 依次尝试常见的 Python 安装位置
py = ""
Dim cands, c
cands = Array( _
    sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python312\pythonw.exe", _
    sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python311\pythonw.exe", _
    "C:\Python312\pythonw.exe", _
    "C:\Python311\pythonw.exe")

For Each c In cands
    If fso.FileExists(c) Then
        py = c
        Exit For
    End If
Next

If py = "" Then
    MsgBox "未找到 Python。请先安装 Python 3.11/3.12。", 16, "PCBoost"
    WScript.Quit 1
End If

sh.CurrentDirectory = here
sh.Run """" & py & """ """ & here & "\main.py""", 0, False
