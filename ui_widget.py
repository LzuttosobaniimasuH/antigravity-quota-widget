"""
Antigravity Quota Widget UI
Concise, floating, always-on-top Windows desktop widget.
Displays the 2 official quota groups (Gemini Models & Claude/GPT Models)
with 5-Hour and Weekly limits.
"""

import os
import sys
import json
import ctypes
import threading
import tkinter as tk
import time

# Enable DPI awareness on Windows for ultra-crisp fonts and graphics
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

from quota_service import QuotaService

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

DEFAULT_CONFIG = {
    "x": -1,
    "y": 60,
    "topmost": True,
    "opacity": 0.96,
    "mode": "expanded",       # "mini" or "expanded"
    "refresh_interval": 30    # seconds
}

# Theme Palette (Deep Glass / Cyber Dark)
C_BG = "#10111a"            # Main Window Background
C_CARD = "#171926"          # Group Card Background
C_SUB_CARD = "#1f2233"      # Item Box inside Card
C_BORDER = "#25283d"        # Subtle Border
C_TEXT_MAIN = "#f8fafc"     # High-contrast white
C_TEXT_MUTED = "#94a3b8"    # Medium text
C_TEXT_HINT = "#64748b"     # Dim hint text
C_PRIMARY = "#6366f1"       # Indigo accent
C_CYAN = "#06b6d4"          # Cyan
C_SUCCESS = "#10b981"       # Emerald green (>60%)
C_WARNING = "#f59e0b"       # Amber (20~60%)
C_DANGER = "#ef4444"        # Red (<20%)
C_TRACK = "#2b2f42"         # Progress bar track background


class AntigravityQuotaApp:
    def __init__(self, root):
        self.root = root
        self.service = QuotaService()
        self.config = self.load_config()

        self.data = None
        self.error_msg = "正在连接 Antigravity 服务..."
        self.is_fetching = False

        self.drag_start_x = 0
        self.drag_start_y = 0
        self._last_window_size = (0, 0)
        self.stop_event = threading.Event()

        self.setup_window()
        self.build_ui()
        self.bind_events()

        # Start periodic background fetch thread
        self.start_periodic_refresh()

    def load_config(self):
        cfg = DEFAULT_CONFIG.copy()
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                    cfg.update(saved)
            except Exception:
                pass
        return cfg

    def save_config(self):
        try:
            self.config["x"] = self.root.winfo_x()
            self.config["y"] = self.root.winfo_y()
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def setup_window(self):
        self.root.title("Antigravity 额度监控")
        self.root.overrideredirect(True)  # Frameless for modern floating look
        self.root.attributes("-topmost", self.config.get("topmost", True))
        self.root.attributes("-alpha", self.config.get("opacity", 0.96))
        self.root.configure(bg=C_BG)

        # Set taskbar presence on Windows
        try:
            GWL_EXSTYLE = -20
            WS_EX_APPWINDOW = 0x00040000
            WS_EX_TOOLWINDOW = 0x00000080
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style = (style & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
        except Exception:
            pass

        # Calculate initial position
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        saved_x = self.config.get("x", -1)
        saved_y = self.config.get("y", 60)

        if saved_x < 0 or saved_x > screen_w - 100:
            saved_x = screen_w - 380  # Top-right corner
        if saved_y < 0 or saved_y > screen_h - 100:
            saved_y = 60

        self.root.geometry(f"+{saved_x}+{saved_y}")
        self.apply_round_corners()

    def apply_round_corners(self):
        """Applies smooth rounded corners to the frameless window on Windows."""
        try:
            self.root.update_idletasks()
            w = self.root.winfo_width()
            h = self.root.winfo_height()
            if w > 1 and h > 1:
                # Pill rounded for mini mode, 8-10px corner radius for expanded mode
                radius = 24 if self.config.get("mode") == "mini" else 18
                hwnd_child = self.root.winfo_id()
                hwnd_parent = ctypes.windll.user32.GetAncestor(hwnd_child, 2)
                
                # Optional DWM hint for Windows 11
                try:
                    pref = ctypes.c_int(2)  # DWMWCP_ROUND
                    ctypes.windll.dwmapi.DwmSetWindowAttribute(
                        hwnd_parent or hwnd_child, 33, ctypes.byref(pref), ctypes.sizeof(pref)
                    )
                except Exception:
                    pass

                # Native GDI region clipping (universal for Win10 & Win11)
                for h_wnd in set([hwnd_child, hwnd_parent]):
                    if h_wnd:
                        rgn = ctypes.windll.gdi32.CreateRoundRectRgn(0, 0, w + 1, h + 1, radius, radius)
                        ctypes.windll.user32.SetWindowRgn(h_wnd, rgn, True)
        except Exception:
            pass

    def build_ui(self):
        for widget in self.root.winfo_children():
            widget.destroy()

        mode = self.config.get("mode", "expanded")
        if mode == "mini":
            self.build_mini_ui()
        else:
            self.build_expanded_ui()

        self.root.update_idletasks()
        self.apply_round_corners()

    # -------------------------------------------------------------
    # 1. 极简胶囊模式 (MINI CAPSULE MODE)
    # -------------------------------------------------------------
    def build_mini_ui(self):
        border_frame = tk.Frame(self.root, bg=C_BORDER, padx=1, pady=1)
        border_frame.pack(fill=tk.BOTH, expand=True)

        inner = tk.Frame(border_frame, bg=C_CARD, padx=9, pady=5)
        inner.pack(fill=tk.BOTH, expand=True)
        self.inner_frame = inner

        # Title
        title_lbl = tk.Label(inner, text="⚡ AGY", font=("Segoe UI", 9, "bold"), fg=C_CYAN, bg=C_CARD, cursor="fleur")
        title_lbl.pack(side=tk.LEFT, padx=(0, 6))
        self.make_draggable(title_lbl)
        self.make_draggable(inner)

        if self.data and self.data.get("groups"):
            groups = self.data["groups"]
            gemini_g = next((g for g in groups if "Gemini" in g.get("display_name", "")), None)
            claude_g = next((g for g in groups if "Claude" in g.get("display_name", "")), None)

            # Gemini summary
            if gemini_g:
                b5 = next((b for b in gemini_g["buckets"] if b["window"] == "5h"), None)
                if b5:
                    pct = b5["remaining_percent"]
                    color = C_SUCCESS if pct >= 60 else (C_WARNING if pct >= 25 else C_DANGER)
                    rst = b5.get("countdown", "")
                    text = f"Gemini {pct:.0f}%" + (f" ({rst})" if rst else "")
                    lbl = tk.Label(inner, text=text, font=("Segoe UI", 8, "bold"), fg=color, bg=C_CARD, cursor="fleur")
                    lbl.pack(side=tk.LEFT, padx=(0, 6))
                    self.make_draggable(lbl)

            # Claude summary
            if claude_g:
                b5 = next((b for b in claude_g["buckets"] if b["window"] == "5h"), None)
                if b5:
                    pct = b5["remaining_percent"]
                    color = C_SUCCESS if pct >= 60 else (C_WARNING if pct >= 25 else C_DANGER)
                    lbl = tk.Label(inner, text=f"Claude & GPT {pct:.0f}%", font=("Segoe UI", 8, "bold"), fg=color, bg=C_CARD, cursor="fleur")
                    lbl.pack(side=tk.LEFT, padx=(0, 6))
                    self.make_draggable(lbl)
        else:
            msg = "刷新中..." if self.is_fetching else ("等待中..." if "等待" in self.error_msg else "未连接")
            status_lbl = tk.Label(inner, text=msg, font=("Segoe UI", 8), fg=C_WARNING, bg=C_CARD, cursor="fleur")
            status_lbl.pack(side=tk.LEFT, padx=(0, 6))
            self.make_draggable(status_lbl)

        # Right Controls
        btn_rf = tk.Label(inner, text="🔄", font=("Segoe UI", 8), fg=C_TEXT_HINT, bg=C_CARD, cursor="hand2")
        btn_rf.pack(side=tk.LEFT, padx=3)
        btn_rf.bind("<Button-1>", lambda e: self.trigger_manual_refresh())

        btn_exp = tk.Label(inner, text="⤢", font=("Segoe UI", 9, "bold"), fg=C_TEXT_HINT, bg=C_CARD, cursor="hand2")
        btn_exp.pack(side=tk.LEFT, padx=3)
        btn_exp.bind("<Button-1>", lambda e: self.toggle_view_mode())

        btn_close = tk.Label(inner, text="✕", font=("Segoe UI", 8), fg=C_TEXT_HINT, bg=C_CARD, cursor="hand2")
        btn_close.pack(side=tk.LEFT, padx=(2, 0))
        btn_close.bind("<Button-1>", lambda e: self.quit_app())

    # -------------------------------------------------------------
    # 2. 精简卡片模式 (EXPANDED CARD MODE - 官方两大分组)
    # -------------------------------------------------------------
    def build_expanded_ui(self):
        border_frame = tk.Frame(self.root, bg=C_BORDER, padx=1, pady=1)
        border_frame.pack(fill=tk.BOTH, expand=True)

        container = tk.Frame(border_frame, bg=C_BG, width=340)
        container.pack(fill=tk.BOTH, expand=True)
        self.inner_frame = container

        # --- Top Header ---
        header = tk.Frame(container, bg=C_BG, padx=12, pady=9)
        header.pack(fill=tk.X)
        self.make_draggable(header)
        header.bind("<Double-Button-1>", lambda e: self.toggle_view_mode())

        status_color = C_SUCCESS if self.data else (C_WARNING if self.is_fetching else C_DANGER)
        dot_canvas = tk.Canvas(header, width=8, height=8, bg=C_BG, bd=0, highlightthickness=0)
        dot_canvas.pack(side=tk.LEFT, padx=(0, 7), pady=3)
        dot_canvas.create_oval(1, 1, 7, 7, fill=status_color, width=0)

        app_title = tk.Label(header, text="Antigravity 额度监控", font=("Segoe UI", 9, "bold"), fg=C_TEXT_MAIN, bg=C_BG)
        app_title.pack(side=tk.LEFT)
        self.make_draggable(app_title)

        # Header Buttons (Pin, Mini, Close)
        actions = tk.Frame(header, bg=C_BG)
        actions.pack(side=tk.RIGHT)

        pin_color = C_CYAN if self.config.get("topmost", True) else C_TEXT_HINT
        btn_pin = tk.Label(actions, text="📌", font=("Segoe UI", 9), fg=pin_color, bg=C_BG, cursor="hand2")
        btn_pin.pack(side=tk.LEFT, padx=4)
        btn_pin.bind("<Button-1>", lambda e: self.toggle_topmost())

        btn_mini = tk.Label(actions, text="—", font=("Segoe UI", 9, "bold"), fg=C_TEXT_MUTED, bg=C_BG, cursor="hand2")
        btn_mini.pack(side=tk.LEFT, padx=4)
        btn_mini.bind("<Button-1>", lambda e: self.toggle_view_mode())

        btn_close = tk.Label(actions, text="✕", font=("Segoe UI", 9), fg=C_TEXT_MUTED, bg=C_BG, cursor="hand2")
        btn_close.pack(side=tk.LEFT, padx=(4, 0))
        btn_close.bind("<Button-1>", lambda e: self.quit_app())

        # --- User Info Banner ---
        user_card = tk.Frame(container, bg=C_CARD, padx=10, pady=6)
        user_card.pack(fill=tk.X, padx=12, pady=(0, 8))

        if self.data:
            plan = self.data.get("plan_name", "Free").upper()
            email = self.data.get("email", "")

            user_row = tk.Frame(user_card, bg=C_CARD)
            user_row.pack(fill=tk.X)

            badge = tk.Label(user_row, text=f" {plan} ", font=("Segoe UI", 7, "bold"), fg="#ffffff", bg=C_PRIMARY, padx=3, pady=1)
            badge.pack(side=tk.LEFT, padx=(0, 6))

            email_lbl = tk.Label(user_row, text=email, font=("Segoe UI", 8), fg=C_TEXT_MUTED, bg=C_CARD)
            email_lbl.pack(side=tk.LEFT)
        else:
            msg = self.error_msg or "正在连接 Antigravity 本地语言服务..."
            conn_lbl = tk.Label(user_card, text=msg, font=("Segoe UI", 8), fg=C_WARNING, bg=C_CARD)
            conn_lbl.pack(anchor="w")

        # --- The 2 Official Groups ---
        if self.data and self.data.get("groups"):
            groups = self.data["groups"]
            for g in groups:
                self.create_group_card(container, g)
        else:
            empty_box = tk.Frame(container, bg=C_BG, pady=20)
            empty_box.pack(fill=tk.X)
            tk.Label(empty_box, text="等待获取配额数据...", font=("Segoe UI", 8), fg=C_TEXT_HINT, bg=C_BG).pack()

        # --- Footer ---
        footer = tk.Frame(container, bg=C_BG, padx=12, pady=8)
        footer.pack(fill=tk.X, side=tk.BOTTOM)

        update_time_str = ""
        if self.data and self.data.get("fetch_time"):
            update_time_str = self.data["fetch_time"].strftime("%H:%M:%S")
            time_display = f"更新于 {update_time_str}"
        else:
            time_display = "等待数据中"

        footer_lbl = tk.Label(footer, text=time_display, font=("Segoe UI", 7), fg=C_TEXT_HINT, bg=C_BG)
        footer_lbl.pack(side=tk.LEFT)

        rf_text = "刷新中..." if self.is_fetching else "🔄 刷新"
        btn_rf = tk.Label(footer, text=rf_text, font=("Segoe UI", 7), fg=C_CYAN, bg=C_BG, cursor="hand2")
        btn_rf.pack(side=tk.RIGHT)
        btn_rf.bind("<Button-1>", lambda e: self.trigger_manual_refresh())

    def create_group_card(self, parent, g):
        card = tk.Frame(parent, bg=C_CARD, padx=10, pady=8)
        card.pack(fill=tk.X, padx=12, pady=(0, 8))

        # Group Title Header
        header_row = tk.Frame(card, bg=C_CARD)
        header_row.pack(fill=tk.X, pady=(0, 6))

        title_lbl = tk.Label(header_row, text=f"{g['icon']} {g['display_name']}", font=("Segoe UI", 8, "bold"), fg=C_TEXT_MAIN, bg=C_CARD)
        title_lbl.pack(side=tk.LEFT)

        sub_lbl = tk.Label(header_row, text=g.get("sub_desc", ""), font=("Segoe UI", 7), fg=C_TEXT_HINT, bg=C_CARD)
        sub_lbl.pack(side=tk.RIGHT)

        # Buckets (5h limit & weekly limit)
        for b in g.get("buckets", []):
            self.create_bucket_row(card, b)

    def create_bucket_row(self, parent, b):
        row_frame = tk.Frame(parent, bg=C_SUB_CARD, padx=8, pady=5)
        row_frame.pack(fill=tk.X, pady=2)

        # Top row: Limit Type + Percentage
        top_row = tk.Frame(row_frame, bg=C_SUB_CARD)
        top_row.pack(fill=tk.X)

        name_lbl = tk.Label(top_row, text=b["type_label"], font=("Segoe UI", 8), fg=C_TEXT_MUTED, bg=C_SUB_CARD)
        name_lbl.pack(side=tk.LEFT)

        pct = b["remaining_percent"]
        frac = b["remaining_fraction"]

        # Color based on percentage
        if pct >= 60:
            pct_color = C_SUCCESS
        elif pct >= 25:
            pct_color = C_WARNING
        else:
            pct_color = C_DANGER

        pct_lbl = tk.Label(top_row, text=f"{pct:.0f}%", font=("Segoe UI", 8, "bold"), fg=pct_color, bg=C_SUB_CARD)
        pct_lbl.pack(side=tk.RIGHT)

        # Smooth Progress Bar
        bar_canvas = tk.Canvas(row_frame, height=4, bg=C_TRACK, bd=0, highlightthickness=0)
        bar_canvas.pack(fill=tk.X, pady=(4, 3))

        def draw_bar(event=None):
            w = bar_canvas.winfo_width()
            bar_canvas.delete("all")
            if w > 1:
                fill_w = max(2, int(w * min(1.0, max(0.0, frac))))
                bar_canvas.create_rectangle(0, 0, fill_w, 4, fill=pct_color, width=0)

        bar_canvas.bind("<Configure>", draw_bar)

        # Bottom row: Countdown & Reset Info
        countdown = b.get("countdown", "")
        reset_local = b.get("reset_local", "")
        
        if countdown:
            if b["window"] == "5h":
                info_text = f"⏳ {countdown}后重置 ({reset_local})"
            else:
                info_text = f"⏳ {countdown}后完全刷新 ({reset_local})"
        else:
            info_text = "配额充足"

        info_lbl = tk.Label(row_frame, text=info_text, font=("Segoe UI", 7), fg=C_TEXT_HINT, bg=C_SUB_CARD)
        info_lbl.pack(anchor="w")

    # -------------------------------------------------------------
    # EVENT BINDINGS & DRAGGING
    # -------------------------------------------------------------
    def bind_events(self):
        self.make_draggable(self.inner_frame)
        self.root.bind("<Button-3>", self.show_context_menu)
        self.root.bind("<Configure>", self.on_configure)

    def on_configure(self, event):
        if event.widget == self.root:
            new_size = (event.width, event.height)
            if new_size != self._last_window_size and event.width > 1 and event.height > 1:
                self._last_window_size = new_size
                self.apply_round_corners()

    def make_draggable(self, widget):
        widget.bind("<ButtonPress-1>", self.on_drag_start)
        widget.bind("<B1-Motion>", self.on_drag_motion)
        widget.bind("<ButtonRelease-1>", self.on_drag_end)

    def on_drag_start(self, event):
        self.drag_start_x = event.x_root - self.root.winfo_x()
        self.drag_start_y = event.y_root - self.root.winfo_y()

    def on_drag_motion(self, event):
        new_x = event.x_root - self.drag_start_x
        new_y = event.y_root - self.drag_start_y
        self.root.geometry(f"+{new_x}+{new_y}")

    def on_drag_end(self, event):
        self.save_config()

    # -------------------------------------------------------------
    # ACTIONS & CONTROLS
    # -------------------------------------------------------------
    def toggle_topmost(self):
        cur = self.config.get("topmost", True)
        new_val = not cur
        self.config["topmost"] = new_val
        self.root.attributes("-topmost", new_val)
        self.save_config()
        self.build_ui()

    def toggle_view_mode(self):
        cur = self.config.get("mode", "expanded")
        self.config["mode"] = "mini" if cur == "expanded" else "expanded"
        self.save_config()
        self.build_ui()

    def set_opacity(self, alpha):
        self.config["opacity"] = alpha
        self.root.attributes("-alpha", alpha)
        self.save_config()

    def set_refresh_interval(self, secs):
        self.config["refresh_interval"] = secs
        self.save_config()
        self.build_ui()

    def show_context_menu(self, event):
        menu = tk.Menu(self.root, tearoff=0, bg=C_CARD, fg=C_TEXT_MAIN, activebackground=C_PRIMARY, activeforeground="#ffffff")
        menu.add_command(label="🔄 立即刷新配额", command=self.trigger_manual_refresh)

        mode_text = "🔲 展开详细卡片" if self.config.get("mode") == "mini" else "🔲 折叠为极简胶囊"
        menu.add_command(label=mode_text, command=self.toggle_view_mode)

        pin_text = "📌 取消置顶" if self.config.get("topmost", True) else "📌 开启置顶"
        menu.add_command(label=pin_text, command=self.toggle_topmost)

        menu.add_separator()

        # Opacity submenu
        op_menu = tk.Menu(menu, tearoff=0, bg=C_CARD, fg=C_TEXT_MAIN, activebackground=C_PRIMARY, activeforeground="#ffffff")
        op_menu.add_command(label="100% 不透明", command=lambda: self.set_opacity(1.0))
        op_menu.add_command(label="96% 微透 (推荐)", command=lambda: self.set_opacity(0.96))
        op_menu.add_command(label="85% 半透明", command=lambda: self.set_opacity(0.85))
        op_menu.add_command(label="70% 通透", command=lambda: self.set_opacity(0.70))
        menu.add_cascade(label="🌓 窗口透明度", menu=op_menu)

        # Refresh interval submenu
        rate_menu = tk.Menu(menu, tearoff=0, bg=C_CARD, fg=C_TEXT_MAIN, activebackground=C_PRIMARY, activeforeground="#ffffff")
        rate_menu.add_command(label="15 秒刷新", command=lambda: self.set_refresh_interval(15))
        rate_menu.add_command(label="30 秒刷新 (默认)", command=lambda: self.set_refresh_interval(30))
        rate_menu.add_command(label="60 秒刷新", command=lambda: self.set_refresh_interval(60))
        menu.add_cascade(label="⏱️ 刷新频率", menu=rate_menu)

        menu.add_separator()
        menu.add_command(label="❌ 退出监控", command=self.quit_app)

        menu.post(event.x_root, event.y_root)

    # -------------------------------------------------------------
    # BACKGROUND FETCH & TIMER
    # -------------------------------------------------------------
    def start_periodic_refresh(self):
        def loop():
            while not self.stop_event.is_set():
                self.do_fetch()
                interval = 5 if not self.data else self.config.get("refresh_interval", 30)
                for _ in range(int(interval * 2)):
                    if self.stop_event.is_set():
                        break
                    time.sleep(0.5)

        t = threading.Thread(target=loop, daemon=True)
        t.start()

    def trigger_manual_refresh(self):
        if self.is_fetching:
            return
        threading.Thread(target=self.do_fetch, daemon=True).start()

    def do_fetch(self):
        self.is_fetching = True
        res, err = self.service.fetch_user_status()
        self.data = res
        self.error_msg = err
        self.is_fetching = False
        self.root.after(0, self.on_fetch_completed)

    def on_fetch_completed(self):
        self.build_ui()

    def quit_app(self):
        self.save_config()
        self.stop_event.set()
        self.root.destroy()
        sys.exit(0)


def run():
    root = tk.Tk()
    app = AntigravityQuotaApp(root)
    root.mainloop()


if __name__ == "__main__":
    run()
