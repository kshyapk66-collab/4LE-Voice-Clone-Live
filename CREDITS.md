# Credits — 4LE Voice Clone Live v2.0.0 Next Level

Ye software kai open-source projects ko module bankar jodta hai.
Har engine ka credit usi ka hai — naam badal kar apna nahi bataya gaya.
GPL code subprocess/module boundary par rehta hai ya official download
se alag install hota hai; is pack me kisi GPL binary ko band karke
nahi baanta gaya hai.

## Voice clone + real time voice change

| Repo | License | Kya kaam aaya | Merge kaise hua |
|---|---|---|---|
| [Plachtaa/seed-vc](https://github.com/Plachtaa/seed-vc) | GPL-3.0 | Audio upload → same style clone (1–30s reference, training nahi) + mic se real time voice change (tiny model) | `1-INSTALL.bat` pinned commit download karta hai, launcher subprocess me chalata hai |

## iPhone mirroring (USB + WiFi)

| Repo | License | Kya kaam aaya | Merge kaise hua |
|---|---|---|---|
| [RayrenSX/iPhoneMirror](https://github.com/RayrenSX/iPhoneMirror) | GPL-3.0 | USB + WiFi dono, asli USB picture + sound, OBS clean window, driver manager | Official release se install, app auto-detect karke ek click me kholti hai |
| [leapbtw/uxplay-windows](https://github.com/leapbtw/uxplay-windows) | GPL-3.0 | WiFi AirPlay receiver ka ready Windows installer | Official release se install, auto-detect |
| [FDH2/UxPlay](https://github.com/FDH2/UxPlay) | GPL-3.0 | AirPlay engine (uxplay-windows isi par bana hai) | Seedha use nahi hota, credit engine ka hai |
| [teyboxv1/pane-iphone-mirror-windows](https://github.com/teyboxv1/pane-iphone-mirror-windows) | GPL-3.0 | USB mirroring alternative (iOS 27+ chahiye) | Installed ho to auto-detect hota hai |
| [phh235/iphone-mirror-windows](https://github.com/phh235/iphone-mirror-windows) | GPL-3.0 | USB + WiFi preview alternative | Installed ho to auto-detect hota hai |
| [doronz88/pymobiledevice3](https://github.com/doronz88/pymobiledevice3) | GPL-3.0 | USB par iPhone detect karna (usbmux list) | Optional, venv me pip se, subprocess me chalta hai |

## OBS live

| Repo | License | Kya kaam aaya | Merge kaise hua |
|---|---|---|---|
| [OBS Studio](https://obsproject.com) | GPL-2.0 | Vertical live, Window Capture, NVENC | Official site se install, app kholti hai |
| [obsproject/obs-websocket](https://github.com/obsproject/obs-websocket) | GPL-2.0 | Canvas 1080x1920 check (protocol v5) | App apne code se protocol par baat karti hai, OBS ka code bundle nahi hai |

## Virtual audio + clean voice

| Repo / Product | License | Kya kaam aaya | Merge kaise hua |
|---|---|---|---|
| [VB-CABLE](https://vb-audio.com/Cable/) (VB-Audio) | Freeware (open-source nahi) | Changed voice Discord/OBS me mic ki jagah | Official site se alag install, bundle nahi kiya gaya |
| [xiph/rnnoise](https://github.com/xiph/rnnoise) | BSD | Mic noise safai | OBS ke Noise Suppression filter ke andar pehle se hai, guide di gayi hai |
| [Rikorose/DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) | MIT / Apache-2.0 | Recorded audio ki gehri noise safai | Optional, `3-OPTIONAL-COMPONENTS.bat` se venv me |

## 4LE ka apna kaam

Launcher (dashboard, one-click setup, modules, OBS check, recorded
clone UI, mirroring launcher, quality setup), installer scripts aur
ye pack 4LE ka apna code hai.

Reference voice kabhi kisi external service par upload nahi hoti.
Sirf apni voice ya permission wali voice use karo.

## Check kiye gaye, lekin use nahi hue (wajah ke saath)

| Repo | License | Kyun nahi liya |
|---|---|---|
| [IAHispano/Applio](https://github.com/IAHispano/Applio) (RVC) | MIT | Realtime hai lekin pehle kuch minute ki audio se model train karna padta hai; upload hote hi clone nahi banta. Future me kam delay ke liye trained model option ban sakta hai |
| [myshell-ai/OpenVoice](https://github.com/myshell-ai/OpenVoice) | MIT | TTS tone clone hai, live mic conversion nahi; similarity Seed-VC se kam |
| [RVC-Boss/GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS) | MIT | Few-shot TTS hai (text padhta hai), mic conversion nahi, Hindi supported list me nahi |
| [QwenAudio/CosyVoice](https://github.com/QwenAudio/CosyVoice) | Apache-2.0 | Zero-shot TTS hai, live mic voice conversion nahi |
| [fishaudio/fish-speech](https://github.com/fishaudio/fish-speech) | Fish Audio Community / Research License | TTS hai, license commercial use par pabandi wala hai |
| [eiz/SynchronousAudioRouter](https://github.com/eiz/SynchronousAudioRouter) | GPL-3.0 | Virtual audio driver hai lekin ASIO/DAW chahiye, aam user ke liye VB-CABLE aasan hai |
| [0xCodez/iphone-mirror-windows](https://github.com/0xCodez/iphone-mirror-windows) | GPL-3.0 | Naya repo, ready exe nahi, USB sirf control ke liye hai |
| [libimobiledevice](https://github.com/libimobiledevice/libimobiledevice) | LGPL-2.1 | Mirroring karta hi nahi, sirf pairing/file kaam |
