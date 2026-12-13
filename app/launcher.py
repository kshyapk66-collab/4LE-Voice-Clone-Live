#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
4LE Voice Clone Live — Windows launcher (Tkinter desktop window).

Engine: Seed-VC (Plachtaa/seed-vc) tiny realtime model, GPL-3.0.
Ye launcher apna code hai; voice conversion ka asal kaam Seed-VC
real-time-gui.py karta hai, jise ye sahi settings ke saath subprocess
me chalata hai. Credit About section aur README me saaf diya hai.

Reference voice kabhi kisi external service par upload nahi hoti.
Sab kuch local PC par chalta hai.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

VERSION = "v1.3.0"

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
SEEDVC_DIR = ROOT_DIR / "seed-vc"
VENV_PYTHON = ROOT_DIR / "venv" / "Scripts" / "python.exe"
if not VENV_PYTHON.exists():  # Linux par syntax/test ke liye fallback
    VENV_PYTHON = ROOT_DIR / "venv" / "bin" / "python"
DEFAULT_REFERENCE = ROOT_DIR / "reference" / "my_voice.wav"
SETTINGS_FILE = APP_DIR / "settings.json"
LOG_DIR = ROOT_DIR / "logs"
ENGINE_LOG = LOG_DIR / "engine.log"
TEST_DIR = ROOT_DIR / "test_output"
CONVERTED_DIR = ROOT_DIR / "converted_audio"
CONVERTED_LOG = LOG_DIR / "converted.log"
# Realtime wala tiny model install ke time seed-vc/checkpoints cache me
# download hota hai (download_models.py). Recorded clone me wahi
# checkpoint/config inference.py ko de do, taaki dobara bada model
# download na ho.
TINY_CHECKPOINT_NAME = "DiT_uvit_tat_xlsr_ema.pth"
TINY_CONFIG_NAME = "config_dit_mel_seed_uvit_xlsr_tiny.yml"
MIRROR_DIR = ROOT_DIR / "mirroring"   # user yahan mirror exe rakh sakta hai

# iPhone mirroring: koi reliable receiver is app ke andar embed nahi
# hota (UxPlay ko GStreamer/Bonjour runtime chahiye, USB wale ko Apple
# driver + Developer Mode). Isliye launcher PC par installed mirroring
# app dhundh kar ek click me kholta hai; na mile to official download
# guide deta hai. Sirf official/open-source, koi cracked bypass nahi.
# WiFi priority: ZenLink (user ke PC par pehle kaam kiya tha), phir
# uxplay-windows (FDH2/UxPlay ka Windows installer, GPL-3.0 engine),
# phir baaki. USB priority: Pane / iPhoneMirror / iMirror type apps.
MIRROR_APPS = {
    "wifi": [
        ("ZenLink", ["ZenLink.exe", "ZenLink Studio.exe"]),
        ("uxplay-windows (AirPlay)", ["uxplay-windows.exe", "uxplay.exe"]),
        ("AirServer", ["AirServer.exe"]),
        ("4LE Mirror", ["4LE Mirror.exe", "4LE-Mirror.exe"]),
        ("iPhoneMirror", ["iPhoneMirror.exe"]),
        ("iMirror", ["iMirror.exe"]),
    ],
    "usb": [
        ("Pane", ["Pane.exe"]),
        ("iPhoneMirror", ["iPhoneMirror.exe"]),
        ("iMirror", ["iMirror.exe"]),
        ("iDesktop", ["iDesktop.exe"]),
        ("IosScreenCaptureTool", ["IosScreenCaptureTool.exe"]),
        ("4LE Mirror", ["4LE Mirror.exe", "4LE-Mirror.exe"]),
    ],
}
MIRROR_DOWNLOADS = {
    "wifi": "https://github.com/leapbtw/uxplay-windows/releases",
    "usb": "https://github.com/teyboxv1/pane-iphone-mirror-windows/releases",
}

# Presets GTX 1660 Super 6GB ke hisaab se.
# Seed-VC README (RTX 3060 Laptop): steps=10, cfg=0.7, prompt=3s,
# block=0.18s, crossfade=0.04s, extra left=2.5s, right=0.02s,
# latency ~430ms, inference ~150ms/chunk.
# 1660 Super usse slow hai, isliye block time bada rakha hai taaki
# inference block time se kam rahe (warna awaaz atakegi).
# Algorithm delay approx = block_time*2 + extra_right + device ~100ms.
PRESETS = {
    "fast": {
        "label": "Fast",
        "diffusion_steps": 4,
        "inference_cfg_rate": 0.7,
        "max_prompt_length": 3.0,
        "block_time": 0.24,
        "crossfade_length": 0.04,
        "extra_time_ce": 2.5,
        "extra_time": 0.5,
        "extra_time_right": 0.02,
        "delay_text": "Fast (kam delay) — Delay estimate: ~550-750 ms "
                      "(GTX 1660 Super). Callout fast jayega, style thoda kam pakdega.",
    },
    "balanced": {
        "label": "Balanced",
        "diffusion_steps": 7,
        "inference_cfg_rate": 0.8,
        "max_prompt_length": 5.0,
        "block_time": 0.36,
        "crossfade_length": 0.05,
        "extra_time_ce": 2.5,
        "extra_time": 0.5,
        "extra_time_right": 0.04,
        "delay_text": "Delay estimate: ~750-950 ms (GTX 1660 Super). "
                      "Style aur delay dono balanced.",
    },
    "same": {
        "label": "Same Style",
        "diffusion_steps": 10,
        "inference_cfg_rate": 0.9,
        "max_prompt_length": 10.0,
        "block_time": 0.52,
        "crossfade_length": 0.06,
        "extra_time_ce": 3.0,
        "extra_time": 0.5,
        "extra_time_right": 0.06,
        "delay_text": "Same Style (best quality) — Delay estimate: "
                      "~1000-1300 ms (GTX 1660 Super). "
                      "Same tune/style sabse zyada, par callout late jayega. "
                      "OBS + mirroring saath ho to delay aur badh sakta hai.",
    },
}

# ---- Dark premium theme ----
BG = "#0d1117"
CARD = "#161b22"
CARD_BORDER = "#30363d"
TEXT = "#e6edf3"
MUTED = "#8b949e"
ACCENT = "#f5b301"       # 4LE gold
ACCENT_TEXT = "#1a1400"
GREEN = "#2ea043"
RED = "#da3633"
BTN = "#21262d"
BTN_ACTIVE = "#2d333b"


def log_line(msg):
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with open(LOG_DIR / "launcher.log", "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except Exception:
        pass


class Launcher(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"4LE Voice Clone Live {VERSION}")
        # Windows display scaling (125%/150%) par bhi window screen ke
        # andar rahe aur right side na kate, isliye size screen se lo.
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        win_w = min(820, int(screen_w * 0.92))
        win_h = min(990, int(screen_h * 0.92))
        self.geometry(f"{win_w}x{win_h}")
        self.minsize(min(620, win_w), min(760, win_h))
        self.configure(bg=BG)
        self._wrap_widgets = []
        self._devices_loaded_once = False
        self.bind("<Configure>", self._on_window_configure)

        self.reference_path = str(DEFAULT_REFERENCE)
        self.preset_key = "balanced"
        self.engine_proc = None
        self.engine_log_fh = None
        self.busy = False
        self.recorded_path = None        # pehle se recorded audio file
        self.recorded_duration = None    # second me, agar mil jaye
        self.clone_output_path = None    # clone hone ke baad ki file
        self.mirror_proc = None          # khula hua mirroring app
        self.devices_by_hostapi = {}   # hostapi -> {"input": [(name, idx)], "output": [...]}
        self.sd = None
        self._load_settings()
        self._build_ui()
        self.refresh_devices()
        self._refresh_state()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---------------- settings ----------------
    def _load_settings(self):
        try:
            if SETTINGS_FILE.exists():
                data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
                if data.get("reference_path") and Path(data["reference_path"]).exists():
                    self.reference_path = data["reference_path"]
                if data.get("preset") in PRESETS:
                    self.preset_key = data["preset"]
                self.saved_hostapi = data.get("hostapi", "")
                self.saved_input = data.get("input_device", "")
                self.saved_output = data.get("output_device", "")
                return
        except Exception:
            log_line("settings load fail:\n" + traceback.format_exc())
        self.saved_hostapi = ""
        self.saved_input = ""
        self.saved_output = ""

    def _save_settings(self):
        try:
            data = {
                "reference_path": self.reference_path,
                "preset": self.preset_key,
                "hostapi": self.hostapi_var.get(),
                "input_device": self.input_var.get(),
                "output_device": self.output_var.get(),
                # Consent jaan-boojh kar save nahi hota.
                # Har baar app khulne par tick karna padega.
            }
            SETTINGS_FILE.write_text(
                json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except Exception:
            log_line("settings save fail:\n" + traceback.format_exc())

    # ---------------- UI helpers ----------------
    def _on_window_configure(self, event):
        # Sirf root window ke resize par label wrap width badlo,
        # taaki chhoti width/scaling par text right side se na kate.
        if event.widget is not self:
            return
        wrap = max(280, event.width - 96)
        for w in self._wrap_widgets:
            try:
                if int(w.cget("wraplength")) != wrap:
                    w.config(wraplength=wrap)
            except Exception:
                pass

    def _card(self, parent, title):
        outer = tk.Frame(parent, bg=CARD, highlightbackground=CARD_BORDER,
                         highlightthickness=1)
        outer.pack(fill="x", padx=12, pady=(0, 9))
        tk.Label(outer, text=title, bg=CARD, fg=ACCENT,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        inner = tk.Frame(outer, bg=CARD)
        inner.pack(fill="x", padx=12, pady=(0, 10))
        return inner

    def _label(self, parent, text, muted=False, size=10, bold=False):
        lbl = tk.Label(parent, text=text, bg=CARD,
                       fg=MUTED if muted else TEXT,
                       font=("Segoe UI", size, "bold" if bold else "normal"),
                       wraplength=640, justify="left")
        self._wrap_widgets.append(lbl)
        return lbl

    def _button(self, parent, text, command, accent=False, danger=False):
        bg = ACCENT if accent else (RED if danger else BTN)
        fg = ACCENT_TEXT if accent else "#ffffff" if danger else TEXT
        b = tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                      activebackground=BTN_ACTIVE, activeforeground=TEXT,
                      relief="flat", bd=0, padx=6, pady=9,
                      font=("Segoe UI", 10, "bold"), cursor="hand2")
        return b

    def _combo(self, parent, var, values=None):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.map("Dark.TCombobox",
                  fieldbackground=[("readonly", BTN)],
                  foreground=[("readonly", TEXT)],
                  selectbackground=[("readonly", BTN)],
                  selectforeground=[("readonly", TEXT)])
        style.configure("Dark.TCombobox",
                        fieldbackground=BTN, background=BTN,
                        foreground=TEXT, arrowcolor=TEXT,
                        bordercolor=CARD_BORDER, lightcolor=CARD_BORDER,
                        darkcolor=CARD_BORDER)
        c = ttk.Combobox(parent, textvariable=var, values=values or [],
                         state="readonly", style="Dark.TCombobox", width=10,
                         font=("Segoe UI", 10))
        return c

    # ---------------- UI ----------------
    def _build_ui(self):
        header = tk.Frame(self, bg=BG)
        header.pack(fill="x", padx=14, pady=(14, 4))
        tk.Label(header, text=f"4LE  VOICE  CLONE  LIVE  {VERSION}",
                 bg=BG, fg=ACCENT,
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        sub = tk.Label(
            header,
            text="Tum bolo PC mic se, game me tumhari voice same tune / same style me jayegi. "
                 "Ya neeche recorded audio upload karke bina bole clone kar lo.",
            bg=BG, fg=MUTED, font=("Segoe UI", 10),
            wraplength=640, justify="left")
        sub.pack(anchor="w", pady=(2, 8))
        self._wrap_widgets.append(sub)

        # Footer pehle bottom par pack karo taaki scroll area ke
        # bawajood status/footer kabhi screen se bahar na jaye.
        footer = tk.Frame(self, bg=BG)
        footer.pack(side="bottom", fill="x", padx=14, pady=(4, 12))
        tk.Label(footer,
                 text=f"{VERSION}  •  Engine: Seed-VC (GPL-3.0)  •  Sab local PC par",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(side="left")
        tk.Button(footer, text="About / Credits", command=self.show_about,
                  bg=BG, fg=ACCENT, relief="flat", bd=0, padx=4,
                  font=("Segoe UI", 9, "bold"), cursor="hand2").pack(side="right")

        # Scrollable body: height kam pade (scaling/chhoti screen)
        # to cards scroll honge, right/bottom kuch nahi katega.
        canvas = tk.Canvas(self, bg=BG, highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical",
                                  command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        body = tk.Frame(canvas, bg=BG)
        body_id = canvas.create_window((0, 0), window=body, anchor="nw")

        def _sync_scroll(event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfigure(body_id, width=canvas.winfo_width())

        body.bind("<Configure>", _sync_scroll)
        canvas.bind("<Configure>", _sync_scroll)

        def _on_mousewheel(event):
            if canvas.winfo_height() >= body.winfo_reqheight():
                return
            delta = getattr(event, "delta", 0)
            if delta:
                canvas.yview_scroll(int(-delta / 120), "units")
            elif getattr(event, "num", None) == 4:
                canvas.yview_scroll(-1, "units")
            elif getattr(event, "num", None) == 5:
                canvas.yview_scroll(1, "units")

        self.bind_all("<MouseWheel>", _on_mousewheel)
        self.bind_all("<Button-4>", _on_mousewheel)
        self.bind_all("<Button-5>", _on_mousewheel)

        # --- Voice card ---
        v = self._card(body, "1.  VOICE  (reference)")
        self.voice_label = self._label(v, "", size=10)
        self.voice_label.pack(anchor="w")
        self._label(v, "Ye voice live conversion ke liye reference hai. "
                       "15-30 second ki saaf recording sabse best rehti hai.",
                    muted=True, size=9).pack(anchor="w", pady=(2, 8))
        row = tk.Frame(v, bg=CARD)
        row.pack(anchor="w")
        self._button(row, "Voice badlo (nayi audio upload)", self.change_voice).pack(side="left")
        self.consent_var = tk.BooleanVar(value=False)
        consent = tk.Checkbutton(
            v, text="Ye meri apni voice hai ya jiski hai uski permission hai",
            variable=self.consent_var, command=self._refresh_state,
            bg=CARD, fg=TEXT, selectcolor=BTN, activebackground=CARD,
            activeforeground=TEXT, font=("Segoe UI", 10, "bold"),
            wraplength=640, justify="left",
        )
        consent.pack(anchor="w", pady=(10, 0))
        self._wrap_widgets.append(consent)

        # --- Audio card ---
        a = self._card(body, "2.  AUDIO  (mic aur output)")
        self._label(a, "Device type", muted=True, size=9).pack(anchor="w")
        self.hostapi_var = tk.StringVar()
        self.hostapi_combo = self._combo(a, self.hostapi_var)
        self.hostapi_combo.pack(fill="x", pady=(2, 8))
        self.hostapi_combo.bind("<<ComboboxSelected>>", lambda e: self._fill_devices())

        self._label(a, "Mic (input) — jisse tum bologe", muted=True, size=9).pack(anchor="w")
        self.input_var = tk.StringVar()
        self.input_combo = self._combo(a, self.input_var)
        self.input_combo.pack(fill="x", pady=(2, 8))

        self._label(a, "Output — jahan changed voice jayegi "
                       "(iPhone cable wala USB sound card, ya Discord/OBS ke liye CABLE Input)",
                    muted=True, size=9).pack(anchor="w")
        self.output_var = tk.StringVar()
        self.output_combo = self._combo(a, self.output_var)
        self.output_combo.pack(fill="x", pady=(2, 4))
        self.output_combo.bind("<<ComboboxSelected>>",
                               lambda e: self._update_output_warning())
        self.output_warning = tk.Label(
            a, text="", bg=CARD, fg="#f0883e",
            font=("Segoe UI", 9, "bold"), wraplength=640, justify="left")
        self.output_warning.pack(anchor="w", pady=(0, 6))
        self._wrap_widgets.append(self.output_warning)

        row2 = tk.Frame(a, bg=CARD)
        row2.pack(anchor="w")
        self._button(row2, "Devices refresh karo", self.refresh_devices).pack(side="left")
        self.device_hint = self._label(a, "", muted=True, size=9)
        self.device_hint.pack(anchor="w", pady=(8, 0))

        # --- Quality card ---
        q = self._card(body, "3.  QUALITY  (preset)")
        prow = tk.Frame(q, bg=CARD)
        prow.pack(fill="x")
        # Grid uniform columns: teeno preset hamesha barabar width me
        # window ke andar fit rahenge, scaling par right side nahi katega.
        for col in range(3):
            prow.columnconfigure(col, weight=1, uniform="preset")
        self.preset_buttons = {}
        for col, (key, preset) in enumerate(PRESETS.items()):
            b = self._button(prow, preset["label"],
                             lambda k=key: self.set_preset(k))
            b.config(width=1)  # grid column jitna chahe shrink ho sake
            b.grid(row=0, column=col, sticky="ew",
                   padx=(0, 6) if col < 2 else (0, 0))
            self.preset_buttons[key] = b
        self.delay_label = self._label(q, "", muted=True, size=9)
        self.delay_label.pack(anchor="w", pady=(8, 0))

        # --- Live card ---
        live = self._card(body, "4.  LIVE")
        brow = tk.Frame(live, bg=CARD)
        brow.pack(fill="x")
        for col in range(2):
            brow.columnconfigure(col, weight=1, uniform="live")
        self.start_btn = self._button(brow, "▶  START LIVE", self.start_live, accent=True)
        self.start_btn.config(font=("Segoe UI", 13, "bold"), pady=12, width=1)
        self.start_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.stop_btn = self._button(brow, "■  STOP", self.stop_live, danger=True)
        self.stop_btn.config(font=("Segoe UI", 13, "bold"), pady=12, width=1)
        self.stop_btn.grid(row=0, column=1, sticky="ew")
        self.test_btn = self._button(
            live, "Test karo — 5 second bolo, changed voice suno", self.run_test)
        self.test_btn.pack(fill="x", pady=(10, 0))
        self.status_label = tk.Label(live, text="", bg=CARD, fg=TEXT,
                                     font=("Segoe UI", 10), wraplength=640,
                                     justify="left")
        self.status_label.pack(anchor="w", pady=(10, 0))
        self._wrap_widgets.append(self.status_label)

        # --- Recorded audio clone card ---
        # Bolna nahi padega: pehle se recorded audio file do, wo upar
        # loaded reference voice me badal kar converted_audio me save hogi.
        rec = self._card(body, "5.  RECORDED AUDIO CLONE  (bolna nahi padega)")
        self._label(
            rec,
            "Pehle se recording ki hui audio file chuno — wo upar loaded "
            "reference voice (tumhari voice) me badal jayegi. Mic par bolne "
            "ki zaroorat nahi hai.",
            muted=True, size=9).pack(anchor="w", pady=(0, 8))
        self.choose_recorded_btn = self._button(
            rec, "Recorded audio chuno (MP3/WAV)", self.choose_recorded_audio)
        self.choose_recorded_btn.pack(fill="x")
        self.recorded_label = self._label(
            rec, "Abhi koi recorded audio nahi chuni hai.", size=10)
        self.recorded_label.pack(anchor="w", pady=(8, 0))
        self.clone_btn = self._button(
            rec, "CLONE KARO", self.clone_recorded_audio, accent=True)
        self.clone_btn.config(font=("Segoe UI", 13, "bold"), pady=12)
        self.clone_btn.pack(fill="x", pady=(10, 0))
        crow = tk.Frame(rec, bg=CARD)
        crow.pack(fill="x", pady=(10, 0))
        for col in range(2):
            crow.columnconfigure(col, weight=1, uniform="clone")
        self.play_clone_btn = self._button(
            crow, "▶  Clone suno (Play)", self.play_clone)
        self.play_clone_btn.config(width=1)
        self.play_clone_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.open_folder_btn = self._button(
            crow, "Folder kholo", self.open_converted_folder)
        self.open_folder_btn.config(width=1)
        self.open_folder_btn.grid(row=0, column=1, sticky="ew")
        self.clone_status_label = tk.Label(
            rec, text="Recorded audio chuno, consent tick karo, phir CLONE KARO dabao.",
            bg=CARD, fg=TEXT, font=("Segoe UI", 10), wraplength=640,
            justify="left")
        self.clone_status_label.pack(anchor="w", pady=(10, 0))
        self._wrap_widgets.append(self.clone_status_label)

        # --- iPhone mirroring card (USB + WiFi) ---
        mir = self._card(body, "6.  IPHONE MIRRORING  (USB / WiFi)")
        self._label(
            mir,
            "iPhone ki screen PC par lao — WiFi (AirPlay) ya USB cable se. "
            "Button dabane par PC par installed mirroring app khul jayega; "
            "na mile to neeche download guide aayegi.",
            muted=True, size=9).pack(anchor="w", pady=(0, 8))
        mrow = tk.Frame(mir, bg=CARD)
        mrow.pack(fill="x")
        for col in range(2):
            mrow.columnconfigure(col, weight=1, uniform="mirror")
        self.mirror_wifi_btn = self._button(
            mrow, "📶  WiFi Mirroring Start", lambda: self.start_mirroring("wifi"),
            accent=True)
        self.mirror_wifi_btn.config(width=1, pady=11)
        self.mirror_wifi_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.mirror_usb_btn = self._button(
            mrow, "🔌  USB Mirroring Start", lambda: self.start_mirroring("usb"),
            accent=True)
        self.mirror_usb_btn.config(width=1, pady=11)
        self.mirror_usb_btn.grid(row=0, column=1, sticky="ew")
        crow2 = tk.Frame(mir, bg=CARD)
        crow2.pack(fill="x", pady=(8, 0))
        for col in range(2):
            crow2.columnconfigure(col, weight=1, uniform="mirror2")
        self.mirror_check_btn = self._button(
            crow2, "iPhone USB check karo", self.check_iphone_usb)
        self.mirror_check_btn.config(width=1)
        self.mirror_check_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.mirror_guide_btn = self._button(
            crow2, "Download / Guide kholo", self.open_mirror_guide)
        self.mirror_guide_btn.config(width=1)
        self.mirror_guide_btn.grid(row=0, column=1, sticky="ew")
        self.mirror_status_label = tk.Label(
            mir,
            text="WiFi: iPhone aur PC same WiFi par rakho, phir iPhone me "
                 "Control Center → Screen Mirroring → PC ka naam chuno.\n"
                 "USB: cable lagao, iPhone unlock karke Trust dabao, "
                 "Developer Mode ON rakho (Settings → Privacy & Security).",
            bg=CARD, fg=TEXT, font=("Segoe UI", 10), wraplength=640,
            justify="left")
        self.mirror_status_label.pack(anchor="w", pady=(10, 0))
        self._wrap_widgets.append(self.mirror_status_label)
        sach = tk.Label(
            mir,
            text="Sach ye hai: Mirroring = sirf screen PC par aati hai. "
                 "Changed voice game me cable se hi jayegi — upar Output me "
                 "USB sound card chuno (iPhone cable route), ya Discord/OBS "
                 "ke liye CABLE Input. Mirroring join karne se voice apne "
                 "aap game me nahi jayegi.\n"
                 "OBS tip: mirror window ko Window Capture me lo, mirror "
                 "audio OFF rakho warna echo aayega.",
            bg=CARD, fg="#f0883e", font=("Segoe UI", 9, "bold"),
            wraplength=640, justify="left")
        sach.pack(anchor="w", pady=(8, 0))
        self._wrap_widgets.append(sach)

        # --- Quality + no-delay setup card ---
        # Sach: zero delay possible nahi hai. USB mirroring sabse kam
        # delay, WiFi AirPlay audio me delay + cuts aate hain, isliye
        # game sound wired loopback se lena sabse tez aur saaf hai.
        qual = self._card(body, "7.  QUALITY + NO DELAY SETUP")
        self._label(
            qual,
            "Zero delay possible nahi hai — lekin sahi setup se delay "
            "itna kam ho jayega ki game me pata nahi chalega.",
            size=10, bold=True).pack(anchor="w", pady=(0, 8))

        self._label(qual, "A) Mirroring quality clean rakho",
                    size=10, bold=True).pack(anchor="w")
        self._label(
            qual,
            "Ranking: USB cable (sabse clean, sabse kam delay) > "
            "WiFi 5GHz > WiFi 2.4GHz (sabse zyada delay/cut).\n"
            "• WiFi par ho to iPhone aur PC dono 5GHz wale same WiFi "
            "par rakho, router paas rakho, beech me deewar kam rakho.\n"
            "• Mirror app me quality 1080p60 chuno (iPhone AirPlay ki "
            "max quality yahi hai, isse upar sirf upscale hota hai).\n"
            "• OBS me mirror window ko Window Capture se lo, canvas "
            "1080x1920 (vertical live), scaling filter Lanczos, "
            "encoder NVENC (GTX 1660 Super ka hardware encoder), "
            "bitrate 6000-8000 Kbps rakho taaki picture saaf rahe "
            "aur GPU par load bhi kam pade.",
            muted=True, size=9).pack(anchor="w", pady=(2, 8))

        self._label(qual, "B) Game sound bina delay ke (sabse zaroori)",
                    size=10, bold=True).pack(anchor="w")
        self._label(
            qual,
            "Game sound mirror se MAT lo — WiFi mirror audio me "
            "100-250ms delay aur beech-beech me cut aata hai.\n"
            "Wired loopback route (tez + saaf):\n"
            "iPhone → Lightning adapter → TRRS splitter → splitter ke "
            "HEADPHONE socket se aux cable → PC line-in / USB sound "
            "card ke mic input → wahan se apne headphone me suno.\n"
            "• Windows Sound settings me us line-in par 'Listen to "
            "this device' ON karo (ya OBS me monitoring ON karo).\n"
            "• OBS me mirror audio OFF rakho, game sound ke liye wahi "
            "line-in input chuno — warna double awaaz/echo aayega.\n"
            "• Sab audio devices ka sample rate 48000 Hz rakho "
            "(Windows Sound → device → Properties → Advanced), aur "
            "'Exclusive mode' wala tick hata do — rate alag-alag "
            "hone se resampling delay aur cut aata hai.",
            muted=True, size=9).pack(anchor="w", pady=(2, 8))

        self._label(qual, "C) Real time voice change — delay kam rakho",
                    size=10, bold=True).pack(anchor="w")
        self._label(
            qual,
            "• Game callout ke liye Fast preset rakho "
            "(delay estimate ~550-750ms). Balanced ~750-950ms, "
            "Same Style ~1000-1300ms — style zyada, callout late.\n"
            "• Device type MME ya Windows WASAPI rakho, WDM-KS par "
            "device/sample-rate ki dikkat aa sakti hai.\n"
            "• Mic aur output dono ka sample rate 48000 Hz match rakho.\n"
            "• Live ke time GPU par dusra heavy kaam (game render, "
            "dusra AI app) mat chalao — voice atakegi aur delay badhega.",
            muted=True, size=9).pack(anchor="w", pady=(2, 10))

        qrow = tk.Frame(qual, bg=CARD)
        qrow.pack(fill="x")
        for col in range(2):
            qrow.columnconfigure(col, weight=1, uniform="quality")
        self.delay_check_btn = self._button(
            qrow, "Delay Check karo", self.check_delay, accent=True)
        self.delay_check_btn.config(width=1, pady=11)
        self.delay_check_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.best_settings_btn = self._button(
            qrow, "Best Settings Lagao", self.apply_best_settings,
            accent=True)
        self.best_settings_btn.config(width=1, pady=11)
        self.best_settings_btn.grid(row=0, column=1, sticky="ew")
        self.quality_status_label = tk.Label(
            qual,
            text="Delay Check dabao — mic/output ka sample rate aur "
                 "settings check karke report dunga. "
                 "Best Settings se Fast preset + sahi device type lag jayega.",
            bg=CARD, fg=TEXT, font=("Segoe UI", 10), wraplength=640,
            justify="left")
        self.quality_status_label.pack(anchor="w", pady=(10, 0))
        self._wrap_widgets.append(self.quality_status_label)

    # ---------------- quality / delay ----------------
    @staticmethod
    def build_delay_report(hostapi, mic_name, out_name,
                           mic_rate, out_rate, preset_key):
        """Delay check ki Hinglish report lines. Asli delay measure
        nahi hota — sirf settings check hoti hain jo delay badhati
        ya ghatati hain. Stub test ke liye alag rakha hai."""
        lines = []
        hostapi = hostapi or ""
        if "WDM-KS" in hostapi:
            lines.append(
                "⚠ Device type WDM-KS hai — is par device naam aur "
                "sample rate ki dikkat aa sakti hai. Upar Device type "
                "me MME ya Windows WASAPI chuno.")
        elif hostapi in ("MME", "Windows WASAPI"):
            lines.append(f"✅ Device type {hostapi} sahi hai.")
        elif hostapi:
            lines.append(
                f"Device type {hostapi} hai — MME ya Windows WASAPI "
                "zyada safe rehta hai.")
        else:
            lines.append("⚠ Device type chuna hi nahi hai — pehle "
                         "upar Audio card me device chuno.")

        def _rate_text(name, rate):
            if rate:
                return f"{name or '(naam nahi)'} — {int(rate)} Hz"
            return f"{name or '(naam nahi)'} — sample rate pata nahi chala"

        lines.append("Mic: " + _rate_text(mic_name, mic_rate))
        lines.append("Output: " + _rate_text(out_name, out_rate))
        if mic_rate and out_rate:
            if int(mic_rate) == int(out_rate) == 48000:
                lines.append(
                    "✅ Dono ka sample rate 48000 Hz match hai — "
                    "resampling delay nahi aayega.")
            elif int(mic_rate) == int(out_rate):
                lines.append(
                    f"Sample rate dono ka {int(mic_rate)} Hz match hai. "
                    "48000 Hz kar sako to aur best rahega (Windows "
                    "Sound → device → Properties → Advanced).")
            else:
                lines.append(
                    "⚠ Mic aur output ka sample rate alag hai — isse "
                    "resampling delay aur awaaz cut ho sakti hai. Dono "
                    "ko 48000 Hz karo (Windows Sound → device → "
                    "Properties → Advanced, 'Exclusive mode' tick hatao).")

        out_low = (out_name or "").lower()
        if "speaker" in out_low:
            lines.append(
                "⚠ Output speaker par hai — changed voice speaker se "
                "sunegi, game me nahi jayegi. Game ke liye USB sound "
                "card, Discord/OBS ke liye CABLE Input chuno.")
        elif "cable input" in out_low:
            lines.append(
                "✅ Output CABLE Input hai — Discord/OBS route sahi hai.")
        elif out_name:
            lines.append(
                "✅ Output speaker nahi hai — cable route ke liye "
                "theek hai (USB sound card ho to best).")

        if preset_key == "fast":
            lines.append(
                "✅ Fast preset laga hai — game callout ke liye sabse "
                "kam delay (~550-750ms estimate).")
        elif preset_key == "balanced":
            lines.append(
                "Balanced preset hai (~750-950ms estimate). Callout "
                "late lage to Fast preset kar lo.")
        else:
            lines.append(
                "⚠ Same Style preset hai (~1000-1300ms estimate) — "
                "style sabse zyada par callout late jayega. Game ke "
                "liye Fast preset rakho.")
        lines.append(
            "Yaad rakho: ye settings check hai, asli delay measure "
            "nahi hua. Zero delay possible nahi — USB mirroring + "
            "wired game sound + Fast preset sabse kam delay wala "
            "setup hai.")
        return lines

    def _device_sample_rate(self, kind, name):
        idx = self._device_index(kind, name)
        if idx is None or self.sd is None:
            return None
        try:
            info = self.sd.query_devices(idx)
            rate = info.get("default_samplerate")
            return float(rate) if rate else None
        except Exception:
            log_line("sample rate check fail:\n" + traceback.format_exc())
            return None

    def check_delay(self):
        mic_name = self.input_var.get()
        out_name = self.output_var.get()
        lines = self.build_delay_report(
            self.hostapi_var.get(), mic_name, out_name,
            self._device_sample_rate("input", mic_name),
            self._device_sample_rate("output", out_name),
            self.preset_key)
        self.quality_status_label.config(text="\n".join(lines))

    def apply_best_settings(self):
        """Fast preset + MME/WASAPI prefer karo. Jo badla, status me
        saaf batao — user ki manual choice chupke se nahi badlegi."""
        changes = []
        if self.preset_key != "fast":
            old = PRESETS[self.preset_key]["label"]
            self.set_preset("fast")
            changes.append(
                f"Preset {old} → Fast kar diya (game ke liye sabse "
                "kam delay). Style zyada chahiye to upar se Balanced/"
                "Same Style wapas chun sakte ho.")
        current = self.hostapi_var.get()
        if current not in ("MME", "Windows WASAPI"):
            names = list(self.devices_by_hostapi.keys())
            target = None
            for pref in ("MME", "Windows WASAPI"):
                if pref in names:
                    target = pref
                    break
            if target:
                # Mic/output ke naam yaad rakho taaki naye device
                # type me wahi device wapas mil jaye.
                self.saved_input = self.input_var.get()
                self.saved_output = self.output_var.get()
                self.hostapi_var.set(target)
                self._fill_devices()
                changes.append(
                    f"Device type {current or '(koi nahi)'} → {target} "
                    "kar diya. Mic/output dobara check kar lo, naam "
                    "thoda alag dikh sakta hai.")
            elif current:
                changes.append(
                    f"Device type {current} hi rakha hai — is PC par "
                    "MME/WASAPI mila nahi.")
        if not changes:
            self.quality_status_label.config(
                text="✅ Best settings pehle se lagi hain — Fast preset "
                     f"aur device type {current} sahi hai. Ab Delay "
                     "Check dabakar sample rate bhi confirm kar lo.")
        else:
            self.quality_status_label.config(
                text="Best settings laga di hain:\n• " +
                     "\n• ".join(changes) +
                     "\nAb Delay Check dabakar sample rate confirm kar lo.")
        self._save_settings()

    # ---------------- devices ----------------
    def refresh_devices(self):
        self.devices_by_hostapi = {}
        try:
            import sounddevice as sd
            self.sd = sd
            devices = sd.query_devices()
            hostapis = sd.query_hostapis()
            for h in hostapis:
                ins, outs = [], []
                for idx in h["devices"]:
                    d = devices[idx]
                    if d["max_input_channels"] > 0:
                        ins.append((d["name"], idx))
                    if d["max_output_channels"] > 0:
                        outs.append((d["name"], idx))
                if ins or outs:
                    self.devices_by_hostapi[h["name"]] = {"input": ins, "output": outs}
        except Exception:
            self.sd = None
            log_line("device list fail:\n" + traceback.format_exc())

        names = list(self.devices_by_hostapi.keys())
        self.hostapi_combo["values"] = names
        if not names:
            self.hostapi_var.set("")
            self.input_combo["values"] = []
            self.output_combo["values"] = []
            self.device_hint.config(
                text="Audio devices nahi mile. Pehle 1-INSTALL.bat chalao, "
                     "phir app dobara kholo.")
            return
        # Auto-default me WDM-KS kabhi mat chuno: us par device naam /
        # sample-rate ki dikkat aa sakti hai. Saved settings me WDM-KS
        # ho tab bhi MME/WASAPI/DirectSound ko prefer karo.
        # Haan, user khud dropdown se WDM-KS chune to uski marzi
        # chalegi — refresh par uski manual choice nahi badlegi.
        current = self.hostapi_var.get()
        if self._devices_loaded_once and current in names:
            chosen = current
        else:
            chosen = None
            if self.saved_hostapi in names and \
                    "WDM-KS" not in self.saved_hostapi:
                chosen = self.saved_hostapi
            if not chosen:
                for pref in ("MME", "Windows WASAPI", "Windows DirectSound"):
                    if pref in names:
                        chosen = pref
                        break
            if not chosen:
                non_wdm = [n for n in names if "WDM-KS" not in n]
                chosen = non_wdm[0] if non_wdm else names[0]
        self.hostapi_var.set(chosen)
        self._devices_loaded_once = True
        self.device_hint.config(
            text="Tip: iPhone route ke liye output me USB sound card chuno. "
                 "Discord/OBS route ke liye output me 'CABLE Input' chuno.")
        self._fill_devices()

    @staticmethod
    def _match_device(saved, names):
        """Saved device naam dusre hostapi me thoda alag/truncated ho
        sakta hai (MME 31-char limit) — kareebi match dhundho."""
        if not saved:
            return None
        if saved in names:
            return saved
        for n in names:
            if saved.startswith(n) or n.startswith(saved):
                return n
        return None

    def _fill_devices(self):
        info = self.devices_by_hostapi.get(self.hostapi_var.get(),
                                           {"input": [], "output": []})
        ins = [n for n, _ in info["input"]]
        outs = [n for n, _ in info["output"]]
        self.input_combo["values"] = ins
        self.output_combo["values"] = outs
        matched_in = self._match_device(self.saved_input, ins)
        if matched_in:
            self.input_var.set(matched_in)
        elif ins and self.input_var.get() not in ins:
            self.input_var.set(ins[0])
        matched_out = self._match_device(self.saved_output, outs)
        if matched_out:
            self.output_var.set(matched_out)
        elif outs and self.output_var.get() not in outs:
            # VB-Cable mile to use pehle suggest karo, warna pehla output.
            cable = [o for o in outs if "CABLE Input" in o]
            self.output_var.set(cable[0] if cable else outs[0])
        self._update_output_warning()

    def _update_output_warning(self):
        out = (self.output_var.get() or "").lower()
        if "speaker" in out:
            self.output_warning.config(
                text="⚠ Output speaker par hai — changed voice speaker se "
                     "sunegi, game me nahi jayegi. Game ke liye USB sound "
                     "card ya CABLE Input chuno. (Sirf Test sunne ke liye "
                     "speaker theek hai.)")
        else:
            self.output_warning.config(text="")

    def _device_index(self, kind, name):
        info = self.devices_by_hostapi.get(self.hostapi_var.get(), {})
        for n, idx in info.get(kind, []):
            if n == name:
                return idx
        return None

    # ---------------- state ----------------
    def set_preset(self, key):
        self.preset_key = key
        self._refresh_state()

    def _refresh_state(self):
        self.voice_label.config(
            text=f"Voice loaded: {Path(self.reference_path).name}")
        for key, btn in self.preset_buttons.items():
            if key == self.preset_key:
                btn.config(bg=ACCENT, fg=ACCENT_TEXT)
            else:
                btn.config(bg=BTN, fg=TEXT)
        self.delay_label.config(text=PRESETS[self.preset_key]["delay_text"])
        running = self.engine_proc is not None and self.engine_proc.poll() is None
        can_start = self.consent_var.get() and not running and not self.busy
        self.start_btn.config(state="normal" if can_start else "disabled")
        self.stop_btn.config(state="normal" if running else "disabled")
        self.test_btn.config(
            state="normal" if (self.consent_var.get() and not running
                               and not self.busy) else "disabled")
        # Recorded clone: consent + file chuni ho, live/test/clone
        # me se kuch aur na chal raha ho.
        can_clone = (self.consent_var.get() and bool(self.recorded_path)
                     and not running and not self.busy)
        self.clone_btn.config(state="normal" if can_clone else "disabled")
        self.choose_recorded_btn.config(
            state="disabled" if self.busy else "normal")
        has_clone = bool(self.clone_output_path) and \
            Path(self.clone_output_path).exists()
        self.play_clone_btn.config(
            state="normal" if (has_clone and not self.busy) else "disabled")
        if not self.consent_var.get() and not running:
            self.set_status("Pehle upar consent wala tick karo, phir Start Live dabao.")
        elif not running and not self.busy:
            self.set_status("Ready hai. Mic aur output check karke Start Live dabao.")

    def set_status(self, text):
        self.status_label.config(text=text)

    # ---------------- voice ----------------
    def change_voice(self):
        path = filedialog.askopenfilename(
            title="Apni voice ki audio chuno (15-30 second, saaf awaaz)",
            filetypes=[("Audio files", "*.wav *.mp3 *.flac *.m4a *.ogg *.opus"),
                       ("All files", "*.*")])
        if not path:
            return
        self.reference_path = path
        # Nayi voice = consent dobara confirm karna padega.
        self.consent_var.set(False)
        self._save_settings()
        self._refresh_state()
        self.set_status(f"Nayi voice set ho gayi: {Path(path).name}. "
                        "Consent tick karke Start karo.")

    # ---------------- engine ----------------
    def _validate(self):
        if not Path(self.reference_path).exists():
            return "Reference voice file nahi mili. Voice badlo se dobara chuno."
        try:
            str(Path(self.reference_path).resolve()).encode("ascii")
        except UnicodeEncodeError:
            return ("Voice file ke path me Hindi/special characters hain, "
                    "engine use nahi utha payega. File ko C:\\4LE-Voice jaisi "
                    "simple jagah par rakho.")
        if not (SEEDVC_DIR / "real-time-gui.py").exists():
            return "Engine install nahi hai. Pehle 1-INSTALL.bat chalao."
        if not VENV_PYTHON.exists():
            return "Python environment nahi mila. Pehle 1-INSTALL.bat chalao."
        if not self.input_var.get() or not self.output_var.get():
            return "Mic aur output dono chuno. Devices refresh karke dekho."
        if self.input_var.get() == self.output_var.get():
            return ("Mic aur output ek hi device hai — echo aayega. "
                    "Output me USB sound card ya CABLE Input chuno.")
        return None

    def _write_engine_config(self):
        p = PRESETS[self.preset_key]
        config = {
            "reference_audio_path": str(Path(self.reference_path).resolve()),
            "sg_hostapi": self.hostapi_var.get(),
            "sg_wasapi_exclusive": False,
            "sg_input_device": self.input_var.get(),
            "sg_output_device": self.output_var.get(),
            "sr_type": "sr_model",
            "diffusion_steps": float(p["diffusion_steps"]),
            "inference_cfg_rate": float(p["inference_cfg_rate"]),
            "max_prompt_length": float(p["max_prompt_length"]),
            "block_time": float(p["block_time"]),
            "crossfade_length": float(p["crossfade_length"]),
            "extra_time_ce": float(p["extra_time_ce"]),
            "extra_time": float(p["extra_time"]),
            "extra_time_right": float(p["extra_time_right"]),
        }
        cfg_dir = SEEDVC_DIR / "configs" / "inuse"
        cfg_dir.mkdir(parents=True, exist_ok=True)
        (cfg_dir / "config.json").write_text(
            json.dumps(config, ensure_ascii=False), encoding="utf-8")
        return config

    def start_live(self):
        err = self._validate()
        if err:
            messagebox.showwarning("4LE Voice Clone Live", err)
            self.set_status(err)
            return
        self._save_settings()
        try:
            self._write_engine_config()
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            self.engine_log_fh = open(ENGINE_LOG, "w", encoding="utf-8",
                                      errors="replace")
            env = dict(os.environ)
            env["FOURLE_AUTOSTART"] = "1"
            env["PYTHONUNBUFFERED"] = "1"
            kwargs = {}
            if sys.platform.startswith("win"):
                kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
            self.engine_proc = subprocess.Popen(
                [str(VENV_PYTHON), "real-time-gui.py", "--fp16", "True"],
                cwd=str(SEEDVC_DIR), env=env,
                stdout=self.engine_log_fh, stderr=subprocess.STDOUT,
                **kwargs)
            log_line(f"engine start pid={self.engine_proc.pid} "
                     f"preset={self.preset_key}")
        except Exception:
            log_line("engine start fail:\n" + traceback.format_exc())
            messagebox.showerror(
                "Engine start nahi hua",
                "Engine start nahi ho paya. logs\\engine.log aur "
                "logs\\launcher.log dekho, ya check.bat chalao.")
            self.engine_proc = None
            self._refresh_state()
            return
        self.set_status("Model load ho raha hai... pehli baar 1-2 minute lag sakta hai. "
                        "Engine ki window khulegi, wahi live conversion chalega.")
        self._refresh_state()
        threading.Thread(target=self._watch_engine, daemon=True).start()

    def _watch_engine(self):
        proc = self.engine_proc
        announced = False
        while proc is not None and proc.poll() is None:
            if not announced:
                try:
                    text = ENGINE_LOG.read_text(encoding="utf-8",
                                                errors="replace")
                except Exception:
                    text = ""
                if "4LE_AUTOSTART_OK" in text:
                    announced = True
                    self.after(0, lambda: self.set_status(
                        "LIVE hai ✅  Ab bolo — changed voice output par ja rahi hai. "
                        "Band karne ke liye STOP dabao."))
                elif "4LE_AUTOSTART_FAIL" in text:
                    announced = True
                    self.after(0, lambda: self.set_status(
                        "Engine window khul gaya hai, lekin auto-start nahi hua. "
                        "Engine window me 'Start Voice Conversion' button dabao."))
            time.sleep(1.0)
        if proc is not None:
            code = proc.poll()
            log_line(f"engine band, exit code={code}")
            self.engine_proc = None
            try:
                if self.engine_log_fh:
                    self.engine_log_fh.close()
            except Exception:
                pass
            self.engine_log_fh = None
            self.after(0, lambda: (
                self.set_status("Live band ho gaya. Dobara Start Live dabao. "
                                "Agar error aaya ho to logs\\engine.log dekho."),
                self._refresh_state()))

    def stop_live(self):
        proc = self.engine_proc
        if proc is not None and proc.poll() is None:
            self.set_status("Live band ho raha hai...")
            try:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
            except Exception:
                log_line("engine stop fail:\n" + traceback.format_exc())
        self.engine_proc = None
        self._refresh_state()

    # ---------------- test record ----------------
    def run_test(self):
        err = self._validate()
        if err:
            messagebox.showwarning("4LE Voice Clone Live", err)
            self.set_status(err)
            return
        if self.sd is None:
            messagebox.showwarning(
                "Test nahi ho paya",
                "Audio library nahi mili. Pehle 1-INSTALL.bat chalao.")
            return
        self._save_settings()
        self.busy = True
        self._refresh_state()
        threading.Thread(target=self._test_worker, daemon=True).start()

    def _ui(self, fn):
        self.after(0, fn)

    def _test_worker(self):
        try:
            import soundfile as sf
            TEST_DIR.mkdir(parents=True, exist_ok=True)
            mic_idx = self._device_index("input", self.input_var.get())
            sr = 48000
            try:
                info = self.sd.query_devices(mic_idx)
                sr = int(info["default_samplerate"]) or 48000
            except Exception:
                pass
            for n in (3, 2, 1):
                self._ui(lambda n=n: self.set_status(
                    f"Test recording {n} second me shuru hogi... ready raho"))
                time.sleep(1)
            self._ui(lambda: self.set_status(
                "🔴 Bolo! 5 second record ho raha hai — kuch bhi bolo, "
                "jaise: 'Bhai enemy aaya, push karo!'"))
            rec = self.sd.rec(int(5 * sr), samplerate=sr, channels=1,
                              dtype="float32", device=mic_idx)
            self.sd.wait()
            src = TEST_DIR / "test_input.wav"
            sf.write(str(src), rec, sr)
            self._ui(lambda: self.set_status(
                "Record ho gaya. Ab tumhari voice me badal raha hai... "
                "pehli baar model download hoga, time lagega."))
            out_dir = TEST_DIR / "converted"
            out_dir.mkdir(parents=True, exist_ok=True)
            for old in out_dir.glob("vc_*.wav"):
                try:
                    old.unlink()
                except Exception:
                    pass
            cmd = [str(VENV_PYTHON), "inference.py",
                   "--source", str(src.resolve()),
                   "--target", str(Path(self.reference_path).resolve()),
                   "--output", str(out_dir.resolve()),
                   "--diffusion-steps", "25",
                   "--inference-cfg-rate", "0.9",
                   "--fp16", "True"]
            log_path = LOG_DIR / "test.log"
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            with open(log_path, "w", encoding="utf-8", errors="replace") as lf:
                result = subprocess.run(cmd, cwd=str(SEEDVC_DIR),
                                        stdout=lf, stderr=subprocess.STDOUT,
                                        timeout=1800)
            outputs = sorted(out_dir.glob("vc_*.wav"),
                             key=lambda p: p.stat().st_mtime, reverse=True)
            if result.returncode != 0 or not outputs:
                raise RuntimeError(
                    f"conversion fail (code {result.returncode}), "
                    "logs\\test.log dekho")
            final = TEST_DIR / "test_changed_voice.wav"
            data, file_sr = sf.read(str(outputs[0]), dtype="float32")
            sf.write(str(final), data, file_sr)
            self._ui(lambda: self.set_status(
                f"Test ready hai ✅  Suno — file save hai: {final}"))
            try:
                self.sd.play(data, file_sr)
                self.sd.wait()
            except Exception:
                if sys.platform.startswith("win"):
                    os.startfile(str(final))  # noqa: S606 - user ki apni file
        except Exception as exc:
            log_line("test fail:\n" + traceback.format_exc())
            self._ui(lambda: self.set_status(
                f"Test fail ho gaya: {exc}. logs\\test.log dekho, "
                "ya check.bat chalao."))
        finally:
            self.busy = False
            self._ui(self._refresh_state)

    # ---------------- recorded audio clone ----------------
    def set_clone_status(self, text):
        self.clone_status_label.config(text=text)

    @staticmethod
    def _audio_duration(path):
        """Duration second me, agar mil jaye. Na mile to None —
        is par kabhi crash nahi hona chahiye."""
        try:
            import soundfile as sf
            info = sf.info(str(path))
            if info.samplerate:
                return info.frames / float(info.samplerate)
        except Exception:
            pass
        try:
            from mutagen import File as MutagenFile
            audio = MutagenFile(str(path))
            if audio is not None and getattr(audio, "info", None) is not None:
                return float(audio.info.length)
        except Exception:
            pass
        return None

    def choose_recorded_audio(self):
        path = filedialog.askopenfilename(
            title="Pehle se recorded audio chuno (bolna nahi padega)",
            filetypes=[("Audio files", "*.mp3 *.wav *.m4a *.ogg *.flac *.opus"),
                       ("All files", "*.*")])
        if not path:
            return
        self.recorded_path = path
        self.recorded_duration = self._audio_duration(path)
        self.clone_output_path = None
        name = Path(path).name
        if self.recorded_duration:
            mins, secs = divmod(int(round(self.recorded_duration)), 60)
            self.recorded_label.config(
                text=f"Chuni hui audio: {name}  ({mins}:{secs:02d})")
        else:
            self.recorded_label.config(text=f"Chuni hui audio: {name}")
        if self.recorded_duration and self.recorded_duration > 60:
            self.set_clone_status(
                "⚠ Ye audio 60 second se lambi hai, clone me time zyada "
                "lagega. 1 minute tak ki audio sabse best rehti hai. "
                "Consent tick karke CLONE KARO dabao.")
        elif not self.consent_var.get():
            self.set_clone_status(
                "Audio mil gayi ✅  Upar consent wala tick karo, "
                "phir CLONE KARO dabao.")
        else:
            self.set_clone_status(
                "Audio mil gayi ✅  Ab CLONE KARO dabao — ye tumhari "
                "reference voice me badal jayegi.")
        self._refresh_state()

    @staticmethod
    def _find_tiny_model():
        """Install ke time download hua tiny checkpoint/config dhundho.
        Mile to (checkpoint, config), warna (None, None)."""
        cache = SEEDVC_DIR / "checkpoints"
        checkpoint = None
        config = None
        try:
            hits = sorted(cache.rglob(TINY_CHECKPOINT_NAME),
                          key=lambda p: p.stat().st_mtime, reverse=True)
            if hits:
                checkpoint = hits[0]
            hits = sorted(cache.rglob(TINY_CONFIG_NAME),
                          key=lambda p: p.stat().st_mtime, reverse=True)
            if hits:
                config = hits[0]
        except Exception:
            log_line("tiny model dhundhne me dikkat:\n" + traceback.format_exc())
        if config is None:
            repo_cfg = (SEEDVC_DIR / "configs" / "presets" / TINY_CONFIG_NAME)
            if repo_cfg.exists():
                config = repo_cfg
        if checkpoint is not None and config is not None:
            return checkpoint, config
        return None, None

    @staticmethod
    def build_clone_command(source, reference, output_dir):
        """Offline conversion ki command. Test me bhi yahi use hoti hai."""
        cmd = [str(VENV_PYTHON), "inference.py",
               "--source", str(Path(source).resolve()),
               "--target", str(Path(reference).resolve()),
               "--output", str(Path(output_dir).resolve()),
               "--diffusion-steps", "25",
               "--inference-cfg-rate", "0.9",
               "--fp16", "True"]
        checkpoint, config = Launcher._find_tiny_model()
        if checkpoint is not None:
            # Wahi tiny model jo live me chalta hai — dobara download nahi.
            cmd += ["--checkpoint", str(checkpoint.resolve()),
                    "--config", str(config.resolve())]
        return cmd

    @staticmethod
    def clone_output_name(source):
        stem = Path(source).stem
        stem = re.sub(r'[\\/:*?"<>|]+', "_", stem).strip() or "audio"
        return f"clone_{stem}.wav"

    def _validate_clone(self):
        if not self.recorded_path:
            return ("Pehle 'Recorded audio chuno' se apni recorded "
                    "audio file chuno.")
        if not Path(self.recorded_path).exists():
            return "Chuni hui audio file nahi mili. Dobara chuno."
        if not Path(self.reference_path).exists():
            return ("Reference voice file nahi mili. Upar 'Voice badlo' "
                    "se apni voice dobara chuno.")
        if not (SEEDVC_DIR / "inference.py").exists():
            return "Engine install nahi hai. Pehle 1-INSTALL.bat chalao."
        if not VENV_PYTHON.exists():
            return "Python environment nahi mila. Pehle 1-INSTALL.bat chalao."
        return None

    def clone_recorded_audio(self):
        if not self.consent_var.get():
            self.set_clone_status(
                "Pehle upar consent wala tick karo: 'Ye meri apni voice "
                "hai ya jiski hai uski permission hai'.")
            return
        err = self._validate_clone()
        if err:
            self.set_clone_status(err)
            return
        self._save_settings()
        self.busy = True
        self.clone_output_path = None
        self._refresh_state()
        long_note = ""
        if self.recorded_duration and self.recorded_duration > 60:
            long_note = " Audio lambi hai, time zyada lagega."
        self.set_clone_status(
            "Clone ho raha hai... GPU par kuch second lagega, pehli baar "
            "model load me time lagega. Window band mat karo." + long_note)
        threading.Thread(target=self._clone_worker, daemon=True).start()

    def _clone_worker(self):
        try:
            CONVERTED_DIR.mkdir(parents=True, exist_ok=True)
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            before = {p.name for p in CONVERTED_DIR.glob("vc_*.wav")}
            started = time.time()
            cmd = self.build_clone_command(
                self.recorded_path, self.reference_path, CONVERTED_DIR)
            log_line("recorded clone start: " + " ".join(cmd))
            kwargs = {}
            if sys.platform.startswith("win"):
                kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
            with open(CONVERTED_LOG, "w", encoding="utf-8",
                      errors="replace") as lf:
                result = subprocess.run(
                    cmd, cwd=str(SEEDVC_DIR), stdout=lf,
                    stderr=subprocess.STDOUT, timeout=3600, **kwargs)
            outputs = [p for p in CONVERTED_DIR.glob("vc_*.wav")
                       if p.name not in before
                       or p.stat().st_mtime >= started - 2]
            outputs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
            if result.returncode != 0 or not outputs:
                raise RuntimeError(
                    f"conversion fail (code {result.returncode})")
            final = CONVERTED_DIR / self.clone_output_name(self.recorded_path)
            if outputs[0].resolve() != final.resolve():
                shutil.move(str(outputs[0]), str(final))
            self.clone_output_path = str(final)
            log_line(f"recorded clone ready: {final}")
            self._ui(lambda: self.set_clone_status(
                f"Clone ready hai ✅  File save hai: {final}\n"
                "'Clone suno (Play)' dabakar sun lo."))
        except Exception as exc:
            log_line("recorded clone fail:\n" + traceback.format_exc())
            self._ui(lambda: self.set_clone_status(
                f"Clone fail ho gaya: {exc}. Log dekho: {CONVERTED_LOG} "
                "— ya check.bat chalao."))
        finally:
            self.busy = False
            self._ui(self._refresh_state)

    def play_clone(self):
        if not self.clone_output_path or \
                not Path(self.clone_output_path).exists():
            self.set_clone_status(
                "Abhi koi clone file nahi hai. Pehle CLONE KARO dabao.")
            return
        path = self.clone_output_path
        self.set_clone_status(f"Clone baj raha hai: {Path(path).name}")
        threading.Thread(target=self._play_worker, args=(path,),
                         daemon=True).start()

    def _play_worker(self, path):
        try:
            if self.sd is None:
                raise RuntimeError("audio library nahi mili")
            import soundfile as sf
            data, file_sr = sf.read(path, dtype="float32")
            # Jo output chuna hai wahi par bajao (speaker ho ya headphone).
            out_idx = self._device_index("output", self.output_var.get())
            self.sd.play(data, file_sr, device=out_idx)
            self.sd.wait()
            self._ui(lambda: self.set_clone_status(
                f"Clone sun liya ✅  File yahan hai: {path}"))
        except Exception:
            log_line("clone play fail:\n" + traceback.format_exc())
            # Fallback: Windows ke default player se kholo.
            try:
                if sys.platform.startswith("win"):
                    os.startfile(path)  # noqa: S606 - user ki apni file
                else:
                    subprocess.Popen(["xdg-open", path])
                self._ui(lambda: self.set_clone_status(
                    "Clone file default player me khol di hai."))
            except Exception:
                self._ui(lambda: self.set_clone_status(
                    f"Play nahi ho paya. 'Folder kholo' dabakar file "
                    f"khud chala lo: {path}"))

    def open_converted_folder(self):
        try:
            CONVERTED_DIR.mkdir(parents=True, exist_ok=True)
            if sys.platform.startswith("win"):
                os.startfile(str(CONVERTED_DIR))  # noqa: S606
            else:
                subprocess.Popen(["xdg-open", str(CONVERTED_DIR)])
        except Exception:
            log_line("folder kholna fail:\n" + traceback.format_exc())
            self.set_clone_status(
                f"Folder nahi khula. Khud kholo: {CONVERTED_DIR}")

    # ---------------- iPhone mirroring (USB / WiFi) ----------------
    @staticmethod
    def _mirror_search_dirs():
        dirs = [MIRROR_DIR, ROOT_DIR]
        for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA",
                    "APPDATA"):
            base = os.environ.get(env)
            if base:
                dirs.append(Path(base))
                dirs.append(Path(base) / "Programs")
        home = Path.home()
        dirs += [home / "Desktop", home / "Downloads", Path("C:/")]
        return dirs

    @classmethod
    def find_mirror_app(cls, kind, search_dirs=None, which=None):
        """Installed mirroring app dhundho. (naam, path) ya None.
        Pehle mirroring/ folder (user khud exe rakh sakta hai), phir
        PATH, phir Program Files / LocalAppData ke andar ek level."""
        which = which or shutil.which
        dirs = search_dirs if search_dirs is not None \
            else cls._mirror_search_dirs()
        for name, exes in MIRROR_APPS.get(kind, []):
            for exe in exes:
                for d in dirs:
                    try:
                        cand = Path(d) / exe
                        if cand.is_file():
                            return name, str(cand)
                        # Ek level andar: Program Files\<App>\<exe>
                        if Path(d).is_dir():
                            for sub in Path(d).glob(f"*/{exe}"):
                                if sub.is_file():
                                    return name, str(sub)
                    except Exception:
                        continue
                found = which(exe)
                if found:
                    return name, found
        return None

    def set_mirror_status(self, text):
        try:
            self.mirror_status_label.config(text=text)
        except Exception:
            pass

    def start_mirroring(self, kind):
        found = self.find_mirror_app(kind)
        if not found:
            if kind == "wifi":
                self.set_mirror_status(
                    "PC par koi WiFi mirroring app nahi mila.\n"
                    "Free open-source option: uxplay-windows install karo "
                    "('Download / Guide kholo' button se official page "
                    "khulega), ya ZenLink/AirServer jo pehle se ho wo "
                    "chalao. Install ke baad yahi button dabao.\n"
                    "Phir iPhone: same WiFi → Control Center → Screen "
                    "Mirroring → PC ka naam (uxplay-windows) chuno. "
                    "Firewall puche to Allow karo.")
            else:
                self.set_mirror_status(
                    "PC par koi USB mirroring app nahi mila.\n"
                    "Free open-source option: Pane install karo "
                    "('Download / Guide kholo' button se official page "
                    "khulega). Dhyaan do: Pane/iDesktop type USB mirror "
                    "ko naye iOS par hi picture milti hai aur Developer "
                    "Mode ON chahiye.\n"
                    "Cable lagao, iPhone unlock karke Trust dabao, Apple "
                    "Devices/iTunes (USB driver ke liye) installed rakho. "
                    "Install ke baad yahi button dabao.")
            return
        name, path = found
        try:
            kwargs = {"cwd": str(Path(path).parent)}
            if sys.platform.startswith("win"):
                kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
            self.mirror_proc = subprocess.Popen([path], **kwargs)
            log_line(f"mirroring start ({kind}): {name} -> {path}")
            if kind == "wifi":
                self.set_mirror_status(
                    f"{name} khul gaya ✅  Ab iPhone me: same WiFi rakho → "
                    "Control Center → Screen Mirroring → PC ka naam chuno. "
                    "Screen PC par aa jayegi.\n"
                    "Voice ke liye upar Output me USB sound card (cable "
                    "route) ya CABLE Input (Discord/OBS) chuna rakho.")
            else:
                self.set_mirror_status(
                    f"{name} khul gaya ✅  iPhone cable se lagao, unlock "
                    "karke Trust dabao. Screen usi app ki window me "
                    "aayegi.\n"
                    "Voice ke liye upar Output me USB sound card (cable "
                    "route) ya CABLE Input (Discord/OBS) chuna rakho.")
        except Exception:
            log_line("mirroring launch fail:\n" + traceback.format_exc())
            self.set_mirror_status(
                f"{name} khul nahi paya ({path}). Use khud double-click "
                "karke chalao, ya 'Download / Guide kholo' se dobara "
                "install karo.")

    def check_iphone_usb(self):
        self.set_mirror_status("iPhone USB check ho raha hai...")
        threading.Thread(target=self._check_iphone_usb_worker,
                         daemon=True).start()

    def _check_iphone_usb_worker(self):
        msg = self.detect_iphone_usb()
        self._ui(lambda: self.set_mirror_status(msg))

    @staticmethod
    def detect_iphone_usb(runner=None):
        """USB par iPhone dikh raha hai ya nahi — Hinglish jawab.
        pymobiledevice3 ho to usbmux list, warna Apple Mobile Device
        Service ki haalat. Kuch bhi pakka na mile to jhooth nahi."""
        runner = runner or subprocess.run
        if not sys.platform.startswith("win"):
            return ("USB check sirf Windows PC par hoga. Cable lagakar "
                    "wahan 'iPhone USB check karo' dabao.")
        # 1) pymobiledevice3 (venv me ho to sabse pakka jawab)
        for py in (str(VENV_PYTHON), sys.executable):
            try:
                r = runner([py, "-m", "pymobiledevice3", "usbmux", "list"],
                           capture_output=True, text=True, timeout=20)
                out = (r.stdout or "") + (r.stderr or "")
                if "Identifier" in out or "SerialNumber" in out:
                    return ("iPhone USB par mil gaya ✅  Ab 'USB Mirroring "
                            "Start' dabao. Trust/Developer Mode manga to "
                            "iPhone par allow kar dena.")
                if r.returncode == 0 and out.strip() in ("[]", ""):
                    return ("iPhone USB par nahi dikha. Cable badal kar "
                            "dekho (data cable ho), iPhone unlock rakho, "
                            "Trust dabao, aur Apple Devices/iTunes "
                            "installed rakho (USB driver usi se aata hai).")
            except Exception:
                continue
        # 2) Apple Mobile Device Service chal rahi hai ya nahi
        try:
            r = runner(["sc", "query", "Apple Mobile Device Service"],
                       capture_output=True, text=True, timeout=15)
            out = (r.stdout or "") + (r.stderr or "")
            if "RUNNING" in out:
                return ("Apple USB driver service chal rahi hai, lekin "
                        "iPhone pakka confirm nahi hua. Cable lagao, "
                        "iPhone unlock karke Trust dabao, phir 'USB "
                        "Mirroring Start' dabao.")
            return ("Apple Mobile Device Service nahi mili/chal nahi "
                    "rahi. Pehle Apple Devices ya iTunes official site "
                    "se install karo (USB driver usi se aata hai), phir "
                    "cable lagakar dobara check karo.")
        except Exception:
            return ("USB check nahi ho paya. Cable lagao, iPhone unlock "
                    "karke Trust dabao, phir 'USB Mirroring Start' dabao.")

    def open_mirror_guide(self):
        # Dono official download page kholo — WiFi aur USB.
        try:
            import webbrowser
            webbrowser.open(MIRROR_DOWNLOADS["wifi"])
            webbrowser.open(MIRROR_DOWNLOADS["usb"])
            self.set_mirror_status(
                "Browser me do official page khul gaye hain:\n"
                "• WiFi ke liye uxplay-windows (free, open-source) — "
                "latest release download karke install karo, Firewall "
                "puche to Allow karo.\n"
                "• USB ke liye Pane (free, open-source) — Pane.exe "
                "download karo. Naye iOS + Developer Mode chahiye.\n"
                "Install ke baad wapas yahi aakar WiFi/USB button dabao. "
                "Ya mirror exe ko app ke 'mirroring' folder me rakh do, "
                "button khud dhundh lega.")
        except Exception:
            log_line("mirror guide fail:\n" + traceback.format_exc())
            self.set_mirror_status(
                "Guide page nahi khula. Browser me khud kholo:\n"
                + MIRROR_DOWNLOADS["wifi"] + "\n"
                + MIRROR_DOWNLOADS["usb"])

    # ---------------- about / close ----------------
    def show_about(self):
        messagebox.showinfo(
            "About / Credits",
            f"4LE Voice Clone Live {VERSION}\n\n"
            "Naya v1.3.0: Quality + No Delay Setup card — mirroring "
            "quality clean, game sound wired loopback se bina delay, "
            "real time voice ke liye Fast preset salah, Delay Check "
            "aur Best Settings button.\n"
            "v1.2.0: iPhone Mirroring (USB + WiFi) card — installed "
            "mirroring app ek click me khulta hai, na mile to official "
            "download guide milti hai. Mirroring sirf screen laata hai; "
            "changed voice game me cable/virtual mic se hi jayegi.\n"
            "v1.1.0: Recorded Audio Clone — pehle se recorded audio "
            "upload karo, bina bole wo tumhari reference voice me badal "
            "jayegi (converted_audio folder me save hogi).\n\n"
            "Mirroring tools (alag se install hote hain, is app me "
            "embed nahi hain): uxplay-windows / FDH2-UxPlay (GPL-3.0), "
            "Pane (GPL-3.0). Unka credit unhi ka hai.\n\n"
            "Launcher aur pack: 4LE (hamara apna code).\n\n"
            "Voice conversion engine: Seed-VC\n"
            "Repo: github.com/Plachtaa/seed-vc\n"
            "Licence: GPL-3.0 — engine ka credit aur licence yahi hai, "
            "chhupaya nahi gaya hai.\n\n"
            "Reference voice kabhi kisi external service par upload nahi hoti. "
            "Sab conversion tumhare PC par local hota hai.\n\n"
            "Sirf apni voice ya permission wali voice use karo. "
            "Kisi aur ki voice bina permission clone karna galat hai.")

    def _on_close(self):
        self._save_settings()
        if self.engine_proc is not None and self.engine_proc.poll() is None:
            if messagebox.askyesno(
                    "Live chal raha hai",
                    "Live voice abhi chal rahi hai. App band karne se live "
                    "bhi band ho jayegi. Band karu?"):
                self.stop_live()
            else:
                return
        self.destroy()


if __name__ == "__main__":
    try:
        app = Launcher()
        app.mainloop()
    except Exception:
        log_line("launcher crash:\n" + traceback.format_exc())
        raise
