# 4LE Voice Clone Live v2.0.1 Next Level

Ek hi software: recorded audio clone + real time voice changer + iPhone mirroring (USB/WiFi) + OBS vertical live setup, BGMI gaming ke liye (PC + iPhone 14 Pro Max).

**Sirf apni voice ya permission wali voice ke liye hai.** App me consent tick zaroori hai. Reference voice kabhi upload nahi hoti, sab local PC par chalta hai.

## Kya karta hai

1. **AI Voice Change flow (sabse upar)** — audio do (bada VOICE BADLO button) → clone ready → mic se bolo → samne wala wahi cloned voice sune. Output route bada dikhta hai: game ke liye USB sound card, Discord/OBS ke liye CABLE Input, speaker par laal warning. Sirf apni/permission wali voice; famous person ki voice clone ka feature nahi hai.
2. **Natural Voice** — AI/robot jaisi voice na lage: dashboard status, Fast / Natural / Sabse Natural preset tradeoff, recorded clone sabse achhi quality (steps 25, CFG 0.9), reference quality check (duration/volume/shor/pitch) Hinglish warning ke saath. 100% insaan jaisi guarantee koi AI nahi de sakta — saaf reference + Natural preset + saaf mic se AI wala ehsaas sabse kam hoga.
3. **Dashboard** — Voice / Mirroring / Output / OBS / Delay / Natural Voice / Mirror Quality, sab ready hai ya nahi ek nazar me green-peela-laal.
4. **ONE CLICK STREAM SETUP** — ek button: Best Settings, mirroring app khulega, OBS khulega, step-by-step checklist. Consent + START LIVE user khud dabata hai.
5. **Recorded Audio Clone (bolna nahi padega)** — pehle se recorded MP3/WAV upload karo, wo loaded reference voice me badal jayegi. Play karke suno, file `converted_audio/` me save hogi.
6. **Live Voice** — PC mic se bolo, changed voice game/Discord/OBS me jayegi (USB sound card + cable route iPhone ke liye, ya VB-CABLE Discord/OBS ke liye).
7. **iPhone Mirroring (USB + WiFi)** — installed mirroring app ek click me khulta hai (USB ke liye iPhoneMirror best, WiFi ke liye ZenLink/uxplay-windows); na mile to official download guide. Mirroring sirf screen laata hai, changed voice cable/virtual mic se hi game me jayegi.
8. **Quality + No Delay Setup + 8K ka sach** — real 8K mirroring possible nahi (AirPlay ~1080p, iPhone 14 Pro Max screen 1290x2796; 8K matlab sirf upscale). Best recipe: USB sabse saaf > WiFi 5GHz 1080p60 > 2.4GHz, mirror window fullscreen, OBS Window Capture, canvas 1080x1920, Lanczos, NVENC, bitrate 6000-8000. Recording ke liye 4K/8K upscale salah alag hai (live ke liye nahi, delay badhega). Game sound wired loopback, Delay Check + Best Settings (Natural preset). Zero delay possible nahi.
9. **Modules + OBS Connect** — har engine ki haalat aur official download button ek jagah; OBS se connect karke canvas 1080x1920 check.

## Modules architecture

Har kaam ka best open-source engine alag module me joda hai (`modules/` folder). Jo driver/runtime ki wajah se embed nahi ho sakta, wo official download se alag install hota hai aur app use auto-detect kar leti hai. GPL code subprocess/module boundary par rehta hai, credit [CREDITS.md](CREDITS.md) me saaf hai.

| Module | Engine | License |
|---|---|---|
| Voice clone + live | [Seed-VC](https://github.com/Plachtaa/seed-vc) | GPL-3.0 |
| Mirroring USB+WiFi | [iPhoneMirror (RayrenSX)](https://github.com/RayrenSX/iPhoneMirror) | GPL-3.0 |
| Mirroring WiFi | [uxplay-windows](https://github.com/leapbtw/uxplay-windows) / [UxPlay](https://github.com/FDH2/UxPlay) | GPL-3.0 |
| OBS live + canvas check | [OBS Studio](https://obsproject.com) + [obs-websocket](https://github.com/obsproject/obs-websocket) | GPL-2.0 |
| Virtual mic | [VB-CABLE](https://vb-audio.com/Cable/) | Freeware |
| Clean voice | [RNNoise](https://github.com/xiph/rnnoise) / [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) | BSD / MIT-Apache-2.0 |

## Windows exe (sabse aasan) — v2.0.1

GitHub **Release** se `4LE-Voice-Clone-Live.exe` download karo, simple
folder me rakho (jaise `C:\4LE-Voice-Clone-Live`; purana app folder hai
to exe usi me rakho — wahi ka engine/voice chalegi), double-click karo.
Engine install na ho to app pehle run par setup chalane ko puchegi
(pehli baar 5-7 GB download: Python, PyTorch CUDA, Seed-VC, model).
**Voice exe ke andar nahi hoti** (privacy) — apni voice app me VOICE
BADLO se upload karo. SmartScreen aaye to More info → Run anyway
(exe unsigned hai).

Exe GitHub Actions par PyInstaller se banta hai
(`.github/workflows/build-windows.yml`, windows-latest, Python 3.11,
onefile windowed). Exe sirf launcher hai; engine pehle run ke setup
se aata hai, isliye exe chhota rehta hai.

## Setup (Windows, zip/bat tareeka)

1. Apni 15–30 second ki saaf voice recording `reference/my_voice.wav` naam se rakho. (Voice file repo me nahi rakhi jati — privacy ke liye `.gitignore` me hai.)
2. `1-INSTALL.bat` chalao (pehli baar 5–7GB download: Python, PyTorch CUDA, Seed-VC, model).
3. `check.bat` se sab OK confirm karo.
4. Optional cheezein chahiye to `3-OPTIONAL-COMPONENTS.bat` se ek-ek karke official jagah se lao.
5. `2-RUN.bat` chalao, consent tick karo, mic/output chuno, ONE CLICK STREAM SETUP dabao.

Poori guide: [README-HINGLISH.md](README-HINGLISH.md) · Credit: [CREDITS.md](CREDITS.md)
