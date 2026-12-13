#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Seed-VC tiny realtime model ke files pehle se download karta hai,
taaki pehli baar Start dabane par lamba wait na ho.

Ye script seed-vc folder ke andar se chalti hai (1-INSTALL.bat waisa
hi karta hai), kyunki Seed-VC apna model cache ./checkpoints me rakhta
hai. Sirf model files download hoti hain — tumhari voice kahin upload
nahi hoti.
"""

import os
import sys


def main():
    seedvc_dir = os.path.dirname(os.path.abspath(__file__))
    # app/ se ek upar pack root, uske andar seed-vc/
    seedvc_dir = os.path.join(os.path.dirname(seedvc_dir), "seed-vc")
    if not os.path.isdir(seedvc_dir):
        print("[model] seed-vc folder nahi mila:", seedvc_dir)
        return 1
    os.chdir(seedvc_dir)
    sys.path.insert(0, seedvc_dir)

    from hf_utils import load_custom_model_from_hf

    print("[model] Seed-VC tiny model download ho raha hai...")
    dit_path, cfg_path = load_custom_model_from_hf(
        "Plachta/Seed-VC",
        "DiT_uvit_tat_xlsr_ema.pth",
        "config_dit_mel_seed_uvit_xlsr_tiny.yml",
    )
    print("[model] DiT model:", dit_path)
    print("[model] Config:", cfg_path)

    print("[model] Style encoder (CAMPPlus) download ho raha hai...")
    print("[model] CAMPPlus:", load_custom_model_from_hf(
        "funasr/campplus", "campplus_cn_common.bin", config_filename=None))

    print("[model] Vocoder (HiFT) download ho raha hai...")
    print("[model] HiFT:", load_custom_model_from_hf(
        "FunAudioLLM/CosyVoice-300M", "hift.pt", None))

    print("[model] Speech encoder (wav2vec2-xls-r-300m, ~1.2GB) "
          "download ho raha hai, time lagega...")
    from huggingface_hub import snapshot_download
    path = snapshot_download("facebook/wav2vec2-xls-r-300m")
    print("[model] XLSR encoder:", path)

    print("[model] Saare model files ready hain.")
    print("[model] Note: VAD model pehli baar engine khulne par "
          "apne aap download hoga (internet chahiye hoga).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
