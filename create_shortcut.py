import os
import sys
import win32com.client

def create_desktop_shortcut():
    shell = win32com.client.Dispatch("WScript.Shell")
    desktop = shell.SpecialFolders("Desktop")
    shortcut_path = os.path.join(desktop, "Antigravity 额度实时监控.lnk")
    
    current_dir = os.path.dirname(os.path.abspath(__file__))
    target_script = os.path.join(current_dir, "antigravity_quota.pyw")
    
    pythonw_path = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    if not os.path.exists(pythonw_path):
        pythonw_path = sys.executable

    antigravity_exe = os.path.expandvars(r"%LOCALAPPDATA%\Programs\antigravity\Antigravity.exe")

    shortcut = shell.CreateShortCut(shortcut_path)
    shortcut.TargetPath = pythonw_path
    shortcut.Arguments = f'"{target_script}"'
    shortcut.WorkingDirectory = current_dir
    shortcut.Description = "Antigravity 实时额度悬浮监控小部件"
    if os.path.exists(antigravity_exe):
        shortcut.IconLocation = f"{antigravity_exe},0"
    shortcut.Save()
    print(f"快捷方式已成功创建到桌面: {shortcut_path}")

if __name__ == "__main__":
    create_desktop_shortcut()
