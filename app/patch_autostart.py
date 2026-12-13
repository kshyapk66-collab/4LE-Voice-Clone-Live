#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Seed-VC real-time-gui.py me chhota sa auto-start patch lagata hai.

Wajah: Seed-VC ki apni window me settings pehle se bhari hoti hain
(launcher config.json likh deta hai), lekin conversion shuru karne ke
liye us window ka "Start Voice Conversion" button dabana padta hai.
Ye patch sirf itna karta hai ki agar FOURLE_AUTOSTART=1 environment
variable set ho, to window khulte hi wahi start wala kaam apne aap
ho jaye. Patch na lage to bhi engine manual button se chalega.

Seed-VC GPL-3.0 hai; ye patch usi licence ke andar hai aur original
file ka backup real-time-gui.py.4le-bak naam se banta hai.
"""

import shutil
import sys
from pathlib import Path

MARKER = "FOURLE_AUTOSTART"

OLD = '''            self.window = sg.Window("Seed-VC - GUI", layout=layout, finalize=True)
            self.event_handler()'''

NEW = '''            self.window = sg.Window("Seed-VC - GUI", layout=layout, finalize=True)
            # 4LE auto-start patch (Seed-VC GPL-3.0): launcher ne settings
            # pehle se config me likh di hain, isliye conversion apne aap
            # shuru kar do. Fail ho to manual button phir bhi chalega.
            if os.environ.get("FOURLE_AUTOSTART") == "1":
                try:
                    _keys = ["reference_audio_path", "sg_hostapi",
                             "sg_wasapi_exclusive", "sg_input_device",
                             "sg_output_device", "sr_model", "sr_device",
                             "diffusion_steps", "inference_cfg_rate",
                             "max_prompt_length", "block_time",
                             "crossfade_length", "extra_time_ce",
                             "extra_time", "extra_time_right"]
                    _values = {k: self.window[k].get() for k in _keys}
                    if self.set_values(_values):
                        self.start_vc()
                        print("4LE_AUTOSTART_OK", flush=True)
                    else:
                        print("4LE_AUTOSTART_FAIL: set_values false", flush=True)
                except Exception as _e:
                    print(f"4LE_AUTOSTART_FAIL: {_e}", flush=True)
            self.event_handler()'''


def main():
    if len(sys.argv) < 2:
        print("Usage: patch_autostart.py <seed-vc folder>")
        return 2
    target = Path(sys.argv[1]) / "real-time-gui.py"
    if not target.exists():
        print(f"[patch] file nahi mili: {target}")
        return 1
    text = target.read_text(encoding="utf-8")
    if MARKER in text:
        print("[patch] auto-start patch pehle se laga hai, kuch nahi kiya.")
        return 0
    if OLD not in text:
        print("[patch] WARNING: expected code nahi mila, patch nahi laga.")
        print("[patch] Engine chalega, lekin uski window me "
              "'Start Voice Conversion' khud dabana padega.")
        return 1
    backup = target.with_suffix(".py.4le-bak")
    if not backup.exists():
        shutil.copy2(target, backup)
    target.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    print("[patch] auto-start patch lag gaya. Backup:", backup.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
