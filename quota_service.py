"""
Antigravity Quota Service
Detects running language_server.exe process, retrieves CSRF token and dynamic port,
and fetches real-time quota data via RetrieveUserQuotaSummary and GetUserStatus APIs.
"""

import re
import datetime
import subprocess
import requests
import urllib3
import pythoncom
import win32com.client

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class QuotaService:
    def __init__(self):
        self.pid = None
        self.token = None
        self.active_port = None
        self.last_data = None
        self.last_fetch_time = None

    def find_language_server(self):
        """Finds language_server.exe PID and extracts --csrf_token."""
        # Method 1: WMI with pythoncom.CoInitialize()
        try:
            pythoncom.CoInitialize()
            try:
                wmi = win32com.client.GetObject('winmgmts:')
                procs = wmi.ExecQuery("SELECT ProcessId, CommandLine FROM Win32_Process WHERE Name = 'language_server.exe'")
                for p in procs:
                    cmd = p.CommandLine or ""
                    token_match = re.search(r'--csrf_token\s+([a-f0-9\-]+)', cmd)
                    if token_match:
                        self.pid = p.ProcessId
                        self.token = token_match.group(1)
                        return self.pid, self.token
            finally:
                pythoncom.CoUninitialize()
        except Exception:
            pass

        # Method 2: PowerShell CIM Fallback
        try:
            ps_cmd = 'Get-CimInstance Win32_Process -Filter "Name = \'language_server.exe\'" | Select-Object ProcessId, CommandLine | ConvertTo-Json'
            output = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps_cmd], text=True, stderr=subprocess.DEVNULL)
            import json
            data = json.loads(output)
            if isinstance(data, dict):
                data = [data]
            for item in data:
                cmd = item.get("CommandLine") or ""
                token_match = re.search(r'--csrf_token\s+([a-f0-9\-]+)', cmd)
                if token_match:
                    self.pid = item.get("ProcessId")
                    self.token = token_match.group(1)
                    return self.pid, self.token
        except Exception:
            pass

        self.pid = None
        self.token = None
        return None, None

    def get_listening_ports(self, pid):
        """Finds all TCP listening ports for the given PID."""
        if not pid:
            return []
        ports = []
        try:
            output = subprocess.check_output(f'netstat -ano | findstr {pid}', shell=True, text=True, stderr=subprocess.DEVNULL)
            for line in output.splitlines():
                parts = line.strip().split()
                if len(parts) >= 5 and parts[3] == "LISTENING" and parts[4] == str(pid):
                    addr = parts[1]
                    if ":" in addr:
                        try:
                            port = int(addr.split(":")[-1])
                            if port not in ports:
                                ports.append(port)
                        except ValueError:
                            pass
        except Exception:
            pass
        return ports

    def fetch_user_status(self):
        """Fetches quota summary and user account status."""
        if not self.pid or not self.token:
            self.find_language_server()
            if not self.pid or not self.token:
                return None, "未检测到 Antigravity 正在运行"

        headers = {
            "Content-Type": "application/json",
            "X-Codeium-Csrf-Token": self.token
        }

        ports_to_try = []
        if self.active_port:
            ports_to_try.append(self.active_port)
        
        discovered_ports = self.get_listening_ports(self.pid)
        for p in discovered_ports:
            if p not in ports_to_try:
                ports_to_try.append(p)

        if not ports_to_try:
            self.find_language_server()
            if self.pid:
                ports_to_try = self.get_listening_ports(self.pid)

        if not ports_to_try:
            return None, "未检测到服务端通信端口"

        quota_resp = None
        user_resp = None
        working_port = None

        with requests.Session() as session:
            session.trust_env = False
            for port in ports_to_try:
                try:
                    # 1. Fetch concise official Quota Summary
                    q_url = f"https://127.0.0.1:{port}/exa.language_server_pb.LanguageServerService/RetrieveUserQuotaSummary"
                    r = session.post(q_url, headers=headers, json={}, verify=False, timeout=3, allow_redirects=False)
                    if r.status_code == 200:
                        quota_resp = r.json()
                        working_port = port

                        # 2. Fetch User Account Info
                        u_url = f"https://127.0.0.1:{port}/exa.language_server_pb.LanguageServerService/GetUserStatus"
                        try:
                            ru = session.post(u_url, headers=headers, json={}, verify=False, timeout=3, allow_redirects=False)
                            if ru.status_code == 200:
                                user_resp = ru.json()
                        except Exception:
                            pass
                        break
                except Exception:
                    continue

        if not quota_resp:
            self.active_port = None
            self.pid = None
            self.token = None
            return None, "连接 Antigravity 接口失败 (请确认 IDE 处于活动状态)"

        self.active_port = working_port
        self.last_fetch_time = datetime.datetime.now()
        parsed = self.parse_summary(quota_resp, user_resp)
        self.last_data = parsed
        return parsed, None

    def parse_summary(self, quota_data, user_data):
        """Parses official quota groups into a clean, concise format."""
        email = "当前登录账户"
        plan_name = "Pro"
        prompt_credits = 0
        flow_credits = 0

        if user_data:
            us = user_data.get("userStatus", {})
            email = us.get("email", email)
            plan_name = us.get("planStatus", {}).get("planInfo", {}).get("planName", plan_name)
            prompt_credits = us.get("planStatus", {}).get("availablePromptCredits", 0)
            flow_credits = us.get("planStatus", {}).get("availableFlowCredits", 0)

        raw_groups = quota_data.get("response", {}).get("groups", [])
        now = datetime.datetime.now(datetime.timezone.utc)
        parsed_groups = []

        for g in raw_groups:
            display_name = g.get("displayName", "")
            desc = g.get("description", "")
            
            # Identify icon and clean name
            if "Gemini" in display_name:
                group_icon = "⚡"
                short_name = "Gemini 系列模型"
                sub_desc = "Gemini 3.8 / 3.7 / 3.1 Pro 等共享"
            else:
                group_icon = "🧠"
                short_name = "Claude & GPT 系列模型"
                sub_desc = "Claude Sonnet / Opus / GPT-OSS 共享"

            buckets = []
            for b in g.get("buckets", []):
                window = b.get("window", "")  # "5h" or "weekly"
                b_name = b.get("displayName", "")
                frac = float(b.get("remainingFraction", 1.0))
                pct = round(frac * 100, 1)
                reset_time_str = b.get("resetTime")
                
                # Format friendly countdown & local reset time
                countdown_str = ""
                reset_local_str = ""
                if reset_time_str:
                    try:
                        dt_utc = datetime.datetime.fromisoformat(reset_time_str.replace("Z", "+00:00"))
                        dt_local = dt_utc.astimezone()
                        diff = dt_utc - now

                        if window == "5h":
                            reset_local_str = dt_local.strftime("%H:%M")
                            if diff.total_seconds() > 0:
                                total_m = int(diff.total_seconds()) // 60
                                h = total_m // 60
                                m = total_m % 60
                                countdown_str = f"{h}小时{m}分" if h > 0 else f"{m}分钟"
                            else:
                                countdown_str = "已刷新"
                        else:  # weekly
                            reset_local_str = dt_local.strftime("%m-%d %H:%M")
                            if diff.total_seconds() > 0:
                                days = diff.days
                                hours = (diff.seconds // 3600)
                                countdown_str = f"{days}天{hours}小时" if days > 0 else f"{hours}小时"
                            else:
                                countdown_str = "已刷新"
                    except Exception:
                        pass

                is_5h = (window == "5h" or "Five Hour" in b_name)
                type_label = "5小时限额" if is_5h else "每周限额"
                
                buckets.append({
                    "window": window,
                    "type_label": type_label,
                    "raw_name": b_name,
                    "remaining_fraction": frac,
                    "remaining_percent": pct,
                    "reset_local": reset_local_str,
                    "countdown": countdown_str,
                    "reset_time_str": reset_time_str
                })

            # Ensure 5h comes first for quick glances
            buckets.sort(key=lambda x: 0 if x["window"] == "5h" else 1)

            parsed_groups.append({
                "icon": group_icon,
                "display_name": display_name,
                "short_name": short_name,
                "sub_desc": sub_desc,
                "buckets": buckets
            })

        return {
            "email": email,
            "plan_name": plan_name,
            "prompt_credits": prompt_credits,
            "flow_credits": flow_credits,
            "groups": parsed_groups,
            "fetch_time": self.last_fetch_time
        }


if __name__ == "__main__":
    service = QuotaService()
    res, err = service.fetch_user_status()
    if err:
        print("Error:", err)
    else:
        print(f"User: {res['email']} ({res['plan_name']})")
        for g in res["groups"]:
            print(f"{g['icon']} {g['short_name']} ({g['sub_desc']}):")
            for b in g["buckets"]:
                print(f"   [{b['type_label']}] {b['remaining_percent']}% | 重置于: {b['reset_local']} (还剩 {b['countdown']})")
