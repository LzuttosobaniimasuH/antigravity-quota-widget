import os
import sys
import win32com.client

def setup_startup(enable=True):
    startup_dir = os.path.join(os.environ["APPDATA"], r"Microsoft\Windows\Start Menu\Programs\Startup")
    shortcut_path = os.path.join(startup_dir, "AntigravityQuotaMonitor.lnk")
    
    if not enable:
        if os.path.exists(shortcut_path):
            os.remove(shortcut_path)
            print("已取消开机自启。")
        else:
            print("开机自启此前未开启。")
        return

    current_dir = os.path.dirname(os.path.abspath(__file__))
    target_script = os.path.join(current_dir, "antigravity_quota.pyw")
    pythonw_path = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    if not os.path.exists(pythonw_path):
        pythonw_path = sys.executable

    shell = win32com.client.Dispatch("WScript.Shell")
    shortcut = shell.CreateShortCut(shortcut_path)
    shortcut.TargetPath = pythonw_path
    shortcut.Arguments = f'"{target_script}"'
    shortcut.WorkingDirectory = current_dir
    shortcut.Description = "Antigravity 额度实时监控"
    shortcut.Save()
    print("成功设置开机自启！")

if __name__ == "__main__":
    setup_startup(True)
