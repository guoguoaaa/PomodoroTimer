#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
番茄钟 (Pomodoro Timer) - 桌面专注工具
作者: Claude Code
日期: 2026-06-03
"""

import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
import platform

# ============================================================
# 配置
# ============================================================
CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".pomodoro_config.json")

DEFAULT_CONFIG = {
    "work_minutes": 25,
    "short_break_minutes": 5,
    "long_break_minutes": 15,
    "sessions_before_long_break": 4,
    "auto_start_break": True,
    "auto_start_work": False,
    "sound_enabled": True,
    "theme": "auto",  # auto / dark / light
}

THEME_COLORS = {
    "work": {
        "bg": "#F7F2EC", "fg": "#6F655E", "accent": "#C65A4A",
        "bg_20": "#C65A4A", "bg_30": "#F8DCCF",
        "divider": "#E5D0DA", "muted": "#9E958D",
    },
    "short_break": {
        "bg": "#F7F2EC", "fg": "#6F655E", "accent": "#5B9E8E",
        "bg_20": "#5B9E8E", "bg_30": "#D4E8E3",
        "divider": "#E5D0DA", "muted": "#9E958D",
    },
    "long_break": {
        "bg": "#F7F2EC", "fg": "#6F655E", "accent": "#7B8DB5",
        "bg_20": "#7B8DB5", "bg_30": "#DCE0EA",
        "divider": "#E5D0DA", "muted": "#9E958D",
    },
}

# ============================================================
# 工具函数
# ============================================================
def load_config():
    """加载配置文件"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config = json.load(f)
            # 合并默认值
            for k, v in DEFAULT_CONFIG.items():
                if k not in config:
                    config[k] = v
            return config
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()

def save_config(config):
    """保存配置文件"""
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def play_sound(sound_type="complete"):
    """播放提示音（跨平台）"""
    try:
        system = platform.system()
        if system == "Windows":
            import winsound
            if sound_type == "complete":
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
            elif sound_type == "tick":
                winsound.Beep(800, 100)
        elif system == "Darwin":  # macOS
            os.system(f'afplay /System/Library/Sounds/Glass.aiff')
        else:  # Linux
            os.system('paplay /usr/share/sounds/freedesktop/stereo/bell.ogg 2>/dev/null || echo -e "\\a"')
    except Exception:
        pass

# ============================================================
# 自定义控件
# ============================================================
class CircularTimer(tk.Canvas):
    """圆形进度条计时器"""

    def __init__(self, parent, size=280, **kwargs):
        super().__init__(parent, width=size, height=size,
                         highlightthickness=0, bg=kwargs.pop("bg", "#F7F2EC"),
                         **kwargs)
        self.size = size
        self.center = size // 2
        self.radius = size // 2 - 12
        self.line_width = 8
        self.progress = 1.0  # 1.0 = 满，0 = 空

        # 背景圆环
        self.bg_circle = self.create_oval(
            self.center - self.radius, self.center - self.radius,
            self.center + self.radius, self.center + self.radius,
            outline="#EAE3DB", width=self.line_width,
        )
        # 进度圆环
        self.progress_circle = self.create_arc(
            self.center - self.radius, self.center - self.radius,
            self.center + self.radius, self.center + self.radius,
            start=90, extent=0, style="arc",
            outline="#C65A4A", width=self.line_width,
        )
        # 时间文字
        self.time_text = self.create_text(
            self.center, self.center - 8,
            text="25:00", font=("Segoe UI", 42, "bold"),
            fill="#6F655E",
        )
        # 状态标签
        self.label_text = self.create_text(
            self.center, self.center + 42,
            text="准备开始", font=("Segoe UI", 13),
            fill="#6F655E",
        )
        self.set_progress(1.0)

    def set_progress(self, progress):
        """设置进度 (0.0 ~ 1.0)"""
        self.progress = max(0.0, min(1.0, progress))
        extent = 360 * self.progress
        self.itemconfig(self.progress_circle, extent=-extent)

    def set_time(self, minutes, seconds):
        """更新时间显示"""
        self.itemconfig(self.time_text, text=f"{minutes:02d}:{seconds:02d}")

    def set_label(self, text):
        """设置状态标签"""
        self.itemconfig(self.label_text, text=text)

    def update_colors(self, bg, accent):
        """更新颜色（接受背景色和强调色）"""
        self.configure(bg=bg)
        self.itemconfig(self.bg_circle, outline=bg)
        self.itemconfig(self.progress_circle, outline=accent)
        self.itemconfig(self.time_text, fill="#6F655E")
        self.itemconfig(self.label_text, fill="#6F655E")

class TaskInput(tk.Frame):
    """任务输入框"""

    def __init__(self, parent, callback, **kwargs):
        super().__init__(parent, **kwargs)
        self.callback = callback

        self.var = tk.StringVar()
        self.entry = ttk.Entry(
            self, textvariable=self.var,
            font=("Segoe UI", 14), style="Task.TEntry",
        )
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.entry.bind("<Return>", self._on_submit)

        self.add_btn = tk.Button(
            self, text="+ 添加任务", command=self._on_submit,
            font=("Segoe UI", 10), bg="#C65A4A", fg="white",
            activebackground="#9B4538", activeforeground="white",
            relief=tk.FLAT, cursor="hand2", padx=12, pady=4,
        )
        self.add_btn.pack(side=tk.LEFT)

    def _on_submit(self, event=None):
        text = self.var.get().strip()
        if text:
            self.callback(text)
            self.var.set("")

class TaskList(tk.Frame):
    """任务列表"""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.tasks = []
        self.task_widgets = []

        # 标题
        self.header = tk.Label(
            self, text="📋 任务列表",
            font=("Segoe UI", 12, "bold"), fg="#C65A4A",
            bg=kwargs.get("bg", "#F7F2EC"),
        )
        self.header.pack(anchor=tk.W, pady=(0, 8))

        self.list_frame = tk.Frame(self, bg=kwargs.get("bg", "#F7F2EC"))
        self.list_frame.pack(fill=tk.BOTH, expand=True)

        self.empty_label = tk.Label(
            self.list_frame, text="暂无任务，上方添加一个吧",
            font=("Segoe UI", 11), fg="#9E958D",
            bg=kwargs.get("bg", "#F7F2EC"),
        )
        self.empty_label.pack(pady=20)

    def add_task(self, text):
        self.empty_label.pack_forget()
        task_frame = tk.Frame(self.list_frame, bg="#D9D2CC", pady=4, padx=8)
        task_frame.pack(fill=tk.X, pady=2)

        var = tk.BooleanVar()
        cb = tk.Checkbutton(
            task_frame, variable=var, bg="#D9D2CC", fg="white",
            activebackground="#C4BDB7", selectcolor="#F7F2EC",
            relief=tk.FLAT, borderwidth=0,
        )
        cb.pack(side=tk.LEFT, padx=(0, 8))

        label = tk.Label(
            task_frame, text=text, font=("Segoe UI", 12),
            fg="white", bg="#D9D2CC", anchor=tk.W,
        )
        label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        del_btn = tk.Label(
            task_frame, text="✕", font=("Segoe UI", 12),
            fg="#9E958D", bg="#D9D2CC", cursor="hand2", padx=6,
        )
        del_btn.pack(side=tk.RIGHT)
        del_btn.bind("<Button-1>", lambda e: self._delete_task(task_frame))

        self.tasks.append({"text": text, "var": var, "done": False})
        self.task_widgets.append(task_frame)

    def _delete_task(self, frame):
        frame.destroy()
        self.task_widgets = [w for w in self.task_widgets if w.winfo_exists()]
        if not self.task_widgets:
            self.empty_label.pack(pady=20)

# ============================================================
# 主应用
# ============================================================
class PomodoroApp:
    def __init__(self):
        self.config = load_config()
        self.root = tk.Tk()
        self.root.title("🍅 番茄钟")
        self.root.geometry("420x620")
        self.root.minsize(400, 600)
        self.root.configure(bg="#F7F2EC")
        # 居中显示
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - 420) // 2
        y = (self.root.winfo_screenheight() - 620) // 2
        self.root.geometry(f"420x620+{x}+{y}")

        # 状态变量
        self.current_mode = "work"  # work / short_break / long_break
        self.is_running = False
        self.total_seconds = self._mode_seconds("work", self.config)
        self.remaining_seconds = self.total_seconds
        self.completed_sessions = 0
        self.timer_job = None

        self._setup_styles()
        self._build_ui()
        self._apply_theme("work")

    # ----------------------------------------------------------
    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Task.TEntry",
            fieldbackground="#F1E8E0", foreground="#6F655E",
            bordercolor="#D9D2CC", lightcolor="#D9D2CC",
            darkcolor="#D9D2CC",
        )
        style.map(
            "Task.TEntry",
            fieldbackground=[("focus", "#F8DCCF")],
        )

        # 通用按钮样式
        self.btn_style = {
            "font": ("Segoe UI", 12, "bold"),
            "relief": tk.FLAT,
            "cursor": "hand2",
            "bd": 0,
            "padx": 20,
            "pady": 10,
        }

    @staticmethod
    def _secondary_btn(parent, text, padx, command):
        return tk.Button(parent, text=text, command=command,
                         font=("Segoe UI", 13),
                         bg="#D9D2CC", fg="#6F655E",
                         activebackground="#C4BDB7", activeforeground="#6F655E",
                         relief=tk.FLAT, cursor="hand2",
                         padx=padx, pady=10)

    # ----------------------------------------------------------
    def _build_ui(self):
        # === 顶部模式切换栏 ===
        top_bar = tk.Frame(self.root, bg="#F7F2EC")
        top_bar.pack(fill=tk.X, pady=10, padx=16)

        self.mode_buttons = {}
        modes = [
            ("work", "🍅 专注"),
            ("short_break", "☕ 短休息"),
            ("long_break", "🌴 长休息"),
        ]
        for mode, label in modes:
            btn = tk.Label(
                top_bar, text=label, font=("Segoe UI", 11, "bold"),
                bg="#EAE3DB", fg="#6F655E", padx=16, pady=6,
                cursor="hand2",
            )
            btn.pack(side=tk.LEFT, padx=3)
            btn.bind("<Button-1>", lambda e, m=mode: self._switch_mode(m))
            self.mode_buttons[mode] = btn

        self._highlight_mode_btn("work")

        # === 圆形计时器 ===
        self.timer = CircularTimer(self.root, size=260, bg="#F7F2EC")
        self.timer.pack(pady=10)

        # === 控制按钮 ===
        ctrl_frame = tk.Frame(self.root, bg="#F7F2EC")
        ctrl_frame.pack(pady=8)

        self.start_btn = tk.Button(
            ctrl_frame, text="▶ 开始",
            command=self._toggle_timer,
            font=("Segoe UI", 13, "bold"),
            bg="white", fg="#C65A4A",
            activebackground="#F1E8E0", activeforeground="#C65A4A",
            relief=tk.FLAT, cursor="hand2",
            padx=32, pady=10,
        )
        self.start_btn.pack(side=tk.LEFT, padx=6)

        self.reset_btn = self._secondary_btn(ctrl_frame, "↺ 重置", 20, self._reset_timer)
        self.reset_btn.pack(side=tk.LEFT, padx=6)

        # skip 按钮
        self.skip_btn = self._secondary_btn(ctrl_frame, "跳过 →", 16, self._skip_session)
        self.skip_btn.pack(side=tk.LEFT, padx=6)

        # === 完成轮次指示器 ===
        self.session_frame = tk.Frame(self.root, bg="#F7F2EC")
        self.session_frame.pack(pady=(4, 0))
        self.session_dots = []
        for i in range(4):
            dot = tk.Canvas(self.session_frame, width=14, height=14,
                            highlightthickness=0, bg="#F7F2EC")
            dot.pack(side=tk.LEFT, padx=4)
            dot.create_oval(2, 2, 12, 12, fill="#EAE3DB", outline="")
            self.session_dots.append(dot)

        # === 任务区 ===
        task_container = tk.Frame(self.root, bg="#F7F2EC")
        task_container.pack(fill=tk.BOTH, expand=True, padx=16, pady=(12, 8))

        self.task_input = TaskInput(task_container, self._add_task, bg="#F7F2EC")
        self.task_input.pack(fill=tk.X, pady=(0, 10))

        self.task_list = TaskList(task_container, bg="#F7F2EC")
        self.task_list.pack(fill=tk.BOTH, expand=True)

        # === 底部设置按钮 ===
        bottom_bar = tk.Frame(self.root, bg="#F7F2EC")
        bottom_bar.pack(fill=tk.X, padx=16, pady=(0, 12))

        settings_btn = tk.Label(
            bottom_bar, text="⚙ 设置", font=("Segoe UI", 10),
            bg="#F7F2EC", fg="#9E958D", cursor="hand2",
        )
        settings_btn.pack(side=tk.RIGHT)
        settings_btn.bind("<Button-1>", self._open_settings)

        # 统计标签
        self.stats_label = tk.Label(
            bottom_bar, text="已完成 0 个番茄",
            font=("Segoe UI", 10), bg="#F7F2EC", fg="#9E958D",
        )
        self.stats_label.pack(side=tk.LEFT)

    @staticmethod
    def _mode_seconds(mode, config):
        key = {"work": "work_minutes",
               "short_break": "short_break_minutes",
               "long_break": "long_break_minutes"}[mode]
        return config[key] * 60

    @staticmethod
    def _mode_label(mode):
        return {"work": "专注中...",
                "short_break": "短休息中",
                "long_break": "长休息中"}[mode]

    def _highlight_mode_btn(self, mode):
        for m, btn in self.mode_buttons.items():
            if m == mode:
                btn.configure(bg="white", fg=THEME_COLORS[mode]["accent"])
            else:
                btn.configure(bg="#EAE3DB", fg="#6F655E")

    def _apply_theme(self, mode):
        colors = THEME_COLORS[mode]
        self.current_mode = mode

        self.timer.update_colors(colors["bg"], colors["accent"])
        self._highlight_mode_btn(mode)
        self.task_input.configure(bg=colors["bg"])
        self.task_list.configure(bg=colors["bg"])
        self.task_list.header.configure(bg=colors["bg"], fg=colors["accent"])
        self.task_list.empty_label.configure(bg=colors["bg"], fg="#9E958D")
        self.session_frame.configure(bg=colors["bg"])
        for dot in self.session_dots:
            dot.configure(bg=colors["bg"])

        self.root.configure(bg=colors["bg"])
        self.task_input.add_btn.configure(
            bg=colors["accent"], fg="white",
            activebackground=colors["bg_30"],
        )

        # 更新 start 按钮颜色
        self.start_btn.configure(fg=colors["accent"])

        # 更新任务项背景色
        for widget in self.task_list.task_widgets:
            widget.configure(bg="#D9D2CC")
            for child in widget.winfo_children():
                try:
                    if isinstance(child, tk.Checkbutton):
                        child.configure(bg="#D9D2CC", selectcolor="#F7F2EC",
                                        activebackground="#C4BDB7")
                    else:
                        child.configure(bg="#D9D2CC")
                except Exception:
                    pass

    # ----------------------------------------------------------
    def _switch_mode(self, mode):
        if mode == self.current_mode and self.remaining_seconds == self.total_seconds:
            return
        self._stop_timer()
        self.current_mode = mode
        self.total_seconds = self._mode_seconds(mode, self.config)
        self.remaining_seconds = self.total_seconds
        self._update_display()
        self._apply_theme(mode)

    # ----------------------------------------------------------
    def _toggle_timer(self):
        if self.is_running:
            self._stop_timer()
        else:
            self._start_timer()

    def _start_timer(self):
        self.is_running = True
        self.start_btn.config(text="⏸ 暂停")
        self._tick()

    def _stop_timer(self):
        self.is_running = False
        self.start_btn.config(text="▶ 开始")
        if self.timer_job:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None

    def _reset_timer(self):
        self._stop_timer()
        self.total_seconds = self._mode_seconds(self.current_mode, self.config)
        self.remaining_seconds = self.total_seconds
        self._update_display()

    def _skip_session(self):
        self._on_session_complete(skipped=True)

    # ----------------------------------------------------------
    def _tick(self):
        if not self.is_running:
            return
        self.remaining_seconds -= 1
        if self.remaining_seconds <= 0:
            self.remaining_seconds = 0
            self._update_display()
            self._on_session_complete()
            return
        self._update_display()
        self.timer_job = self.root.after(1000, self._tick)

    def _update_display(self):
        mins, secs = divmod(self.remaining_seconds, 60)
        self.timer.set_time(mins, secs)

        # 进度
        if self.total_seconds > 0:
            progress = self.remaining_seconds / self.total_seconds
        else:
            progress = 0
        self.timer.set_progress(progress)

        # 标签
        self.timer.set_label(self._mode_label(self.current_mode))

        # 更新窗口标题
        self.root.title(f"🍅 {mins:02d}:{secs:02d} - 番茄钟")

    def _update_session_dots(self):
        n = self.config["sessions_before_long_break"]
        accent = THEME_COLORS["work"]["accent"]
        for i, dot in enumerate(self.session_dots):
            if i < self.completed_sessions % n:
                color = accent
            elif i == self.completed_sessions % n and self.current_mode == "work":
                color = "white"
            else:
                color = "#EAE3DB"
            dot.itemconfig(1, fill=color)

    # ----------------------------------------------------------
    def _on_session_complete(self, skipped=False):
        self._stop_timer()
        play_sound("complete")

        if self.current_mode == "work":
            self.completed_sessions += 1
            self.stats_label.config(
                text=f"已完成 {self.completed_sessions} 个番茄 🎉"
            )
            self._update_session_dots()

            # 判断下一个休息类型
            n = self.config["sessions_before_long_break"]
            if self.completed_sessions % n == 0:
                next_mode = "long_break"
                msg = "🎉 太棒了！完成了 4 个番茄钟，来一次长休息吧！"
            else:
                next_mode = "short_break"
                msg = "✅ 完成一个番茄！休息一下吧"

            if not skipped:
                messagebox.showinfo("时间到！", msg)

            if self.config["auto_start_break"]:
                self._switch_mode(next_mode)
                self._start_timer()
            else:
                self._switch_mode(next_mode)

        else:  # 休息结束
            if not skipped:
                messagebox.showinfo("休息结束", "⏰ 休息结束，准备开始专注吧！")
            self._switch_mode("work")
            if self.config["auto_start_work"]:
                self._start_timer()

    # ----------------------------------------------------------
    def _add_task(self, text):
        self.task_list.add_task(text)

    # ----------------------------------------------------------
    def _open_settings(self, event=None):
        """设置对话框"""
        dialog = tk.Toplevel(self.root)
        dialog.title("⚙ 设置")
        dialog.geometry("360x420")
        dialog.configure(bg="#F7F2EC")
        dialog.transient(self.root)
        dialog.grab_set()
        # 居中
        dialog.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - 360) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - 420) // 2
        dialog.geometry(f"360x420+{x}+{y}")

        pad = {"padx": 20, "pady": 8}

        tk.Label(dialog, text="⚙ 番茄钟设置", font=("Segoe UI", 16, "bold"),
                 bg="#F7F2EC", fg="#C65A4A").pack(pady=(16, 12))

        def make_spinrow(label_text, var, from_, to, increment=1):
            row = tk.Frame(dialog, bg="#F7F2EC")
            row.pack(fill=tk.X, **pad)
            tk.Label(row, text=label_text, font=("Segoe UI", 11),
                     bg="#F7F2EC", fg="#6F655E").pack(side=tk.LEFT)
            spin = ttk.Spinbox(row, from_=from_, to=to, increment=increment,
                               textvariable=var, width=8,
                               font=("Segoe UI", 11))
            spin.pack(side=tk.RIGHT)
            tk.Label(row, text=" 分钟", font=("Segoe UI", 11),
                     bg="#F7F2EC", fg="#6F655E").pack(side=tk.RIGHT)

        v_work = tk.IntVar(value=self.config["work_minutes"])
        v_short = tk.IntVar(value=self.config["short_break_minutes"])
        v_long = tk.IntVar(value=self.config["long_break_minutes"])
        v_sessions = tk.IntVar(value=self.config["sessions_before_long_break"])
        v_auto_break = tk.BooleanVar(value=self.config["auto_start_break"])
        v_auto_work = tk.BooleanVar(value=self.config["auto_start_work"])
        v_sound = tk.BooleanVar(value=self.config["sound_enabled"])

        make_spinrow("🍅 专注时长", v_work, 1, 60)
        make_spinrow("☕ 短休息", v_short, 1, 30)
        make_spinrow("🌴 长休息", v_long, 1, 60)
        make_spinrow("🔄 每几次后长休息", v_sessions, 2, 10)

        # 复选框
        for label, var in [
            ("自动开始休息", v_auto_break),
            ("自动开始专注", v_auto_work),
            ("提示音", v_sound),
        ]:
            row = tk.Frame(dialog, bg="#F7F2EC")
            row.pack(fill=tk.X, **pad)
            tk.Checkbutton(
                row, text=label, variable=var,
                bg="#F7F2EC", fg="#6F655E", activebackground="#F7F2EC",
                activeforeground="#6F655E", selectcolor="#F1E8E0",
                font=("Segoe UI", 11),
            ).pack(anchor=tk.W)

        # 按钮
        btn_frame = tk.Frame(dialog, bg="#F7F2EC")
        btn_frame.pack(pady=16)

        def on_save():
            self.config["work_minutes"] = v_work.get()
            self.config["short_break_minutes"] = v_short.get()
            self.config["long_break_minutes"] = v_long.get()
            self.config["sessions_before_long_break"] = v_sessions.get()
            self.config["auto_start_break"] = v_auto_break.get()
            self.config["auto_start_work"] = v_auto_work.get()
            self.config["sound_enabled"] = v_sound.get()
            save_config(self.config)
            # 刷新当前时长
            self._reset_timer()
            dialog.destroy()

        def on_cancel():
            dialog.destroy()

        tk.Button(btn_frame, text="保存", command=on_save,
                  font=("Segoe UI", 12, "bold"),
                  bg="#C65A4A", fg="white",
                  activebackground="#9B4538", activeforeground="white",
                  relief=tk.FLAT, cursor="hand2",
                  padx=32, pady=8).pack(side=tk.LEFT, padx=6)

        tk.Button(btn_frame, text="取消", command=on_cancel,
                  font=("Segoe UI", 12),
                  bg="#D9D2CC", fg="#6F655E",
                  activebackground="#C4BDB7", activeforeground="#6F655E",
                  relief=tk.FLAT, cursor="hand2",
                  padx=24, pady=8).pack(side=tk.LEFT, padx=6)

    # ----------------------------------------------------------
    def run(self):
        self._update_display()
        self.root.mainloop()

# ============================================================
# 入口
# ============================================================
def main():
    app = PomodoroApp()
    app.run()

if __name__ == "__main__":
    main()
