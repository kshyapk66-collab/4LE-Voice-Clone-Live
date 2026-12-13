# Module: OBS — live setup + canvas check

- OBS Studio: https://obsproject.com/download — Licence: GPL-2.0. Portable OBS yahan rakho to app khud dhundh legi, warna Program Files se milega.
- Canvas check: OBS ke andar wala obs-websocket (Tools → WebSocket Server Settings, port 4455) use hota hai. App card 9 se connect karke canvas 1080x1920 hai ya nahi bata deti hai.
- Password sirf is PC ki `app/settings.json` me rehta hai. Chat/repo me kabhi mat bhejo.
- Vertical live settings: Base + Output 1080x1920, mirror window Window Capture, scaling Lanczos, encoder NVENC, bitrate 6000–8000 Kbps, mirror audio OFF.
