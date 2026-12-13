# 4LE Voice Clone Live

Recorded audio clone + live voice changer for BGMI gaming (PC + iPhone screen mirroring setup).

**Sirf apni voice ya permission wali voice ke liye hai.** App me consent tick zaroori hai.

## Kya karta hai

1. **Recorded Audio Clone (bolna nahi padega)** — pehle se recorded MP3/WAV upload karo, wo loaded reference voice me badal jayegi. Play karke suno, file `converted_audio/` me save hogi.
2. **iPhone Mirroring (USB + WiFi)** — card 6 se installed mirroring app (ZenLink/uxplay-windows WiFi ke liye, Pane/iMirror USB ke liye) ek click me khulta hai; na mile to official download guide milti hai. Mirroring sirf screen laata hai, changed voice cable/virtual mic se hi game me jayegi.
3. **Quality + No Delay Setup (v1.3.0)** — card 7: mirroring quality clean (USB > WiFi 5GHz > 2.4GHz, 1080p60, OBS NVENC/Lanczos), game sound wired loopback se bina mirror delay, real time voice ke liye Fast preset, Delay Check + Best Settings button. Zero delay possible nahi, ye setup delay sabse kam karta hai.
3. **Live Voice** — PC mic se bolo, changed voice game/Discord/OBS me jayegi (USB sound card + cable route iPhone ke liye, ya VB-CABLE Discord/OBS ke liye).

## Setup (Windows)

1. Apni 15-30 second ki saaf voice recording `reference/my_voice.wav` naam se rakho.
   (Voice file repo me nahi rakhi jati — privacy ke liye `.gitignore` me hai.)
2. `1-INSTALL.bat` chalao (pehli baar 5-7GB download: Python, PyTorch CUDA, Seed-VC, model).
3. `check.bat` se sab OK confirm karo.
4. `2-RUN.bat` chalao, consent tick karo, mic/output chuno.

Poori guide: [README-HINGLISH.md](README-HINGLISH.md)

## Engine credit

Voice conversion engine: [Seed-VC](https://github.com/Plachtaa/seed-vc) (GPL-3.0).
Mirroring tools alag se install hote hain: [uxplay-windows](https://github.com/leapbtw/uxplay-windows) / FDH2-UxPlay (GPL-3.0), [Pane](https://github.com/teyboxv1/pane-iphone-mirror-windows) (GPL-3.0).
Sab kuch local PC par chalta hai, voice kahin upload nahi hoti.
