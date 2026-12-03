import json
import os
import random
import re
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, simpledialog, ttk

try:
    import pygame
    PYGAME_AVAILABLE = True
except Exception:
    PYGAME_AVAILABLE = False


# =========================
# Rounded UI helpers
# =========================

def rounded_rect_points(x1, y1, x2, y2, r):
    r = max(0, min(r, (x2 - x1) // 2, (y2 - y1) // 2))
    return [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1
    ]


class RoundedPanel(tk.Canvas):
    def __init__(
        self,
        master,
        width=200,
        height=100,
        radius=18,
        padding=10,
        fill="#333333",
        outline="#111111",
        outline_width=1,
        stretch_content=True,
        stretch_height=False,
        parent_bg=None,
        **kwargs
    ):
        bg = parent_bg if parent_bg is not None else master.cget("bg")
        super().__init__(
            master,
            width=width,
            height=height,
            highlightthickness=0,
            bd=0,
            relief="flat",
            bg=bg,
            **kwargs
        )
        self.radius = radius
        self.padding = padding
        self.fill = fill
        self.outline = outline
        self.outline_width = outline_width
        self.stretch_content = stretch_content
        self.stretch_height = stretch_height
        self.parent_bg = bg

        self.content = tk.Frame(self, bg=self.fill, bd=0, highlightthickness=0)
        self.window_id = self.create_window(
            self.padding, self.padding,
            anchor="nw",
            window=self.content
        )

        self.bind("<Configure>", self._redraw)
        self.after(10, self._redraw)

    def _redraw(self, event=None):
        self.delete("panel_shape")
        w = max(2, self.winfo_width())
        h = max(2, self.winfo_height())

        pts = rounded_rect_points(1, 1, w - 1, h - 1, self.radius)
        self.create_polygon(
            pts,
            smooth=True,
            splinesteps=24,
            fill=self.fill,
            outline=self.outline,
            width=self.outline_width,
            tags="panel_shape"
        )
        self.tag_lower("panel_shape")

        inner_w = max(1, w - self.padding * 2)
        inner_h = max(1, h - self.padding * 2)

        if self.stretch_content and self.stretch_height:
            self.itemconfigure(self.window_id, width=inner_w, height=inner_h)
        elif self.stretch_content:
            self.itemconfigure(self.window_id, width=inner_w)
        else:
            self.itemconfigure(self.window_id)

        self.coords(self.window_id, self.padding, self.padding)
        self.content.configure(bg=self.fill)

    def set_theme(self, fill, outline, parent_bg=None):
        self.fill = fill
        self.outline = outline
        if parent_bg is not None:
            self.parent_bg = parent_bg
            self.configure(bg=parent_bg)
        self.content.configure(bg=self.fill)
        self._redraw()

    def update_size_to_content(self):
        self.update_idletasks()
        new_w = self.content.winfo_reqwidth() + self.padding * 2
        new_h = self.content.winfo_reqheight() + self.padding * 2
        self.configure(width=new_w, height=new_h)
        self._redraw()


class RoundedButton(tk.Canvas):
    def __init__(
        self,
        master,
        text="Button",
        command=None,
        width=120,
        height=42,
        radius=16,
        fill="#555555",
        outline="#111111",
        text_color="#ffffff",
        hover_fill=None,
        active_fill=None,
        font=("Courier New", 11, "bold"),
        parent_bg=None,
        **kwargs
    ):
        bg = parent_bg if parent_bg is not None else master.cget("bg")
        super().__init__(
            master,
            width=width,
            height=height,
            highlightthickness=0,
            bd=0,
            relief="flat",
            bg=bg,
            cursor="hand2",
            **kwargs
        )
        self.text_value = text
        self.command = command
        self.radius = radius
        self.fill = fill
        self.outline = outline
        self.text_color = text_color
        self.hover_fill = hover_fill or fill
        self.active_fill = active_fill or self.hover_fill
        self.font = font
        self.parent_bg = bg
        self._pressed = False

        self.bind("<Configure>", self._redraw)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.after(10, self._redraw)

    def _redraw(self, event=None, fill_override=None):
        self.delete("all")
        w = max(2, self.winfo_width())
        h = max(2, self.winfo_height())

        fill = fill_override if fill_override is not None else self.fill
        pts = rounded_rect_points(1, 1, w - 1, h - 1, self.radius)
        self.create_polygon(
            pts,
            smooth=True,
            splinesteps=24,
            fill=fill,
            outline=self.outline,
            width=1
        )
        self.create_text(
            w // 2,
            h // 2,
            text=self.text_value,
            fill=self.text_color,
            font=self.font
        )

    def _inside(self, x, y):
        return 0 <= x <= self.winfo_width() and 0 <= y <= self.winfo_height()

    def _on_enter(self, event=None):
        if not self._pressed:
            self._redraw(fill_override=self.hover_fill)

    def _on_leave(self, event=None):
        self._pressed = False
        self._redraw()

    def _on_press(self, event=None):
        self._pressed = True
        self._redraw(fill_override=self.active_fill)

    def _on_release(self, event):
        inside = self._inside(event.x, event.y)
        self._pressed = False
        self._redraw(fill_override=self.hover_fill if inside else self.fill)
        if inside and self.command:
            self.command()

    def set_theme(self, fill, outline, text_color, hover_fill=None, active_fill=None, parent_bg=None):
        self.fill = fill
        self.outline = outline
        self.text_color = text_color
        self.hover_fill = hover_fill or fill
        self.active_fill = active_fill or self.hover_fill
        if parent_bg is not None:
            self.parent_bg = parent_bg
            self.configure(bg=parent_bg)
        self._redraw()

    def set_text(self, text):
        self.text_value = text
        self._redraw()


class RetroRandomApp:
    WORD_RE = re.compile(r"\b[\w'’-]+\b", re.UNICODE)

    THEMES = {
        "dark": {
            "label": "🎮 GameBoy Dark",
            "bg": "#1b1f1b",
            "panel": "#2c332b",
            "panel_2": "#364034",
            "panel_3": "#202620",
            "text": "#d7f5c3",
            "muted": "#a8c89b",
            "accent": "#8bac0f",
            "accent_2": "#9bbc0f",
            "danger": "#c96b5a",
            "success": "#7ccf7c",
            "border": "#0f120f",
            "button_bg": "#3d4a3b",
            "button_fg": "#efffe6",
            "button_soft": "#465544",
            "button_soft_fg": "#e6f5dd",
            "entry_bg": "#141814",
            "entry_fg": "#efffe6",
            "result_bg": "#202620",
            "token_bg": "#2f3b2f",
            "token_text": "#9bbc0f",
            "locked_bg": "#556b2f",
            "locked_text": "#f5ffd7",
            "copy_bg": "#445244",
            "gold": "#9bbc0f",
            "gold_dark": "#6d7f0b",
            "gold_text": "#101600",
        },
        "light": {
            "label": "☀️ Soft Light",
            "bg": "#e7ecd8",
            "panel": "#d5dfbf",
            "panel_2": "#c6d3aa",
            "panel_3": "#edf4df",
            "text": "#26331d",
            "muted": "#5a6b4d",
            "accent": "#73993d",
            "accent_2": "#5f8c28",
            "danger": "#b75a49",
            "success": "#3f8f4f",
            "border": "#91a07b",
            "button_bg": "#9ab673",
            "button_fg": "#18210f",
            "button_soft": "#b4c89b",
            "button_soft_fg": "#21301a",
            "entry_bg": "#fcfff7",
            "entry_fg": "#203018",
            "result_bg": "#eef5e1",
            "token_bg": "#ffffff",
            "token_text": "#5f8c28",
            "locked_bg": "#cedf9d",
            "locked_text": "#213011",
            "copy_bg": "#d8e6b6",
            "gold": "#e6bc2f",
            "gold_dark": "#a97f00",
            "gold_text": "#352600",
        },
        "cherry_blossom": {
            "label": "🌸 Cherry Blossom",
            "bg": "#f9edf2",
            "panel": "#f2d9e4",
            "panel_2": "#edc9d8",
            "panel_3": "#fff7fa",
            "text": "#562d3b",
            "muted": "#8a6170",
            "accent": "#d96f97",
            "accent_2": "#c95a86",
            "danger": "#c45e6f",
            "success": "#6da870",
            "border": "#c7a2b1",
            "button_bg": "#e7b7c9",
            "button_fg": "#31141f",
            "button_soft": "#eecfe0",
            "button_soft_fg": "#4b2332",
            "entry_bg": "#fffafc",
            "entry_fg": "#391726",
            "result_bg": "#fff4f8",
            "token_bg": "#fffdfd",
            "token_text": "#c95a86",
            "locked_bg": "#f0aec5",
            "locked_text": "#38131f",
            "copy_bg": "#f2d7e2",
            "gold": "#e5bc35",
            "gold_dark": "#a97a00",
            "gold_text": "#352600",
        },
        "construction": {
            "label": "🚧 Construction",
            "bg": "#1f1f1f",
            "panel": "#2e2e2e",
            "panel_2": "#3b3b3b",
            "panel_3": "#232323",
            "text": "#f1c93b",
            "muted": "#c7aa49",
            "accent": "#ffb600",
            "accent_2": "#ffd048",
            "danger": "#ff784f",
            "success": "#98c860",
            "border": "#090909",
            "button_bg": "#4d4d4d",
            "button_fg": "#ffe89c",
            "button_soft": "#5a5a5a",
            "button_soft_fg": "#f5df91",
            "entry_bg": "#151515",
            "entry_fg": "#ffe89c",
            "result_bg": "#222222",
            "token_bg": "#353535",
            "token_text": "#ffcc22",
            "locked_bg": "#5b4f19",
            "locked_text": "#fff0b4",
            "copy_bg": "#6b5b1f",
            "gold": "#f2c533",
            "gold_dark": "#a77d02",
            "gold_text": "#322400",
        },
        "ocean": {
            "label": "🌊 Ocean",
            "bg": "#081821",
            "panel": "#0f2a38",
            "panel_2": "#13394d",
            "panel_3": "#1a4b61",
            "text": "#d8f3ff",
            "muted": "#6f9cad",
            "accent": "#3aa6b9",
            "accent_2": "#2ea4df",
            "danger": "#c65f5f",
            "success": "#39956f",
            "border": "#3c6b7a",
            "button_bg": "#1c4d63",
            "button_fg": "#e6fbff",
            "button_soft": "#245f79",
            "button_soft_fg": "#e6fbff",
            "entry_bg": "#0f2a38",
            "entry_fg": "#e6fbff",
            "result_bg": "#0b2230",
            "token_bg": "#123848",
            "token_text": "#e6fbff",
            "locked_bg": "#3c7e96",
            "locked_text": "#0b1f2a",
            "copy_bg": "#1f5c74",
            "gold": "#edc53c",
            "gold_dark": "#ab7f04",
            "gold_text": "#322400",
        },
        "sunset": {
            "label": "🌇 Sunset",
            "bg": "#2c1d2f",
            "panel": "#44263b",
            "panel_2": "#5b3050",
            "panel_3": "#39233b",
            "text": "#ffd8b8",
            "muted": "#dda57d",
            "accent": "#ff7d52",
            "accent_2": "#ffb36b",
            "danger": "#ff6262",
            "success": "#a8d36e",
            "border": "#160d16",
            "button_bg": "#6e4258",
            "button_fg": "#fff1df",
            "button_soft": "#805067",
            "button_soft_fg": "#fff0df",
            "entry_bg": "#211622",
            "entry_fg": "#fff1df",
            "result_bg": "#321f33",
            "token_bg": "#4c2d46",
            "token_text": "#ffb36b",
            "locked_bg": "#8c4b58",
            "locked_text": "#fff3ea",
            "copy_bg": "#785160",
            "gold": "#eac23e",
            "gold_dark": "#aa7d03",
            "gold_text": "#322400",
        },
        "forest": {
            "label": "🌲 Forest",
            "bg": "#0d1a12",
            "panel": "#162d1d",
            "panel_2": "#1f3f28",
            "panel_3": "#285a36",
            "text": "#e6f5e9",
            "muted": "#8aa892",
            "accent": "#4caf50",
            "accent_2": "#58a865",
            "danger": "#b1604e",
            "success": "#2c7f37",
            "border": "#355f3f",
            "button_bg": "#2e7d32",
            "button_fg": "#ffffff",
            "button_soft": "#3c9442",
            "button_soft_fg": "#ffffff",
            "entry_bg": "#162d1d",
            "entry_fg": "#e6f5e9",
            "result_bg": "#11261a",
            "token_bg": "#244d34",
            "token_text": "#f1fff3",
            "locked_bg": "#4e7f5c",
            "locked_text": "#0d1a12",
            "copy_bg": "#2f6f42",
            "gold": "#e4bf37",
            "gold_dark": "#a27a00",
            "gold_text": "#322400",
        },
        "neon_night": {
            "label": "🌃 Neon Night",
            "bg": "#140f24",
            "panel": "#251b3d",
            "panel_2": "#31224f",
            "panel_3": "#1b1430",
            "text": "#f3ecff",
            "muted": "#baa5ff",
            "accent": "#00e2ff",
            "accent_2": "#ff54d8",
            "danger": "#ff6e6e",
            "success": "#81ffba",
            "border": "#07040e",
            "button_bg": "#403163",
            "button_fg": "#f7f2ff",
            "button_soft": "#564284",
            "button_soft_fg": "#f7f2ff",
            "entry_bg": "#100d1b",
            "entry_fg": "#f7f2ff",
            "result_bg": "#1a1430",
            "token_bg": "#2a2046",
            "token_text": "#00e2ff",
            "locked_bg": "#5a3e8e",
            "locked_text": "#ffffff",
            "copy_bg": "#4a3775",
            "gold": "#f0c83e",
            "gold_dark": "#a37b00",
            "gold_text": "#322400",
        },
        "lavender": {
            "label": "🪻 Lavender",
            "bg": "#f2eefc",
            "panel": "#ded5f5",
            "panel_2": "#d0c2ef",
            "panel_3": "#fbf9ff",
            "text": "#362850",
            "muted": "#726189",
            "accent": "#8e6dd5",
            "accent_2": "#a58cf2",
            "danger": "#b7607d",
            "success": "#6fa16f",
            "border": "#978aad",
            "button_bg": "#c6b6ea",
            "button_fg": "#1e1630",
            "button_soft": "#e0d7f4",
            "button_soft_fg": "#32254b",
            "entry_bg": "#ffffff",
            "entry_fg": "#1f1730",
            "result_bg": "#f7f4ff",
            "token_bg": "#ffffff",
            "token_text": "#8e6dd5",
            "locked_bg": "#b9a6e6",
            "locked_text": "#211732",
            "copy_bg": "#e6def6",
            "gold": "#e6bf38",
            "gold_dark": "#a37b00",
            "gold_text": "#322400",
        },
        "desert": {
            "label": "🏜️ Desert",
            "bg": "#f5e8d6",
            "panel": "#ead2af",
            "panel_2": "#dec293",
            "panel_3": "#fff8ef",
            "text": "#4d351d",
            "muted": "#856241",
            "accent": "#cb833f",
            "accent_2": "#e19d58",
            "danger": "#b65e44",
            "success": "#7c9a58",
            "border": "#a88562",
            "button_bg": "#d8b07a",
            "button_fg": "#2c1d0f",
            "button_soft": "#ead1ac",
            "button_soft_fg": "#4b341e",
            "entry_bg": "#fffaf5",
            "entry_fg": "#2b1c0f",
            "result_bg": "#fbefe0",
            "token_bg": "#ffffff",
            "token_text": "#cb833f",
            "locked_bg": "#d2a56b",
            "locked_text": "#2f1f10",
            "copy_bg": "#eed3ab",
            "gold": "#e0ba38",
            "gold_dark": "#9e7800",
            "gold_text": "#322400",
        },
    }

    def __init__(self, root):
        self.root = root
        self.root.title("Retro Token Mixer")

        try:
            self.root.state("zoomed")
        except Exception:
            try:
                self.root.attributes("-zoomed", True)
            except Exception:
                self.root.attributes("-fullscreen", True)

        self.root.minsize(1280, 760)
        self.root.bind("<Escape>", self.exit_fullscreen)
        self.root.bind("<F11>", self.toggle_fullscreen)

        self.theme_name = "dark"
        self.layout_mode = tk.StringVar(value="line")
        self.current_formula_name = ""
        self.file_order = []

        self.sound_mode = tk.StringVar(value="dice")
        self.sound_volume = tk.DoubleVar(value=0.55)
        self.sound_muted = tk.BooleanVar(value=False)

        self._render_after_id = None
        self._wheel_canvas = None

        self.app_dir = os.path.dirname(os.path.abspath(__file__))
        self.sound_dir = os.path.join(self.app_dir, "Sounds")
        self.saves_dir = os.path.join(self.app_dir, "Saves")
        self.image_folder = os.path.join(self.app_dir, "Images")
        self.image_auto_open = tk.BooleanVar(value=False)
        self.sound_cache = {}

        self.file_configs = {}
        self.result_data = {}
        self.result_widgets = {}

        self.timer_running = False
        self.timer_paused = False
        self.timer_total_seconds = 0
        self.timer_remaining_seconds = 0
        self.timer_after_id = None
        self.timer_custom_var = tk.StringVar(value="")
        self.timer_display_var = tk.StringVar(value="00:00:00")
        self.timer_slider_minutes = tk.IntVar(value=30)

        self.init_audio()
        self._build_ui()
        self._bind_global_mousewheel()
        self.apply_theme()

    # =========================
    # Audio
    # =========================

    def init_audio(self):
        if not PYGAME_AVAILABLE:
            return
        try:
            pygame.mixer.init()
        except Exception:
            pass

    def get_sound_path(self, sound_key):
        sound_files = {
            "generate_dice": "generate_dice.wav",
            "generate_arcade_block": "generate_arcade_block.wav",
            "generate_cash_register": "generate_cash_register.wav",
            "generate_soft_chime": "generate_soft_chime.wav",
            "generate_arcade_confirm": "generate_arcade_confirm.wav",
            "lock_on": "lock_on.wav",
            "lock_off": "lock_off.wav",
            "copy": "copy.wav",
            "dialog": "dialog.wav",
            "missing": "missing.wav",
        }
        fn = sound_files.get(sound_key)
        if not fn:
            return None
        return os.path.join(self.sound_dir, fn)

    def load_sound(self, sound_key):
        if not PYGAME_AVAILABLE:
            return None
        if sound_key in self.sound_cache:
            return self.sound_cache[sound_key]

        path = self.get_sound_path(sound_key)
        if not path or not os.path.exists(path):
            return None

        try:
            snd = pygame.mixer.Sound(path)
            self.sound_cache[sound_key] = snd
            return snd
        except Exception:
            return None

    def current_volume(self):
        if self.sound_muted.get():
            return 0.0
        return max(0.0, min(1.0, float(self.sound_volume.get())))

    def play_sound(self, sound_key):
        if not PYGAME_AVAILABLE or self.sound_muted.get():
            return
        snd = self.load_sound(sound_key)
        if snd is None:
            return
        try:
            snd.set_volume(self.current_volume())
            snd.play()
        except Exception:
            pass

    def play_generate_sound(self):
        mapping = {
            "dice": "generate_dice",
            "arcade_block": "generate_arcade_block",
            "cash_register": "generate_cash_register",
            "soft_chime": "generate_soft_chime",
            "arcade_confirm": "generate_arcade_confirm",
        }
        self.play_sound(mapping.get(self.sound_mode.get(), "generate_dice"))

    def on_sound_selected(self, event=None):
        label = self.sound_display_var.get()
        mode = self.sound_options.get(label)
        if mode:
            self.sound_mode.set(mode)
            self.play_generate_sound()

    def on_volume_change(self, value):
        try:
            self.sound_volume.set(float(value) / 100.0)
        except Exception:
            pass

    def on_mute_toggle(self):
        if not self.sound_muted.get():
            self.play_sound("dialog")

    # =========================
    # Helpers
    # =========================

    def center_toplevel(self, win, width, height):
        self.root.update_idletasks()
        root_x = self.root.winfo_rootx()
        root_y = self.root.winfo_rooty()
        root_w = self.root.winfo_width()
        root_h = self.root.winfo_height()

        x = root_x + max(0, (root_w - width) // 2)
        y = root_y + max(0, (root_h - height) // 2)
        win.geometry(f"{width}x{height}+{x}+{y}")

    def show_centered_dialog(self, title, message, kind="info"):
        c = self.THEMES[self.theme_name]

        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.configure(bg=c["bg"])

        width = 520
        height = 230
        self.center_toplevel(dialog, width, height)

        outer = RoundedPanel(
            dialog, width=490, height=200, radius=22, padding=16,
            fill=c["panel"], outline=c["border"], parent_bg=c["bg"]
        )
        outer.pack(fill="both", expand=True, padx=14, pady=14)
        frame = outer.content

        if kind == "success":
            title_color = c["success"]
        elif kind == "error":
            title_color = c["danger"]
        elif kind == "warning":
            title_color = c["accent"]
        else:
            title_color = c["accent_2"]

        tk.Label(
            frame,
            text=title,
            font=("Courier New", 15, "bold"),
            bg=c["panel"],
            fg=title_color,
            wraplength=430,
            justify="center"
        ).pack(pady=(10, 12))

        tk.Label(
            frame,
            text=message,
            font=("Courier New", 11),
            bg=c["panel"],
            fg=c["text"],
            wraplength=430,
            justify="center"
        ).pack(pady=(0, 18))

        ok_btn = RoundedButton(
            frame,
            text="OK",
            width=100,
            height=38,
            fill=c["button_bg"],
            outline=c["border"],
            text_color=c["button_fg"],
            hover_fill=c["accent"],
            active_fill=c["accent_2"],
            command=dialog.destroy,
            parent_bg=c["panel"]
        )
        ok_btn.pack()

        dialog.wait_window()

    def show_info(self, title, text):
        self.play_sound("dialog")
        self.show_centered_dialog(title, text, kind="info")

    def show_warning(self, title, text):
        self.play_sound("dialog")
        self.show_centered_dialog(title, text, kind="warning")

    def show_error(self, title, text):
        self.play_sound("missing")
        self.show_centered_dialog(title, text, kind="error")

    # =========================
    # Mouse wheel scrolling
    # =========================

    def _bind_global_mousewheel(self):
        self.root.bind_all("<MouseWheel>", self._on_global_mousewheel, add="+")
        self.root.bind_all("<Button-4>", self._on_global_mousewheel_linux_up, add="+")
        self.root.bind_all("<Button-5>", self._on_global_mousewheel_linux_down, add="+")

    def _set_wheel_canvas(self, canvas):
        self._wheel_canvas = canvas

    def _clear_wheel_canvas(self, canvas):
        if self._wheel_canvas is canvas:
            self._wheel_canvas = None

    def _bind_wheel_target(self, widget, canvas):
        widget.bind("<Enter>", lambda e, c=canvas: self._set_wheel_canvas(c), add="+")
        widget.bind("<Leave>", lambda e, c=canvas: self._clear_wheel_canvas(c), add="+")
        for child in widget.winfo_children():
            self._bind_wheel_target(child, canvas)

    def _scroll_canvas(self, canvas, units):
        if canvas is None:
            return
        try:
            first, last = canvas.yview()
            if first == 0.0 and units < 0:
                return
            if last == 1.0 and units > 0:
                return
            canvas.yview_scroll(units, "units")
        except Exception:
            pass

    def _on_global_mousewheel(self, event):
        if self._wheel_canvas is None:
            return
        delta = event.delta
        if delta == 0:
            return
        units = -1 * int(delta / 120) if abs(delta) >= 120 else (-1 if delta > 0 else 1)
        self._scroll_canvas(self._wheel_canvas, units)

    def _on_global_mousewheel_linux_up(self, event):
        if self._wheel_canvas is None:
            return
        self._scroll_canvas(self._wheel_canvas, -1)

    def _on_global_mousewheel_linux_down(self, event):
        if self._wheel_canvas is None:
            return
        self._scroll_canvas(self._wheel_canvas, 1)

    # =========================
    # UI build
    # =========================

    def _build_ui(self):
        self.root.configure(bg=self.color("bg"))

        self.top_strip = tk.Frame(self.root, bd=0, relief="flat")
        self.top_strip.pack(fill="x", padx=8, pady=8)

        self.actions_panel = RoundedPanel(
            self.top_strip, width=390, height=130, radius=22, padding=10,
            fill=self.color("panel"), outline=self.color("border"),
            parent_bg=self.color("bg")
        )
        self.actions_panel.pack(side="left", padx=(0, 8), fill="y")

        act = self.actions_panel.content
        act.grid_columnconfigure(0, weight=1)
        act.grid_columnconfigure(1, weight=1)

        self.btn_load_files = RoundedButton(act, text="Load Files", width=170, height=44, command=self.add_files)
        self.btn_generate = RoundedButton(act, text="Generate", width=170, height=44, command=self.generate_all)
        self.btn_save_formula = RoundedButton(act, text="Save Formula", width=170, height=44, command=self.save_formula)
        self.btn_load_formula = RoundedButton(act, text="Load Formula", width=170, height=44, command=self.load_formula)

        self.btn_load_files.grid(row=0, column=0, padx=6, pady=6)
        self.btn_generate.grid(row=0, column=1, padx=6, pady=6)
        self.btn_save_formula.grid(row=1, column=0, padx=6, pady=6)
        self.btn_load_formula.grid(row=1, column=1, padx=6, pady=6)

        self.controls_panel = RoundedPanel(
            self.top_strip, width=760, height=130, radius=22, padding=10,
            fill=self.color("panel"), outline=self.color("border"),
            parent_bg=self.color("bg")
        )
        self.controls_panel.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ctl = self.controls_panel.content
        ctl.grid_columnconfigure(0, weight=1)
        ctl.grid_rowconfigure(0, weight=0)
        ctl.grid_rowconfigure(1, weight=1)

        self.controls_top = tk.Frame(ctl, bd=0, relief="flat")
        self.controls_top.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        self.theme_label = tk.Label(self.controls_top, text="Theme:", font=("Courier New", 10, "bold"))
        self.theme_label.grid(row=0, column=0, padx=(0, 4), sticky="w")

        self.theme_values = [self.THEMES[k]["label"] for k in self.THEMES]
        self.theme_key_by_label = {self.THEMES[k]["label"]: k for k in self.THEMES}
        self.theme_var = tk.StringVar(value=self.THEMES[self.theme_name]["label"])
        self.theme_combo = ttk.Combobox(self.controls_top, textvariable=self.theme_var, values=self.theme_values, state="readonly", width=18)
        self.theme_combo.grid(row=0, column=1, padx=(0, 10), sticky="w")
        self.theme_combo.bind("<<ComboboxSelected>>", self.on_theme_selected)

        self.sound_label = tk.Label(self.controls_top, text="Sound:", font=("Courier New", 10, "bold"))
        self.sound_label.grid(row=0, column=2, padx=(0, 4), sticky="w")

        self.sound_options = {
            "🎲 Dice Roll": "dice",
            "🧱 Arcade Block": "arcade_block",
            "🛒 Cash Register": "cash_register",
            "✨ Soft Chime": "soft_chime",
            "🟢 Arcade Confirm": "arcade_confirm",
        }
        self.sound_display_var = tk.StringVar(value="🎲 Dice Roll")
        self.sound_combo = ttk.Combobox(
            self.controls_top,
            textvariable=self.sound_display_var,
            values=list(self.sound_options.keys()),
            state="readonly",
            width=16
        )
        self.sound_combo.grid(row=0, column=3, padx=(0, 10), sticky="w")
        self.sound_combo.bind("<<ComboboxSelected>>", self.on_sound_selected)

        self.volume_label = tk.Label(self.controls_top, text="Vol:", font=("Courier New", 10, "bold"))
        self.volume_label.grid(row=0, column=4, padx=(0, 4), sticky="w")

        self.volume_scale = tk.Scale(
            self.controls_top,
            from_=0, to=100, orient="horizontal",
            showvalue=False, length=92,
            command=self.on_volume_change
        )
        self.volume_scale.set(int(self.sound_volume.get() * 100))
        self.volume_scale.grid(row=0, column=5, padx=(0, 8), sticky="w")

        self.mute_check = tk.Checkbutton(
            self.controls_top,
            text="Mute",
            variable=self.sound_muted,
            command=self.on_mute_toggle,
            font=("Courier New", 10, "bold")
        )
        self.mute_check.grid(row=0, column=6, padx=(0, 0), sticky="w")

        self.timer_wrap = tk.Frame(ctl, bd=0, relief="flat")
        self.timer_wrap.grid(row=1, column=0, sticky="ew")

        self.timer_title = tk.Label(self.timer_wrap, text="WORK TIMER", font=("Courier New", 10, "bold"))
        self.timer_title.grid(row=0, column=0, columnspan=9, sticky="e", pady=(0, 4))

        self.timer_display = tk.Label(
            self.timer_wrap,
            textvariable=self.timer_display_var,
            font=("Courier New", 20, "bold"),
            width=10,
            anchor="center"
        )
        self.timer_display.grid(row=1, column=0, padx=(0, 12), pady=2, sticky="w")

        self.timer_slider_label = tk.Label(self.timer_wrap, text="Preset:", font=("Courier New", 10, "bold"))
        self.timer_slider_label.grid(row=1, column=1, padx=(0, 4), sticky="w")

        self.timer_scale = tk.Scale(
            self.timer_wrap,
            from_=0, to=120, resolution=15,
            orient="horizontal", showvalue=True,
            variable=self.timer_slider_minutes,
            length=140
        )
        self.timer_scale.grid(row=1, column=2, padx=(0, 10), sticky="w")

        self.timer_custom_label = tk.Label(self.timer_wrap, text="Custom min:", font=("Courier New", 10, "bold"))
        self.timer_custom_label.grid(row=1, column=3, padx=(0, 4), sticky="w")

        self.timer_custom_entry = tk.Entry(self.timer_wrap, textvariable=self.timer_custom_var, width=7)
        self.timer_custom_entry.grid(row=1, column=4, padx=(0, 10), sticky="w")

        self.timer_start_btn = RoundedButton(self.timer_wrap, text="Start", width=78, height=38, command=self.start_timer)
        self.timer_pause_btn = RoundedButton(self.timer_wrap, text="Pause", width=78, height=38, command=self.pause_timer)
        self.timer_stop_btn = RoundedButton(self.timer_wrap, text="Stop", width=78, height=38, command=self.stop_timer)

        self.timer_start_btn.grid(row=1, column=5, padx=4, sticky="w")
        self.timer_pause_btn.grid(row=1, column=6, padx=4, sticky="w")
        self.timer_stop_btn.grid(row=1, column=7, padx=4, sticky="w")

        self.utility_panel = RoundedPanel(
            self.top_strip, width=400, height=130, radius=22, padding=10,
            fill=self.color("panel"), outline=self.color("border"),
            parent_bg=self.color("bg")
        )
        self.utility_panel.pack(side="left", fill="y")

        util = self.utility_panel.content
        util.grid_columnconfigure(1, weight=1)

        self.random_save_btn = RoundedButton(
            util,
            text="?",
            width=88,
            height=88,
            radius=18,
            font=("Arial", 44, "bold"),
            command=self.load_random_formula_and_generate
        )
        self.random_save_btn.grid(row=0, column=0, padx=(0, 10), pady=2, sticky="nw")

        self.image_subpanel = RoundedPanel(
            util,
            width=270,
            height=96,
            radius=16,
            padding=0,
            stretch_content=True,
            stretch_height=True,
            fill=self.color("panel_3"),
            outline=self.color("border"),
            parent_bg=self.color("panel")
        )
        self.image_subpanel.grid(row=0, column=1, sticky="nsew", pady=2)

        self.image_canvas = tk.Canvas(self.image_subpanel.content, highlightthickness=0, bd=0)
        self.image_canvas.pack(fill="both", expand=True)

        self.image_inner = tk.Frame(self.image_canvas, bd=0, relief="flat")
        self.image_canvas_window = self.image_canvas.create_window((10, 10), window=self.image_inner, anchor="nw")

        self.image_inner.bind(
            "<Configure>",
            lambda e: self.image_canvas.configure(scrollregion=self.image_canvas.bbox("all"))
        )
        self.image_canvas.bind(
            "<Configure>",
            lambda e: self.image_canvas.itemconfig(self.image_canvas_window, width=max(1, e.width - 20))
        )

        sub = self.image_inner

        self.image_title = tk.Label(sub, text="IMAGE WINDOW", font=("Courier New", 10, "bold"))
        self.image_title.pack(anchor="w", pady=(0, 4))

        self.image_folder_label = tk.Label(
            sub,
            text="Folder: not selected",
            font=("Courier New", 9, "bold"),
            justify="left",
            wraplength=230
        )
        self.image_folder_label.pack(anchor="w", fill="x")

        self.image_btn_row = tk.Frame(sub, bd=0, relief="flat")
        self.image_btn_row.pack(fill="x", pady=(8, 6))

        self.btn_set_image_folder = RoundedButton(self.image_btn_row, text="Set Folder", width=104, height=34, command=self.choose_image_folder)
        self.btn_open_random_image = RoundedButton(self.image_btn_row, text="Open Random", width=112, height=34, command=self.open_random_image)

        self.btn_set_image_folder.pack(side="left", padx=(0, 6))
        self.btn_open_random_image.pack(side="left")

        self.image_auto_check = tk.Checkbutton(
            sub,
            text="Auto-open after Generate",
            variable=self.image_auto_open,
            font=("Courier New", 9, "bold")
        )
        self.image_auto_check.pack(anchor="w", pady=(0, 6))

        self.middle = tk.Frame(self.root, bd=0, relief="flat")
        self.middle.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.left_panel = RoundedPanel(
            self.middle, width=380, height=500, radius=22, padding=12,
            fill=self.color("panel"), outline=self.color("border"),
            parent_bg=self.color("bg"),
            stretch_height=True
        )
        self.left_panel.pack(side="left", fill="y", padx=(0, 8))

        lp = self.left_panel.content
        self.files_title = tk.Label(lp, text="FORMULA SETUP", font=("Courier New", 16, "bold"))
        self.files_title.pack(anchor="w", pady=(0, 8))

        self.layout_row = tk.Frame(lp, bd=0, relief="flat")
        self.layout_row.pack(fill="x", pady=(0, 8))
        self.layout_label = tk.Label(self.layout_row, text="Result layout:", font=("Courier New", 10, "bold"))
        self.layout_label.pack(side="left")

        self.layout_line_rb = tk.Radiobutton(
            self.layout_row,
            text="Line ; separated",
            variable=self.layout_mode,
            value="line",
            command=self.render_results
        )
        self.layout_line_rb.pack(side="left", padx=(8, 4))

        self.layout_column_rb = tk.Radiobutton(
            self.layout_row,
            text="Column",
            variable=self.layout_mode,
            value="column",
            command=self.render_results
        )
        self.layout_column_rb.pack(side="left")

        self.files_help = tk.Label(
            lp,
            text="Files stay in the exact order you add them.",
            font=("Courier New", 10)
        )
        self.files_help.pack(anchor="w", pady=(0, 8))

        self.files_canvas = tk.Canvas(lp, highlightthickness=0, bd=0)
        self.files_inner = tk.Frame(self.files_canvas, bd=0, relief="flat")

        self.files_inner.bind(
            "<Configure>",
            lambda e: self.files_canvas.configure(scrollregion=self.files_canvas.bbox("all"))
        )

        self.files_canvas_window = self.files_canvas.create_window((0, 0), window=self.files_inner, anchor="nw")
        self.files_canvas.bind(
            "<Configure>",
            lambda e: self.files_canvas.itemconfig(self.files_canvas_window, width=e.width)
        )

        self.files_canvas.pack(fill="both", expand=True)

        self.right_panel = RoundedPanel(
            self.middle, width=860, height=500, radius=22, padding=12,
            fill=self.color("panel"), outline=self.color("border"),
            parent_bg=self.color("bg"),
            stretch_height=True
        )
        self.right_panel.pack(side="left", fill="both", expand=True)

        rp = self.right_panel.content

        self.result_top = tk.Frame(rp, bd=0, relief="flat")
        self.result_top.pack(fill="x", pady=(0, 8))

        self.result_title = tk.Label(self.result_top, text="RESULT", font=("Courier New", 16, "bold"))
        self.result_title.pack(side="left")

        self.result_hint = tk.Label(
            self.result_top,
            text="Click token = reroll. Lock = preserve. 📋 = copy. ✖ = delete. + = add token.",
            font=("Courier New", 9, "bold")
        )
        self.result_hint.pack(side="right")

        self.result_canvas = tk.Canvas(rp, highlightthickness=0, bd=0)
        self.result_inner = tk.Frame(self.result_canvas, bd=0, relief="flat")

        self.result_inner.bind(
            "<Configure>",
            lambda e: self.result_canvas.configure(scrollregion=self.result_canvas.bbox("all"))
        )

        self.result_canvas_window = self.result_canvas.create_window((0, 0), window=self.result_inner, anchor="nw")
        self.result_canvas.bind("<Configure>", self.on_result_canvas_configure)

        self.result_canvas.pack(fill="both", expand=True)

        self._bind_wheel_target(self.files_canvas, self.files_canvas)
        self._bind_wheel_target(self.result_canvas, self.result_canvas)
        self._bind_wheel_target(self.image_canvas, self.image_canvas)

    # =========================
    # Theme
    # =========================

    def color(self, key):
        return self.THEMES[self.theme_name][key]

    def on_theme_selected(self, event=None):
        label = self.theme_var.get()
        key = self.theme_key_by_label.get(label)
        if key:
            self.theme_name = key
            self.apply_theme()

    def apply_theme(self):
        c = self.THEMES[self.theme_name]
        self.root.configure(bg=c["bg"])

        self.actions_panel.set_theme(c["panel"], c["border"], parent_bg=c["bg"])
        self.controls_panel.set_theme(c["panel"], c["border"], parent_bg=c["bg"])
        self.utility_panel.set_theme(c["panel"], c["border"], parent_bg=c["bg"])
        self.image_subpanel.set_theme(c["panel_3"], c["border"], parent_bg=c["panel"])
        self.left_panel.set_theme(c["panel"], c["border"], parent_bg=c["bg"])
        self.right_panel.set_theme(c["panel"], c["border"], parent_bg=c["bg"])

        self.btn_load_files.set_theme(
            fill=c["button_bg"], outline=c["border"], text_color=c["button_fg"],
            hover_fill=c["accent"], active_fill=c["accent_2"], parent_bg=c["panel"]
        )
        self.btn_generate.set_theme(
            fill=c["accent"], outline=c["border"],
            text_color="#101600" if self.theme_name != "neon_night" else "#140f24",
            hover_fill=c["accent_2"], active_fill=c["accent_2"], parent_bg=c["panel"]
        )
        self.btn_save_formula.set_theme(
            fill=c["button_soft"], outline=c["border"], text_color=c["button_soft_fg"],
            hover_fill=c["button_bg"], active_fill=c["button_bg"], parent_bg=c["panel"]
        )
        self.btn_load_formula.set_theme(
            fill=c["button_soft"], outline=c["border"], text_color=c["button_soft_fg"],
            hover_fill=c["button_bg"], active_fill=c["button_bg"], parent_bg=c["panel"]
        )

        self.timer_start_btn.set_theme(
            fill=c["button_bg"], outline=c["border"], text_color=c["button_fg"],
            hover_fill=c["accent"], active_fill=c["accent_2"], parent_bg=c["panel"]
        )
        self.timer_pause_btn.set_theme(
            fill=c["button_soft"], outline=c["border"], text_color=c["button_soft_fg"],
            hover_fill=c["button_bg"], active_fill=c["button_bg"], parent_bg=c["panel"]
        )
        self.timer_stop_btn.set_theme(
            fill=c["button_soft"], outline=c["border"], text_color=c["button_soft_fg"],
            hover_fill=c["danger"], active_fill=c["danger"], parent_bg=c["panel"]
        )

        self.random_save_btn.set_theme(
            fill=c["accent"],
            outline=c["border"],
            text_color="#101600" if self.theme_name != "neon_night" else "#140f24",
            hover_fill=c["accent_2"],
            active_fill=c["accent_2"],
            parent_bg=c["panel"]
        )

        self.btn_set_image_folder.set_theme(
            fill=c["button_bg"], outline=c["border"], text_color=c["button_fg"],
            hover_fill=c["accent"], active_fill=c["accent_2"], parent_bg=c["panel_3"]
        )
        self.btn_open_random_image.set_theme(
            fill=c["button_soft"], outline=c["border"], text_color=c["button_soft_fg"],
            hover_fill=c["button_bg"], active_fill=c["button_bg"], parent_bg=c["panel_3"]
        )

        self.top_strip.configure(bg=c["bg"])
        self.middle.configure(bg=c["bg"])

        self.controls_top.configure(bg=c["panel"])
        self.timer_wrap.configure(bg=c["panel"])
        self.image_btn_row.configure(bg=c["panel_3"])
        self.layout_row.configure(bg=c["panel"])
        self.result_top.configure(bg=c["panel"])
        self.files_inner.configure(bg=c["panel"])
        self.result_inner.configure(bg=c["result_bg"])
        self.image_canvas.configure(bg=c["panel_3"])
        self.image_inner.configure(bg=c["panel_3"])

        for lbl in [
            self.theme_label, self.sound_label, self.volume_label,
            self.timer_title, self.timer_slider_label, self.timer_custom_label,
            self.files_title, self.layout_label, self.files_help,
            self.result_title, self.result_hint,
            self.image_title, self.image_folder_label
        ]:
            lbl.configure(bg=lbl.master.cget("bg"), fg=c["text"])

        self.result_title.configure(fg=c["accent_2"])
        self.files_title.configure(fg=c["accent_2"])
        self.timer_title.configure(fg=c["accent_2"])
        self.image_title.configure(fg=c["accent_2"])
        self.result_hint.configure(fg=c["muted"])
        self.files_help.configure(fg=c["muted"])
        self.image_folder_label.configure(fg=c["muted"])

        self.timer_display.configure(
            bg=c["entry_bg"],
            fg=c["accent_2"],
            bd=0,
            relief="flat",
            padx=12,
            pady=8
        )

        self._style_entry(self.timer_custom_entry)

        for rb in [self.layout_line_rb, self.layout_column_rb]:
            rb.configure(
                bg=c["panel"], fg=c["text"], selectcolor=c["panel_2"],
                activebackground=c["panel"], activeforeground=c["text"],
                bd=0, highlightthickness=0, font=("Courier New", 10, "bold")
            )

        self.mute_check.configure(
            bg=c["panel"], fg=c["text"], selectcolor=c["panel_2"],
            activebackground=c["panel"], activeforeground=c["text"],
            bd=0, highlightthickness=0
        )

        self.image_auto_check.configure(
            bg=c["panel_3"], fg=c["text"], selectcolor=c["panel_2"],
            activebackground=c["panel_3"], activeforeground=c["text"],
            bd=0, highlightthickness=0
        )

        self.volume_scale.configure(
            bg=c["panel"], fg=c["text"], troughcolor=c["panel_2"],
            activebackground=c["accent"], highlightthickness=0, bd=0,
            sliderrelief="flat", relief="flat"
        )
        self.timer_scale.configure(
            bg=c["panel"], fg=c["text"], troughcolor=c["panel_2"],
            activebackground=c["accent"], highlightthickness=0, bd=0,
            font=("Courier New", 8, "bold"), sliderrelief="flat", relief="flat"
        )

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure(
            "Retro.TCombobox",
            fieldbackground=c["entry_bg"],
            background=c["button_bg"],
            foreground=c["entry_fg"],
            arrowcolor=c["entry_fg"],
            bordercolor=c["border"],
            lightcolor=c["border"],
            darkcolor=c["border"],
            insertcolor=c["entry_fg"],
            relief="flat"
        )
        style.map(
            "Retro.TCombobox",
            fieldbackground=[("readonly", c["entry_bg"])],
            foreground=[("readonly", c["entry_fg"])],
            background=[("readonly", c["button_bg"])],
            selectbackground=[("readonly", c["panel_2"])],
            selectforeground=[("readonly", c["entry_fg"])],
        )
        self.theme_combo.configure(style="Retro.TCombobox")
        self.sound_combo.configure(style="Retro.TCombobox")

        self.theme_var.set(self.THEMES[self.theme_name]["label"])
        reverse_sound_options = {v: k for k, v in self.sound_options.items()}
        self.sound_display_var.set(reverse_sound_options.get(self.sound_mode.get(), "🎲 Dice Roll"))

        self.files_canvas.configure(bg=c["panel"], highlightthickness=0)
        self.result_canvas.configure(bg=c["result_bg"], highlightthickness=0)

        self.update_image_folder_label()

        for path in list(self.file_order):
            if path in self.file_configs:
                self._refresh_file_row_theme(path)

        self.render_results()

    def _style_entry(self, entry):
        entry.configure(
            bg=self.color("entry_bg"),
            fg=self.color("entry_fg"),
            insertbackground=self.color("entry_fg"),
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=self.color("border"),
            highlightcolor=self.color("border"),
            font=("Courier New", 10, "bold")
        )

    # =========================
    # Fullscreen
    # =========================

    def toggle_fullscreen(self, event=None):
        try:
            current = bool(self.root.attributes("-fullscreen"))
            self.root.attributes("-fullscreen", not current)
        except Exception:
            pass

    def exit_fullscreen(self, event=None):
        try:
            self.root.attributes("-fullscreen", False)
            self.root.state("normal")
            self.root.state("zoomed")
        except Exception:
            pass

    # =========================
    # Timer
    # =========================

    def format_hms(self, total_seconds):
        total_seconds = max(0, int(total_seconds))
        h = total_seconds // 3600
        m = (total_seconds % 3600) // 60
        s = total_seconds % 60
        return f"{h:02d}:{m:02d}:{s:02d}"

    def update_timer_display(self):
        self.timer_display_var.set(self.format_hms(self.timer_remaining_seconds))

    def get_timer_duration_seconds(self):
        custom = self.timer_custom_var.get().strip()
        if custom:
            if not custom.isdigit():
                raise ValueError("Custom timer value must be a number of minutes.")
            minutes = int(custom)
        else:
            minutes = int(self.timer_slider_minutes.get())

        minutes = max(0, min(120, minutes))
        return minutes * 60

    def start_timer(self):
        try:
            if self.timer_paused and self.timer_remaining_seconds > 0:
                self.timer_running = True
                self.timer_paused = False
                self.play_sound("dialog")
                self._schedule_timer_tick()
                return

            duration = self.get_timer_duration_seconds()
            if duration <= 0:
                self.show_warning("Timer", "Please choose a timer duration greater than 0 minutes.")
                return

            self.timer_total_seconds = duration
            self.timer_remaining_seconds = duration
            self.timer_running = True
            self.timer_paused = False
            self.update_timer_display()
            self.play_sound("dialog")
            self._schedule_timer_tick()
        except Exception as e:
            self.show_error("Timer Error", str(e))

    def pause_timer(self):
        if not self.timer_running:
            return
        self.timer_running = False
        self.timer_paused = True
        if self.timer_after_id is not None:
            try:
                self.root.after_cancel(self.timer_after_id)
            except Exception:
                pass
            self.timer_after_id = None
        self.play_sound("dialog")

    def stop_timer(self):
        was_active = self.timer_running or self.timer_paused or self.timer_remaining_seconds > 0
        self.timer_running = False
        self.timer_paused = False
        if self.timer_after_id is not None:
            try:
                self.root.after_cancel(self.timer_after_id)
            except Exception:
                pass
            self.timer_after_id = None
        self.timer_total_seconds = 0
        self.timer_remaining_seconds = 0
        self.update_timer_display()

        if was_active:
            self.play_sound("dialog")
            self.show_timer_question_dialog()

    def _schedule_timer_tick(self):
        if self.timer_after_id is not None:
            try:
                self.root.after_cancel(self.timer_after_id)
            except Exception:
                pass
        self.timer_after_id = self.root.after(1000, self.timer_tick)

    def timer_tick(self):
        self.timer_after_id = None
        if not self.timer_running:
            return

        self.timer_remaining_seconds -= 1
        self.update_timer_display()

        if self.timer_remaining_seconds <= 0:
            self.timer_running = False
            self.timer_paused = False
            self.timer_remaining_seconds = 0
            self.update_timer_display()
            self.play_sound("dialog")
            self.show_timer_question_dialog()
            return

        self._schedule_timer_tick()

    def show_timer_question_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Work Session Complete")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        c = self.THEMES[self.theme_name]
        dialog.configure(bg=c["bg"])

        width = 540
        height = 250
        self.center_toplevel(dialog, width, height)

        outer = RoundedPanel(
            dialog, width=510, height=220, radius=22, padding=16,
            fill=c["panel"], outline=c["border"], parent_bg=c["bg"]
        )
        outer.pack(fill="both", expand=True, padx=14, pady=14)
        frame = outer.content

        tk.Label(
            frame,
            text="Did you draw what you wanted?",
            font=("Courier New", 15, "bold"),
            bg=c["panel"], fg=c["accent_2"],
            wraplength=450, justify="center"
        ).pack(pady=(8, 14))

        tk.Label(
            frame,
            text="Pick the answer that best matches how the session went.",
            font=("Courier New", 10),
            bg=c["panel"], fg=c["text"],
            wraplength=450, justify="center"
        ).pack(pady=(0, 16))

        row = tk.Frame(frame, bg=c["panel"])
        row.pack(pady=(0, 10))

        def answer_yes():
            dialog.destroy()
            self.show_centered_dialog(
                "Nice!",
                "Great work. You did it — nice job finishing what you planned.",
                kind="success"
            )

        def answer_no():
            dialog.destroy()
            self.show_centered_dialog(
                "It's okay",
                "No worries — next time it will work out better. Keep going.",
                kind="info"
            )

        yes_btn = RoundedButton(
            row, text="Yes", width=110, height=38,
            fill=c["button_bg"], outline=c["border"], text_color=c["button_fg"],
            hover_fill=c["success"], active_fill=c["success"],
            command=answer_yes, parent_bg=c["panel"]
        )
        no_btn = RoundedButton(
            row, text="No", width=110, height=38,
            fill=c["button_soft"], outline=c["border"], text_color=c["button_soft_fg"],
            hover_fill=c["button_bg"], active_fill=c["button_bg"],
            command=answer_no, parent_bg=c["panel"]
        )

        yes_btn.pack(side="left", padx=8)
        no_btn.pack(side="left", padx=8)

        dialog.wait_window()

    # =========================
    # Files / formulas
    # =========================

    def load_items(self, path):
        content = None
        last_error = None
        for enc in ("utf-8", "utf-8-sig", "cp1251", "latin-1"):
            try:
                with open(path, "r", encoding=enc) as f:
                    content = f.read()
                break
            except Exception as e:
                last_error = e
        if content is None:
            raise last_error or RuntimeError("Unknown read error")

        raw_parts = re.split(r"[,\n\r]+", content)
        items = [x.strip() for x in raw_parts if x.strip()]
        if not items:
            raise ValueError("No valid tokens found in file.")
        return items


    def add_files(self):
        paths = filedialog.askopenfilenames(
            title="Choose TXT files",
            filetypes=[("Text files", "*.txt")]
        )
        if not paths:
            return

        added = 0
        duplicates = 0

        for path in paths:
            if path in self.file_configs:
                duplicates += 1
                continue

            try:
                items = self.load_items(path)
            except Exception as e:
                self.show_error("File Error", f"Failed to read:\n{path}\n\n{e}")
                continue

            self.file_configs[path] = {
                "path": path,
                "items": items,
                "slider_var": tk.IntVar(value=1),
                "custom_var": tk.StringVar(value=""),
                "row_widgets": {},
            }
            self.file_order.append(path)
            self._build_file_row(path)
            added += 1

        if duplicates:
            self.show_info("Already Added", f"{duplicates} file(s) were already added and were skipped.")

        if added:
            self.render_results()


    def open_file_external(self, path):
        try:
            if sys.platform.startswith('win'):
                os.startfile(path)
            elif sys.platform.startswith('darwin'):
                subprocess.call(['open', path])
            else:
                subprocess.call(['xdg-open', path])
        except Exception as e:
            self.show_error("Open File Error", str(e))


    def replace_file(self, old_path):
        try:
            new_path = filedialog.askopenfilename(
                title="Replace file",
                filetypes=[("Text files", "*.txt")]
            )
            if not new_path:
                return

            if new_path == old_path:
                return

            items = self.load_items(new_path)

            idx = self.file_order.index(old_path)
            old_cfg = self.file_configs[old_path]

            del self.file_configs[old_path]
            self.file_order.remove(old_path)

            self.file_configs[new_path] = {
                "path": new_path,
                "items": items,
                "slider_var": old_cfg["slider_var"],
                "custom_var": old_cfg["custom_var"],
                "row_widgets": {},
            }

            self.file_order.insert(idx, new_path)

            if old_path in self.result_data:
                self.result_data[new_path] = self.result_data.pop(old_path)

            self.rebuild_formula_ui()
            self.render_results()

        except Exception as e:
            self.show_error("Replace File Error", str(e))


    def rebuild_formula_ui(self):
        for widget in self.files_inner.winfo_children():
            widget.destroy()

        for path in self.file_order:
            self._build_file_row(path)

    def get_formula_payload(self):
        payload = {
            "type": "formula",
            "name": self.current_formula_name,
            "theme": self.theme_name,
            "layout_mode": self.layout_mode.get(),
            "file_order": self.file_order[:],
            "sound_mode": self.sound_mode.get(),
            "sound_volume": float(self.sound_volume.get()),
            "sound_muted": bool(self.sound_muted.get()),
            "image_folder": self.image_folder,
            "image_auto_open": bool(self.image_auto_open.get()),
            "files": []
        }
        for path in self.file_order:
            if path not in self.file_configs:
                continue
            cfg = self.file_configs[path]
            payload["files"].append({
                "path": path,
                "amount_slider": int(cfg["slider_var"].get()),
                "custom_amount": cfg["custom_var"].get().strip(),
            })
        return payload

    def save_formula(self):
        if not self.file_configs:
            self.show_warning("Nothing to Save", "Add files first.")
            return

        name = simpledialog.askstring(
            "Formula Name",
            "Enter formula name:",
            initialvalue=self.current_formula_name or ""
        )
        if not name:
            return

        self.current_formula_name = name.strip()
        payload = self.get_formula_payload()

        os.makedirs(self.saves_dir, exist_ok=True)
        final_path = self.unique_filename(self.saves_dir, self.sanitize_filename(self.current_formula_name), ".json")

        try:
            with open(final_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            self.show_info("Saved", f"Formula saved:\n{os.path.basename(final_path)}")
        except Exception as e:
            self.show_error("Save Error", str(e))

    def load_formula(self):
        os.makedirs(self.saves_dir, exist_ok=True)
        path = filedialog.askopenfilename(
            title="Load Formula",
            initialdir=self.saves_dir,
            filetypes=[("JSON files", "*.json")]
        )
        if not path:
            return
        self.load_formula_from_path(path, generate_after=False)

    def load_random_formula_and_generate(self):
        os.makedirs(self.saves_dir, exist_ok=True)
        candidates = [
            os.path.join(self.saves_dir, f)
            for f in os.listdir(self.saves_dir)
            if f.lower().endswith(".json")
        ]
        if not candidates:
            self.show_warning("No Saves", f"No .json formula files found in:\n{self.saves_dir}")
            return

        if not self.sound_muted.get():
            self.play_sound("generate_arcade_block")

        path = random.choice(candidates)
        ok = self.load_formula_from_path(path, generate_after=False, show_loaded_message=False)
        if ok:
            self.generate_all()

    def ask_missing_file_dialog(self, missing_path):
        self.play_sound("missing")

        dialog = tk.Toplevel(self.root)
        dialog.title("ERROR 404")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        c = self.THEMES[self.theme_name]
        dialog.configure(bg=c["bg"])

        width = 690
        height = 270
        self.center_toplevel(dialog, width, height)

        outer = RoundedPanel(
            dialog, width=660, height=240, radius=22, padding=16,
            fill=c["panel"], outline=c["border"], parent_bg=c["bg"]
        )
        outer.pack(fill="both", expand=True, padx=14, pady=14)
        frame = outer.content

        tk.Label(
            frame, text="ERROR 404 // FILE NOT FOUND",
            font=("Courier New", 18, "bold"),
            bg=c["panel"], fg=c["danger"]
        ).pack(anchor="w", pady=(4, 8))

        tk.Label(
            frame,
            text="A file from the saved chain cannot be found.\nChoose a replacement, remove it from the chain, or cancel loading.",
            justify="left", wraplength=610,
            font=("Courier New", 11),
            bg=c["panel"], fg=c["text"]
        ).pack(anchor="w", pady=(0, 8))

        tk.Label(
            frame,
            text=missing_path,
            justify="left", wraplength=610,
            font=("Courier New", 10, "bold"),
            bg=c["panel"], fg=c["muted"]
        ).pack(anchor="w", pady=(0, 16))

        result = {"action": "cancel", "replacement": None}
        row = tk.Frame(frame, bg=c["panel"])
        row.pack(anchor="w")

        def do_replace():
            replacement = filedialog.askopenfilename(
                title="Choose replacement TXT file",
                filetypes=[("Text files", "*.txt")]
            )
            if replacement:
                result["action"] = "replace"
                result["replacement"] = replacement
                dialog.destroy()

        def do_remove():
            result["action"] = "remove"
            dialog.destroy()

        def do_cancel():
            result["action"] = "cancel"
            dialog.destroy()

        RoundedButton(
            row, text="Choose Replacement", width=190, height=38,
            fill=c["button_bg"], outline=c["border"], text_color=c["button_fg"],
            hover_fill=c["accent"], active_fill=c["accent_2"],
            command=do_replace, parent_bg=c["panel"]
        ).pack(side="left", padx=(0, 8))
        RoundedButton(
            row, text="Remove From Chain", width=180, height=38,
            fill=c["button_soft"], outline=c["border"], text_color=c["button_soft_fg"],
            hover_fill=c["button_bg"], active_fill=c["button_bg"],
            command=do_remove, parent_bg=c["panel"]
        ).pack(side="left", padx=(0, 8))
        RoundedButton(
            row, text="Cancel Loading", width=150, height=38,
            fill=c["button_soft"], outline=c["border"], text_color=c["button_soft_fg"],
            hover_fill=c["danger"], active_fill=c["danger"],
            command=do_cancel, parent_bg=c["panel"]
        ).pack(side="left")

        dialog.wait_window()
        return result["action"], result["replacement"]

    def load_formula_from_path(self, path, generate_after=False, show_loaded_message=True):
        try:
            with open(path, "r", encoding="utf-8") as f:
                payload = json.load(f)
        except Exception as e:
            self.show_error("Load Error", f"Failed to load file:\n{e}")
            return False

        if "files" not in payload or not isinstance(payload["files"], list):
            self.show_error("Invalid File", "This JSON is not a valid formula preset.")
            return False

        resolved_files = []
        original_order = payload.get("file_order", [item.get("path", "") for item in payload["files"]])
        items_by_path = {item.get("path", ""): item for item in payload["files"]}

        ordered_items = []
        for op in original_order:
            if op in items_by_path:
                ordered_items.append(items_by_path[op])
        for item in payload["files"]:
            if item not in ordered_items:
                ordered_items.append(item)

        for item in ordered_items:
            original_path = item.get("path", "")
            final_path = original_path

            if not os.path.exists(final_path):
                action, replacement = self.ask_missing_file_dialog(original_path)
                if action == "cancel":
                    return False
                if action == "remove":
                    continue
                if action == "replace":
                    final_path = replacement
                    if not final_path:
                        continue

            resolved_files.append({
                "path": final_path,
                "amount_slider": item.get("amount_slider", 1),
                "custom_amount": item.get("custom_amount", ""),
            })

        for _, cfg in list(self.file_configs.items()):
            panel = cfg["row_widgets"].get("container")
            if panel:
                panel.destroy()

        self.file_configs.clear()
        self.result_data.clear()
        self.file_order.clear()

        self.current_formula_name = payload.get("name", "").strip()

        loaded_theme = payload.get("theme", self.theme_name)
        if loaded_theme in self.THEMES:
            self.theme_name = loaded_theme

        loaded_layout = payload.get("layout_mode", "line")
        if loaded_layout in ("line", "column"):
            self.layout_mode.set(loaded_layout)

        loaded_sound_mode = payload.get("sound_mode", "dice")
        if loaded_sound_mode in {"dice", "arcade_block", "cash_register", "soft_chime", "arcade_confirm"}:
            self.sound_mode.set(loaded_sound_mode)

        try:
            self.sound_volume.set(max(0.0, min(1.0, float(payload.get("sound_volume", 0.55)))))
        except Exception:
            self.sound_volume.set(0.55)

        self.sound_muted.set(bool(payload.get("sound_muted", False)))
        self.image_auto_open.set(bool(payload.get("image_auto_open", False)))

        loaded_image_folder = payload.get("image_folder", "")
        if isinstance(loaded_image_folder, str) and loaded_image_folder.strip():
            self.image_folder = loaded_image_folder.strip()

        for item in resolved_files:
            file_path = item["path"]
            try:
                items = self.load_items(file_path)
            except Exception as e:
                self.show_error("File Error", f"Could not read:\n{file_path}\n\n{e}")
                continue

            self.file_configs[file_path] = {
                "path": file_path,
                "items": items,
                "slider_var": tk.IntVar(value=max(1, min(10, int(item["amount_slider"]) or 1))),
                "custom_var": tk.StringVar(value=str(item["custom_amount"]) if item["custom_amount"] else ""),
                "row_widgets": {},
            }
            self.file_order.append(file_path)
            self._build_file_row(file_path)

        self.apply_theme()
        self.render_results()

        if show_loaded_message:
            shown_name = self.current_formula_name or os.path.basename(path)
            self.show_info("Loaded", f"Formula loaded:\n{shown_name}")

        if generate_after:
            self.generate_all()
        return True

    # =========================
    # Random image
    # =========================

    def update_image_folder_label(self):
        folder = self.image_folder if self.image_folder else ""
        if folder and os.path.isdir(folder):
            txt = f"Folder: {folder}"
        else:
            txt = "Folder: not selected"
        self.image_folder_label.configure(text=txt)

    def choose_image_folder(self):
        path = filedialog.askdirectory(title="Choose image folder")
        if not path:
            return
        self.image_folder = path
        self.update_image_folder_label()

    def open_random_image(self):
        folder = self.image_folder
        if not folder or not os.path.isdir(folder):
            self.show_warning("Image Folder", "Please choose a valid image folder first.")
            return

        exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
        images = [
            os.path.join(folder, f)
            for f in os.listdir(folder)
            if os.path.splitext(f)[1].lower() in exts
        ]
        if not images:
            self.show_warning("No Images", f"No supported images found in:\n{folder}")
            return

        path = random.choice(images)
        try:
            if sys.platform.startswith("win"):
                os.startfile(path)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
            self.play_sound("dialog")
        except Exception as e:
            self.show_error("Open Image Error", str(e))

    # =========================
    # File setup cards
    # =========================

    def _build_file_row(self, path):
        cfg = self.file_configs[path]

        container = RoundedPanel(
            self.files_inner,
            width=320,
            height=170,
            radius=16,
            padding=10,
            fill=self.color("panel_2"),
            outline=self.color("border"),
            stretch_content=True,
            parent_bg=self.color("panel")
        )
        container.pack(fill="x", padx=6, pady=6)

        content = container.content

        top = tk.Frame(content, bd=0, relief="flat")
        top.pack(fill="x", pady=(0, 6))

        filename = os.path.basename(path)
        lbl = tk.Label(
            top,
            text=filename,
            font=("Courier New", 12, "bold"),
            anchor="w",
            justify="left",
            wraplength=260,
            cursor="hand2"
        )
        lbl.pack(side="left", fill="x", expand=True)

        lbl.bind("<Button-1>", lambda e, p=path: self.open_file_external(p))

        body = tk.Frame(content, bd=0, relief="flat")
        body.pack(fill="x")

        path_lbl = tk.Label(
            body,
            text=path,
            anchor="w",
            justify="left",
            wraplength=300,
            font=("Courier New", 9)
        )
        path_lbl.pack(anchor="w", fill="x", pady=(0, 8))

        controls_box = tk.Frame(body, bd=0, relief="flat")
        controls_box.pack(fill="x", pady=(0, 8))

        amount_title = tk.Label(
            controls_box,
            text="Amount:",
            font=("Courier New", 10, "bold"),
            width=8,
            anchor="w"
        )
        amount_title.grid(row=0, column=0, sticky="w", padx=(0, 6))

        slider_value_lbl = tk.Label(
            controls_box,
            textvariable=cfg["slider_var"],
            font=("Courier New", 10, "bold"),
            width=2,
            anchor="center"
        )
        slider_value_lbl.grid(row=0, column=1, sticky="w", padx=(0, 6))

        slider = tk.Scale(
            controls_box,
            from_=1,
            to=10,
            orient="horizontal",
            showvalue=False,
            variable=cfg["slider_var"],
            length=120,
            resolution=1,
            bd=0,
            highlightthickness=0,
            sliderlength=16,
            relief="flat"
        )
        slider.grid(row=0, column=2, sticky="w", padx=(0, 10))

        custom_lbl = tk.Label(
            controls_box,
            text="Custom:",
            font=("Courier New", 10, "bold")
        )
        custom_lbl.grid(row=0, column=3, sticky="w", padx=(0, 4))

        custom_entry = tk.Entry(controls_box, textvariable=cfg["custom_var"], width=6)
        custom_entry.grid(row=0, column=4, sticky="w")

        bottom_row = tk.Frame(
           body,
           bd=0,
           relief="flat",
           bg=self.color("panel_2")
        )
        bottom_row.pack(fill="x")

        count_info = tk.Label(
            bottom_row,
           text=f"Available tokens: {len(cfg['items'])}",
           font=("Courier New", 9, "bold"),
           anchor="w",
           bg=self.color("panel_2"),
           fg=self.color("muted")
        )
        count_info.pack(side="left", pady=(0, 0))

        # ↓↓↓ НОВИЙ БЛОК КНОПОК ↓↓↓

        buttons = tk.Frame(bottom_row, bg=self.color("panel_2"))
        buttons.pack(side="right")


        down_icon = tk.Label(
            buttons,
            text="▼",
            font=("Courier New", 12, "bold"),
            cursor="hand2",
            bg=self.color("panel_2"),
            fg=self.color("accent_2")
        )
        down_icon.pack(side="left", padx=2)
        down_icon.bind("<Button-1>", lambda e, p=path: self.move_file_down(p))

        up_icon = tk.Label(
            buttons,
            text="▲",
            font=("Courier New", 12, "bold"),
            cursor="hand2",
            bg=self.color("panel_2"),
            fg=self.color("accent_2")
        )
        up_icon.pack(side="left", padx=2)
        up_icon.bind("<Button-1>", lambda e, p=path: self.move_file_up(p))
        

        replace_icon = tk.Label(
            buttons,
            text="🔁",
            font=("Courier New", 12, "bold"),
            cursor="hand2",
            bg=self.color("panel_2"),
            fg=self.color("accent_2")
        )
        replace_icon.pack(side="left", padx=2)
        replace_icon.bind("<Button-1>", lambda e, p=path: self.replace_file(p))


        delete_icon = tk.Label(
            buttons,
            text="✖",
            font=("Courier New", 14, "bold"),
            cursor="hand2",
            bg=self.color("panel_2"),
            fg=self.color("danger")
        )
        delete_icon.pack(side="left", padx=2)
        delete_icon.bind("<Button-1>", lambda e, p=path: self.remove_file(p))

        cfg["row_widgets"] = {
            "container": container,
            "top": top,
            "body": body,
            "controls_box": controls_box,
            "bottom_row": bottom_row,
            "filename_label": lbl,
            "path_label": path_lbl,
            "amount_title": amount_title,
            "slider_value_label": slider_value_lbl,
            "slider": slider,
            "buttons": buttons,
            "custom_label": custom_lbl,
            "custom_entry": custom_entry,
            "count_info": count_info,
            "delete_icon": delete_icon,
            "replace_icon": replace_icon,
            "up_icon": up_icon,
            "down_icon": down_icon,
        }
        self._refresh_file_row_theme(path)
        container.update_size_to_content()
        
    def _refresh_file_row_theme(self, path):
        if path not in self.file_configs:
            return
        c = self.THEMES[self.theme_name]
        cfg = self.file_configs[path]
        w = cfg["row_widgets"]

        w["container"].set_theme(c["panel_2"], c["border"], parent_bg=c["panel"])
        w["top"].configure(bg=c["panel_2"])
        w["body"].configure(bg=c["panel_2"])
        w["controls_box"].configure(bg=c["panel_2"])
        w["bottom_row"].configure(bg=c["panel_2"])
        w["buttons"].configure(bg=c["panel_2"])
        w["up_icon"].configure(
            bg=c["panel_2"],
            fg=c["accent_2"]
        )

        w["down_icon"].configure(
            bg=c["panel_2"],
            fg=c["accent_2"]
        )

        w["replace_icon"].configure(
            bg=c["panel_2"],
            fg=c["accent_2"]
        )

        w["delete_icon"].configure(
            bg=c["panel_2"],
            fg=c["danger"]
        )

        for key in [
            "filename_label", "path_label", "amount_title",
            "slider_value_label", "custom_label", "count_info"
        ]:
            w[key].configure(bg=c["panel_2"], fg=c["text"])

        w["count_info"].configure(fg=c["muted"])
        
        self._style_entry(w["custom_entry"])

        w["slider"].configure(
            bg=c["panel_2"],
            fg=c["text"],
            troughcolor=c["panel_3"],
            activebackground=c["accent"],
            highlightthickness=0,
            bd=0,
            font=("Courier New", 8, "bold"),
            sliderrelief="flat",
            relief="flat"
        )

    def remove_file(self, path):
        if path in self.file_configs:
            panel = self.file_configs[path]["row_widgets"]["container"]
            panel.destroy()
            del self.file_configs[path]
        if path in self.result_data:
            del self.result_data[path]
        self.file_order = [p for p in self.file_order if p != path]
        self.render_results()

    def move_file_up(self, path):
        if path not in self.file_order:
            return
        i = self.file_order.index(path)
        if i > 0:
            self.file_order[i], self.file_order[i - 1] = self.file_order[i - 1], self.file_order[i]
            self.rebuild_formula_ui()
            self.render_results()

    def move_file_down(self, path):
        if path not in self.file_order:
            return
        i = self.file_order.index(path)
        if i < len(self.file_order) - 1:
            self.file_order[i], self.file_order[i + 1] = self.file_order[i + 1], self.file_order[i]
            self.rebuild_formula_ui()
            self.render_results()

    # =========================
    # Generation
    # =========================

    def get_requested_amount(self, path):
        cfg = self.file_configs[path]
        custom = cfg["custom_var"].get().strip()
        if custom:
            if not custom.isdigit() or int(custom) <= 0:
                raise ValueError(f"Invalid custom amount in file:\n{os.path.basename(path)}")
            return int(custom)
        return int(cfg["slider_var"].get())

    def set_requested_amount(self, path, amount):
        if path not in self.file_configs:
            return
        amount = max(1, int(amount))
        cfg = self.file_configs[path]
        custom = cfg["custom_var"].get().strip()
        if custom:
            cfg["custom_var"].set(str(amount))
        else:
            if amount <= 10:
                cfg["slider_var"].set(amount)
            else:
                cfg["custom_var"].set(str(amount))

    @classmethod
    def normalize_words(cls, text):
        return {w.lower() for w in cls.WORD_RE.findall(text.lower())}

    def make_token_dict(self, path, text, locked=False):
        return {
            "text": text,
            "locked": locked,
            "words": self.normalize_words(text),
            "source_path": path,
        }

    def token_conflicts(self, candidate_text, existing_tokens):
        candidate_words = self.normalize_words(candidate_text)
        for token in existing_tokens:
            if token["text"].strip().lower() == candidate_text.strip().lower():
                return True
            if candidate_words & token["words"]:
                return True
        return False

    def pick_candidate(self, path, exclude_tokens=None, exclude_texts=None):
        exclude_tokens = exclude_tokens or []
        exclude_texts = set(x.strip().lower() for x in (exclude_texts or []))

        items = self.file_configs[path]["items"][:]
        random.shuffle(items)

        for item in items:
            if item.strip().lower() in exclude_texts:
                continue
            if not self.token_conflicts(item, exclude_tokens):
                return item

        random.shuffle(items)
        for item in items:
            if item.strip().lower() in exclude_texts:
                continue
            exact_dupe = any(token["text"].strip().lower() == item.strip().lower() for token in exclude_tokens)
            if not exact_dupe:
                return item

        random.shuffle(items)
        for item in items:
            if item.strip().lower() not in exclude_texts:
                return item

        return None

    def generate_tokens_for_file(self, path):
        amount = self.get_requested_amount(path)
        current = self.result_data.get(path, [])

        locked_tokens = [t for t in current if t["locked"]]
        unlocked_count = max(0, amount - len(locked_tokens))

        new_tokens = locked_tokens[:]
        exclude_texts = {t["text"].strip().lower() for t in new_tokens}

        for _ in range(unlocked_count):
            candidate = self.pick_candidate(path, exclude_tokens=new_tokens, exclude_texts=exclude_texts)
            if candidate is None:
                break
            token_dict = self.make_token_dict(path, candidate, locked=False)
            new_tokens.append(token_dict)
            exclude_texts.add(candidate.strip().lower())

        if len(new_tokens) > amount:
            new_tokens = new_tokens[:amount]

        self.result_data[path] = new_tokens

    def generate_all(self):
        if not self.file_configs:
            self.show_warning("No Files", "Please add at least one TXT file.")
            return

        self.play_generate_sound()

        try:
            for path in self.file_order:
                if path in self.file_configs:
                    self.generate_tokens_for_file(path)
        except Exception as e:
            self.show_error("Generate Error", str(e))
            return

        self.render_results()

        if self.image_auto_open.get():
            self.open_random_image()

    def reroll_token(self, path, index):
        if path not in self.result_data:
            return
        tokens = self.result_data[path]
        if index < 0 or index >= len(tokens):
            return
        if tokens[index]["locked"]:
            return

        self.play_generate_sound()

        others = [t for i, t in enumerate(tokens) if i != index]
        exclude_texts = {t["text"].strip().lower() for t in others}

        new_text = self.pick_candidate(path, exclude_tokens=others, exclude_texts=exclude_texts)
        if new_text is None:
            self.show_info("No Alternative", "Could not find a clean alternative without duplicate/word overlap.")
            return

        tokens[index] = self.make_token_dict(path, new_text, locked=False)
        self.render_results()

    def toggle_lock(self, path, index):
        if path not in self.result_data:
            return
        tokens = self.result_data[path]
        if index < 0 or index >= len(tokens):
            return

        tokens[index]["locked"] = not tokens[index]["locked"]
        self.play_sound("lock_on" if tokens[index]["locked"] else "lock_off")
        self.render_results()

    def copy_token_text(self, text):
        prepared = text.replace("-", " ")
        self.root.clipboard_clear()
        self.root.clipboard_append(prepared)
        self.root.update()
        self.play_sound("copy")

    def add_token_to_results(self, path):
        if path not in self.file_configs:
            return

        self.play_generate_sound()

        if path not in self.result_data:
            self.result_data[path] = []

        current_tokens = self.result_data[path]
        exclude_texts = {t["text"].strip().lower() for t in current_tokens}
        candidate = self.pick_candidate(path, exclude_tokens=current_tokens, exclude_texts=exclude_texts)

        if candidate is None:
            self.show_info("No Alternative", "Could not add a clean extra token without duplicate/word overlap.")
            return

        current_tokens.append(self.make_token_dict(path, candidate, locked=False))
        self.set_requested_amount(path, len(current_tokens))
        self.render_results()

    def delete_token(self, path, index):
        if path not in self.result_data:
            return
        tokens = self.result_data[path]
        if index < 0 or index >= len(tokens):
            return

        del tokens[index]
        self.play_sound("lock_off")

        new_amount = max(1, len(tokens))
        self.set_requested_amount(path, new_amount)

        if not tokens:
            self.result_data[path] = []

        self.render_results()

    # =========================
    # Result rendering
    # =========================

    def on_result_canvas_configure(self, event=None):
        try:
            self.result_canvas.itemconfig(self.result_canvas_window, width=self.result_canvas.winfo_width())
        except Exception:
            pass
        self.schedule_render_results()

    def schedule_render_results(self):
        if self._render_after_id is not None:
            try:
                self.root.after_cancel(self._render_after_id)
            except Exception:
                pass
        self._render_after_id = self.root.after(60, self._delayed_render_results)

    def _delayed_render_results(self):
        self._render_after_id = None
        self.render_results()

    def render_results(self):
        for child in self.result_inner.winfo_children():
            child.destroy()
        self.result_widgets.clear()

        if not self.file_configs:
            empty = tk.Label(
                self.result_inner,
                text="No files loaded.",
                font=("Courier New", 14, "bold"),
                bg=self.color("result_bg"),
                fg=self.color("accent_2")
            )
            empty.pack(anchor="w", padx=12, pady=12)
            return

        shown_any = False

        for path in self.file_order:
            if path not in self.file_configs:
                continue

            section = tk.Frame(self.result_inner, bd=0, relief="flat", bg=self.color("result_bg"))
            section.pack(fill="x", padx=10, pady=8)

            header = tk.Label(
                section,
                text=f"{os.path.basename(path).upper()}:",
                font=("Courier New", 10, "bold"),
                anchor="w",
                bg=self.color("result_bg"),
                fg=self.color("muted")
            )
            header.pack(fill="x", pady=(0, 6))

            tokens_frame = tk.Frame(section, bd=0, relief="flat", bg=self.color("result_bg"))
            tokens_frame.pack(fill="x")

            self.result_widgets[path] = {
                "section": section,
                "header": header,
                "tokens_frame": tokens_frame,
            }

            tokens = self.result_data.get(path, [])
            if not tokens:
                nores = tk.Label(
                    tokens_frame,
                    text="(no result yet)",
                    font=("Courier New", 11, "italic"),
                    bg=self.color("result_bg"),
                    fg=self.color("muted")
                )
                nores.pack(anchor="w")
                add_row = tk.Frame(tokens_frame, bg=self.color("result_bg"))
                add_row.pack(anchor="w", pady=(6, 0))
                self._render_add_button(add_row, path).pack(side="left")
                continue

            shown_any = True

            if self.layout_mode.get() == "line":
                self._render_tokens_flow(path, tokens_frame, tokens)
            else:
                self._render_tokens_column(path, tokens_frame, tokens)

        if shown_any:
            self.result_canvas.yview_moveto(0)

    def _render_add_button(self, parent, path):
        btn = RoundedButton(
            parent,
            text="+",
            width=34,
            height=34,
            radius=12,
            font=("Courier New", 16, "bold"),
            command=lambda p=path: self.add_token_to_results(p),
            fill=self.color("button_bg"),
            outline=self.color("border"),
            text_color=self.color("accent_2"),
            hover_fill=self.color("accent"),
            active_fill=self.color("accent"),
            parent_bg=parent.cget("bg")
        )
        return btn

    def _make_clickable_icon(self, parent, text, fg, bg, callback, font=("Courier New", 11, "bold")):
        lbl = tk.Label(
            parent,
            text=text,
            fg=fg,
            bg=bg,
            font=font,
            padx=6,
            pady=4,
            cursor="hand2"
        )
        lbl.bind("<Button-1>", lambda e: callback())
        return lbl

    def _render_token_widget(self, parent, path, index, token):
        is_locked = token["locked"]
        card_bg = self.color("locked_bg") if is_locked else self.color("token_bg")
        card_fg = self.color("locked_text") if is_locked else self.color("token_text")

        wrap = RoundedPanel(
            parent,
            radius=14,
            padding=5,
            fill=card_bg,
            outline=self.color("border"),
            stretch_content=False,
            parent_bg=self.color("result_bg")
        )

        inner = wrap.content
        inner.configure(bg=card_bg)

        lock_icon = "🔒" if is_locked else "🔓"
        lock_lbl = self._make_clickable_icon(
            inner,
            lock_icon,
            card_fg,
            card_bg,
            lambda: self.toggle_lock(path, index)
        )
        lock_lbl.pack(side="left", padx=(2, 6), pady=2)

        token_lbl = tk.Label(
            inner,
            text=token["text"],
            font=("Courier New", 16, "bold"),
            fg=card_fg,
            bg=card_bg,
            justify="left",
            anchor="w",
            padx=6,
            pady=4,
            cursor="hand2"
        )
        token_lbl.bind("<Button-1>", lambda e: self.reroll_token(path, index))
        token_lbl.pack(side="left", padx=(0, 4), pady=2)

        del_lbl = self._make_clickable_icon(
            inner,
            "✖",
            self.color("danger"),
            card_bg,
            lambda: self.delete_token(path, index)
        )
        del_lbl.pack(side="right", padx=(2, 2), pady=2)

        copy_lbl = self._make_clickable_icon(
            inner,
            "📋",
            self.color("button_fg"),
            self.color("copy_bg"),
            lambda: self.copy_token_text(token["text"])
        )
        copy_lbl.pack(side="right", padx=(2, 2), pady=2)

        wrap.update_size_to_content()
        return wrap

    def _render_tokens_flow(self, path, parent, tokens):
        flow = tk.Frame(parent, bd=0, relief="flat", bg=self.color("result_bg"))
        flow.pack(fill="x", anchor="w")

        self.root.update_idletasks()

        available_width = parent.winfo_width()
        if available_width <= 1:
            available_width = self.result_canvas.winfo_width() - 40
        if available_width <= 1:
            available_width = self.right_panel.winfo_width() - 80
        if available_width <= 1:
            available_width = 1000

        x = 0
        y = 0
        row_height = 0
        gap_x = 8
        gap_y = 8

        for i, token in enumerate(tokens):
            tok = self._render_token_widget(flow, path, i, token)
            tok.place(x=-9999, y=-9999)
            tok.update_idletasks()

            w = tok.winfo_reqwidth()
            h = tok.winfo_reqheight()

            if x > 0 and x + w > available_width:
                x = 0
                y += row_height + gap_y
                row_height = 0

            tok.place(x=x, y=y, width=w, height=h)

            x += w + gap_x
            row_height = max(row_height, h)

            if i < len(tokens) - 1:
                sep = tk.Label(
                    flow,
                    text=";",
                    font=("Courier New", 13, "bold"),
                    bg=self.color("result_bg"),
                    fg=self.color("muted")
                )
                sep.place(x=-9999, y=-9999)
                sep.update_idletasks()

                sw = sep.winfo_reqwidth()
                sh = sep.winfo_reqheight()

                if x > 0 and x + sw > available_width:
                    x = 0
                    y += row_height + gap_y
                    row_height = 0

                sep.place(x=x, y=y + max(0, (h - sh) // 2))
                x += sw + gap_x
                row_height = max(row_height, sh)

        add_btn = self._render_add_button(flow, path)
        add_btn.place(x=-9999, y=-9999)
        add_btn.update_idletasks()

        aw = add_btn.winfo_reqwidth()
        ah = add_btn.winfo_reqheight()

        if x > 0 and x + aw > available_width:
            x = 0
            y += row_height + gap_y
            row_height = 0

        add_btn.place(x=x, y=y, width=aw, height=ah)
        row_height = max(row_height, ah)

        total_height = y + row_height + 2
        flow.configure(height=total_height)
        flow.pack_propagate(False)

    def _render_tokens_column(self, path, parent, tokens):
        for i, token in enumerate(tokens):
            row = self._render_token_widget(parent, path, i, token)
            row.pack(anchor="w", pady=5)

        add_row = tk.Frame(parent, bg=self.color("result_bg"))
        add_row.pack(anchor="w", pady=(6, 0))
        self._render_add_button(add_row, path).pack(side="left")


if __name__ == "__main__":
    root = tk.Tk()
    app = RetroRandomApp(root)
    root.mainloop()