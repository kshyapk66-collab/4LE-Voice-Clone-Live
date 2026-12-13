# 4LE Voice Clone Live v2.0.1 Next Level — README (Hinglish)

**v2.0.0 Next Level:** Sab kaam ke best open-source engine ek hi
software me module bankar jude hain — Dashboard, ONE CLICK STREAM
SETUP, Modules card, OBS canvas check. Neeche "Next Level v2.0.0"
wala section dekho.

**v1.1.0 naya feature — Recorded Audio Clone (bolna nahi padega):** Test me bolna nahi padega. Pehle se recording ki hui audio file upload karo, app use tumhari reference voice me badal kar de degi. Neeche "Recorded Audio Clone" wala section dekho.

**v1.0.1 fix:** Windows display scaling par window ke right side se Same Style / STOP / Test button kat rahe the — ab preset aur START/STOP barabar grid me fit hote hain, window screen ke hisaab se size leti hai aur content scrollable hai. Device type ka auto-default ab WDM-KS nahi hota (MME pehle). Output speaker par ho to app warning dikhata hai ki voice game me nahi jayegi.

Tum PC ke mic se bologe, awaaz tumhari apni voice ke **same tune / same style**
me badal kar live game (BGMI) me jayegi. iPhone 14 Pro Max par game chalega,
PC par WiFi se screen mirroring + OBS chalega, headphone PC se connected rahega.

**Engine:** Seed-VC tiny realtime model
([github.com/Plachtaa/seed-vc](https://github.com/Plachtaa/seed-vc), **GPL-3.0**).
Launcher aur pack 4LE ka apna code hai, engine ka credit chhupaya nahi gaya hai.
Tumhari voice kahin upload nahi hoti — sab conversion tumhare PC par local hota hai.

**Sirf apni voice ya permission wali voice use karo.** Kisi famous bande ya
kisi aur ki voice bina permission clone karna galat hai, app me consent tick
isiliye rakha hai.

---

## Windows exe (sabse aasan tareeka) — v2.0.1

1. GitHub Release se **`4LE-Voice-Clone-Live.exe`** download karo.
2. Exe ko ek simple folder me rakho, jaise `C:\4LE-Voice-Clone-Live`
   (path me Hindi/special characters mat rakho). Agar tumhare paas
   purana app folder pehle se hai (jisme install ho chuka hai), to
   exe ko **usi folder me** rakh do — wahi ka engine aur tumhari
   voice use hogi, dobara setup nahi lagega.
3. Exe par **double-click** karo — desktop window khulegi (browser nahi).
   Pehli baar support files (1-INSTALL.bat wagera) exe ke andar se
   usi folder me khud nikal aayengi.
4. Agar engine install nahi hai to app pehle run par puchega:
   **"Setup chalau?"** — Haan dabao. Ek kaali window me setup chalega,
   pehli baar lagbhag **5-7 GB download** hoga (Python, PyTorch CUDA,
   Seed-VC engine, voice model), time lagega, window band mat karo.
   Setup ke baad app band karke dobara kholo. Baad me kabhi setup
   dobara chalana ho to app ke neeche **"Setup / Install chalao"**
   button hai.
5. **Voice exe ke andar nahi hoti** (privacy ke liye). Apni 15-30
   second ki saaf recording app me **VOICE BADLO** button se upload
   karo, ya purane folder wali `reference\my_voice.wav` wahi rakhi
   rehne do. Voice kahin upload nahi hoti, sab isi PC par rehta hai.
6. Exe unsigned hai, isliye Windows SmartScreen "Windows protected
   your PC" dikha sakta hai — **More info → Run anyway** dabao.
   Ye isliye hota hai kyunki exe par paid code-signing certificate
   nahi hai.

Neeche wala zip/bat wala tareeka bhi pehle jaisa hi chalta hai —
exe usi ka aasan roop hai, engine aur settings dono me ek hi hain.

---

## Step order (isi order me karo)

### Step 1 — Install

1. Zip ko simple jagah par nikalo, jaise `C:\4LE-Voice-Clone-Live`
   (path me Hindi/special characters mat rakho, engine ruk sakta hai).
2. **`1-INSTALL.bat`** chalao. Ye karega:
   - Python 3.11 check/install (winget se)
   - Git check/install
   - `venv` environment banayega
   - PyTorch CUDA (cu121 — GTX 1660 Super ke liye sahi build) install karega
   - Seed-VC engine download karega (pinned commit) + auto-start patch lagayega
   - Baaki libraries + voice model files download karega
   - Pehli baar total download lagbhag **5–7 GB** hai, time lagega. Window band mat karo.
3. Install ke baad **`check.bat`** chalao — GPU, CUDA, model, reference voice
   aur audio devices sab OK dikhna chahiye.

### Step 2 — VB-CABLE (sirf Discord/OBS route ke liye)

Official site se download karo: **https://vb-audio.com/Cable/**
Install karke PC restart karo. Uske baad Windows me do naye device dikhenge:

- **CABLE Input** — yahan changed voice bhejni hai (app ke Output me ye chuno)
- **CABLE Output** — Discord/OBS me mic ki jagah ye chuno

iPhone cable route ke liye VB-CABLE zaroori nahi hai.

### Step 3 — App chalao

1. **`2-RUN.bat`** chalao. Desktop window khulegi (browser nahi).
2. **Voice** pehle se loaded hai (`reference\my_voice.wav` — tumhari voice).
   Nayi voice chahiye to "Voice badlo" se 15–30 second ki saaf audio upload karo.
3. **Consent tick** karo: *"Ye meri apni voice hai ya jiski hai uski permission hai"*.
   Bina tick Start nahi hoga. Har baar app khulne par tick karna padega.
4. **Mic** chuno (jisse bologe) aur **Output** chuno (jahan changed voice jayegi):
   - iPhone route: dusra **USB sound card**
   - Discord/OBS route: **CABLE Input**
5. **Preset** chuno:
   - **Fast** — kam delay, callout fast jayega
   - **Balanced** — default, style + delay dono theek
   - **Same Style** — same tune/style sabse zyada, par delay zyada
6. Pehle **Test karo** button dabao — 5 second bolo, changed voice sunai degi
   aur `test_output\test_changed_voice.wav` me save hogi.
   (Pehli baar test me ek extra model download hoga, time lagega.)
7. Sab sahi lage to **START LIVE** dabao. Model load hone me pehli baar
   1–2 minute lag sakta hai. Engine ki apni window bhi khulegi — wahi asal
   conversion chal raha hai, use band mat karo. Band karne ke liye app me
   **STOP** dabao.

---

## Recorded Audio Clone (v1.1.0 — bolna nahi padega)

Live/Test me mic par bolna padta hai. Agar tumhare paas pehle se recording
ki hui audio hai, to use seedha clone kar sakte ho:

1. App kholo (`2-RUN.bat`), upar **consent tick** karo.
2. Neeche **"5. RECORDED AUDIO CLONE"** card me
   **"Recorded audio chuno (MP3/WAV)"** dabao aur apni recorded file chuno
   (MP3, WAV, M4A, OGG, FLAC chalegi). File ka naam aur time dikh jayega.
3. **CLONE KARO** dabao. Audio tumhari upar loaded reference voice
   (`my_voice`) me badal jayegi. GPU par kuch second lagega, pehli baar
   model load me thoda time lagega. Window band mat karo.
4. Clone ready hote hi **"Clone suno (Play)"** dabakar sun lo.
   File `converted_audio\clone_<tumhari-file-ka-naam>.wav` me save hogi.
   **"Folder kholo"** se wo folder khul jayega.

Notes:

- **1 minute tak ki audio sabse best hai.** 60 second se lambi audio par
  app warning degi aur time zyada lagega.
- Wahi model use hota hai jo live me chalta hai — **dobara download nahi**
  hoga, aur audio kahin upload nahi hoti, sab PC par local hai.
- Clone fail ho to `logs\converted.log` dekho.
- Live wala hissa (START LIVE / Test) pehle jaisa hi hai, ye uske alawa hai.

---

## iPhone Mirroring — USB + WiFi dono (v1.2.0)

App ke sabse neeche **"6. IPHONE MIRRORING (USB / WiFi)"** card hai.
Mirroring app is pack ke andar embed nahi hai (use alag runtime/driver
chahiye hota hai) — button PC par **installed mirroring app dhundh kar
ek click me khol deta hai**. Na mile to app wahi bata degi aur
**"Download / Guide kholo"** se official page khul jayega. Mirror exe
ko app ke `mirroring\` folder me rakh do to button khud dhundh lega.

### WiFi mirroring (AirPlay)

1. **"📶 WiFi Mirroring Start"** dabao. PC par ZenLink / uxplay-windows /
   AirServer jo installed hoga, khul jayega.
2. iPhone aur PC **same WiFi** par rakho.
3. iPhone me **Control Center → Screen Mirroring → PC ka naam**
   (jaise `uxplay-windows`) chuno. Screen PC par aa jayegi.
4. Firewall puche to **Allow** karo.

Kuch installed na ho to free open-source **uxplay-windows** install karo
(FDH2/UxPlay ka Windows installer): https://github.com/leapbtw/uxplay-windows/releases
— latest release download karo, install karo, phir yahi button dabao.
Unsigned hai isliye SmartScreen par **More info → Run anyway** aayega.

### USB mirroring (cable)

1. iPhone ko data cable se PC se lagao, unlock karke **Trust** dabao.
2. **"iPhone USB check karo"** dabao — app batayegi iPhone dikha ya nahi.
3. **"🔌 USB Mirroring Start"** dabao. Pane / iPhoneMirror / iMirror jo
   installed hoga, khul jayega.

Shartein (sach ye hai): USB mirror wale open-source app (Pane, iDesktop)
ko **naye iOS par hi picture milti hai** aur **Developer Mode ON** chahiye
(Settings → Privacy & Security → Developer Mode, phone restart hoga).
Apple Devices ya iTunes installed rakho — USB driver usi se aata hai.
Free option **Pane**: https://github.com/teyboxv1/pane-iphone-mirror-windows/releases

### Sabse zaroori sach

**Mirroring = sirf screen PC par aati hai.** Changed voice game me
mirroring se nahi jayegi — wo **cable route** (Output me USB sound card,
neeche wala section) ya **Discord/OBS route** (CABLE Input) se hi jayegi.
OBS me mirror window ko Window Capture me lo aur **mirror audio OFF**
rakho, warna echo aayega.

---

## iPhone 14 Pro Max cable route (Lightning) — exact wiring

WiFi mirroring sirf **screen** PC par laati hai. Changed voice ko cable se
wapas iPhone ke mic me bhejna padega, aur game ki awaaz bhi cable se PC
headphone tak laani padegi. Neeche wala **full-loop** tareeka sabse pakka hai.

### Kya-kya lagega (prices sirf estimate hain, seller par badalte hain)

| Cheez | Note | Estimate |
|---|---|---|
| Apple original Lightning to 3.5mm adapter | Sabse pakka option. Ya **UGREEN MFi 30756** (CTIA mic support wala) | ₹800–1,200 ke aas-paas |
| TRRS splitter, **UGREEN 30620 type** | 1 TRRS male → headphone female + mic female. "Headphone + mic" wala hi lena, sirf 2-headphone wala nahi chalega | ₹300–500 |
| Dusra USB sound card (PC ke liye) | Changed voice ka output isi se iPhone ko jayega | ₹300–600 |
| 3.5mm aux cable male-to-male | Game sound iPhone se PC tak laane ke liye | ₹150–300 |
| Ground-loop isolator / attenuator | PC ka output iPhone mic ke liye strong hota hai, ye awaaz ko sahi level par rakhta hai aur buzz hatata hai | ₹300–600 |

**Charging bhi chahiye to:** Belkin 3.5mm Audio + Charge RockStar (**F8J212**,
mic support, iPhone 14 Pro Max compatible) le sakte ho — ek saath charge +
audio chalega. Ya MagSafe wireless charging saath me rakho, Lightning port
audio ke liye free rahega.

### Wiring (full loop)

```
iPhone 14 Pro Max
   │
Lightning to 3.5mm adapter
   │
TRRS splitter (UGREEN 30620 type)
   ├── MIC socket ◄── attenuator/isolator ◄── USB sound card (PC)
   │                                          ▲
   │                              App ka Output = ye USB sound card
   │                              (changed voice yahan se iPhone mic me jati hai)
   │
   └── HEADPHONE socket ── aux cable ──► PC line-in
                                          (ya dusre USB sound card ka mic-in)
                                          │
                              Windows "Listen to this device" / OBS monitor
                                          │
                              PC headphone me game + teammate ki awaaz
```

Step by step:

1. iPhone me Lightning adapter lagao, usme TRRS splitter lagao.
2. Splitter ke **MIC** socket me attenuator/isolator lagao, uske dusre sire ko
   PC ke dusre **USB sound card** ke headphone/output jack se jodo.
3. App me **Output = wahi USB sound card** chuno.
4. Splitter ke **HEADPHONE** socket se aux cable PC ke **line-in** me lagao
   (line-in na ho to dusre USB sound card ke mic-in me).
5. Windows Sound settings me us line-in/mic-in par
   **"Listen to this device"** on karo aur playback device apna PC headphone
   rakho. Ya OBS me usi input ko monitor karo. Isse game + teammate ki awaaz
   PC headphone me sunegi.
6. BGMI me mic on karo aur bolo — teammate ko changed voice sunegi.

### Zaroori notes

- **Adapter lagate hi iPhone ki game sound adapter ki taraf ja sakti hai**,
  isiliye upar wala loop cable rakha hai — game sound aux cable se PC
  headphone me wapas aayegi. Ek baar Control Center me audio destination
  bhi check kar lena, kabhi-kabhi wahan se bhi route badal sakte ho.
- **WiFi mirror sirf screen/OBS ke liye rakho. Mirror ka audio OBS me band
  rakho**, warna game sound do baar aayegi aur echo hoga.
- PC ka output volume **kam se shuru karo** (20–30%). Mic input bahut
  sensitive hota hai — zyada volume par awaaz phategi. Attenuator ke baad
  bhi volume dheere-dheere badha kar test karo.
- Mic aur Output **ek hi device mat chuno**, warna echo aayega. App is par
  warning bhi degi.

## Discord / OBS route (bina cable ke)

Agar teammates Discord par hain, to cable ki zaroorat nahi:

1. App me Output = **CABLE Input** chuno, START LIVE karo.
2. Discord me mic = **CABLE Output** chuno. Game ka mic band rakho.
3. OBS live me bhi mic source = **CABLE Output** rakho, tumhari changed
   voice stream par jayegi. Apni asli voice wala mic OBS me mat rakho,
   warna dono awaazein jayengi.

---

## Quality Clean + No Game Sound Delay + Real Time Voice (v1.3.0)

App ke neeche **card 7 "QUALITY + NO DELAY SETUP"** me ye sab ek jagah
likha hai. **Delay Check karo** button mic/output ka sample rate aur
settings check karke report deta hai, **Best Settings Lagao** button
Fast preset + sahi device type (MME/WASAPI) laga deta hai aur status me
bata deta hai kya badla. Sach pehle: **zero delay possible nahi hai** —
neeche wala setup delay sabse kam kar deta hai.

### A) Mirroring quality clean

Ranking: **USB cable (sabse clean, sabse kam delay) > WiFi 5GHz >
WiFi 2.4GHz (sabse zyada delay/cut).**

- WiFi par ho to iPhone aur PC dono **5GHz wale same WiFi** par rakho,
  router paas rakho.
- Mirror app me quality **1080p60** chuno — iPhone AirPlay ki max
  quality yahi hai, isse upar sirf upscale hota hai, asal quality
  nahi badhti.
- OBS: mirror window **Window Capture** se lo, canvas **1080x1920**
  (vertical live), scaling filter **Lanczos**, encoder **NVENC**,
  bitrate **6000–8000 Kbps**. Picture saaf rahegi, GPU load kam padega.

### B) Game sound bina delay ke — wired loopback

Game sound **mirror se mat lo**: WiFi mirror audio me 100–250 ms delay
aur beech-beech me cut aata hai. Wired route tez aur saaf hai:

```
iPhone → Lightning adapter → TRRS splitter
splitter HEADPHONE socket → aux cable → PC line-in / USB sound card mic input
PC par wahi input apne headphone me suno (Listen/monitoring)
OBS me game sound = wahi line-in, mirror audio OFF
```

- Windows Sound me us line-in par **"Listen to this device"** ON karo,
  ya OBS me us source ki monitoring ON karo.
- OBS me **mirror audio OFF** rakho warna double awaaz/echo aayega.
- Sab audio devices ka sample rate **48000 Hz** rakho (Windows Sound →
  device → Properties → Advanced) aur **"Exclusive mode"** tick hata
  do. Rate alag-alag hone se resampling delay aur cut aata hai.

### C) Real time voice change — delay kam

- Game callout ke liye **Fast preset** (~550–750 ms estimate).
  Balanced ~750–950 ms, Same Style ~1000–1300 ms — style zyada,
  callout late.
- Device type **MME ya Windows WASAPI** rakho, WDM-KS par
  device/sample-rate ki dikkat aa sakti hai.
- Mic aur output dono **48000 Hz** match rakho.
- Live ke time GPU par dusra heavy kaam mat chalao — voice atakegi.

---

## Delay ki sachai

Seed-VC ka official test RTX 3060 Laptop par ~430 ms delay aaya tha.
Tumhari **GTX 1660 Super** usse slow hai, isliye estimate:

- **Fast preset:** ~550–750 ms
- **Balanced preset:** ~750–950 ms
- **Same Style preset:** ~1000–1300 ms

OBS + WiFi mirroring saath chale to delay thoda aur badh sakta hai.
Matlab callout aadhe se ek second late jayega — ye is technology ki
asaliyat hai, zero-delay ka dawa jhooth hoga. Match me **Fast ya Balanced**
rakho, **Same Style** recording/test ke liye best hai.

Pehli baar engine khulne par VAD model bhi apne aap download hoga
(internet chahiye hoga, ek hi baar).

---

## Aam problems aur ilaaj

| Problem | Wajah / ilaaj |
|---|---|
| Awaaz phat rahi hai / bahut tez hai | PC output volume kam karo (20–30% se shuru), attenuator laga hai ya nahi check karo |
| Buzz / bhoon-bhoon awaaz | Ground-loop isolator lagao, USB sound card dusre USB port me try karo |
| Echo aa raha hai | Mic aur Output ek hi device hai, ya mirror audio OBS me on hai — mirror audio band karo, output alag device rakho |
| Delay bahut zyada hai | **Fast** preset chuno, OBS/mirror ka load kam karo, dusre GPU wale apps band karo |
| Awaaz atak-atak kar aati hai | Preset ka block time inference se kam pad raha hai — Balanced/Same Style chuno, ya Fast me steps kam hain phir bhi atke to GPU par aur load kam karo |
| Engine window khula par live nahi hua | Engine window me **"Start Voice Conversion"** button khud dabao (auto-start patch na laga ho to aisa hota hai, `check.bat` batayega) |
| Devices list me nahi dikh rahe | "Devices refresh karo" dabao, Device type badal kar dekho (MME sabse compatible hai), VB-CABLE ke baad PC restart karo |
| Test fail ho gaya | `logs\test.log` dekho. Pehli baar model download hota hai — internet on rakho |
| App hi nahi khul rahi | `logs\launcher.log` dekho, `check.bat` chalao, phir `1-INSTALL.bat` dobara chalao |

Logs hamesha `logs\` folder me milenge: `launcher.log`, `engine.log`, `test.log`.

---

## Pack ke andar kya hai

```
1-INSTALL.bat        Pehle ye chalao (sab install + model download)
2-RUN.bat            App kholo
check.bat            Sab theek hai ya nahi, report
README-HINGLISH.md   Ye file
app\launcher.py      4LE desktop window (consent, devices, presets, Start/Test, Recorded Clone, Mirroring)
mirroring\           Apna mirror exe yahan rakho to button khud dhundh lega (optional)
app\patch_autostart.py   Engine ko auto-start karne wala chhota patch
app\download_models.py   Model files pehle se download karta hai
app\requirements-4le.txt Python libraries ki list
reference\my_voice.wav   Tumhari voice (reference)
logs\                Error/log files yahan aayengi
test_output\         Test recording yahan save hogi
converted_audio\     Recorded Audio Clone ki files yahan save hongi (clone_*.wav)
seed-vc\             Install ke baad engine yahan aayega (GPL-3.0)
venv\                Install ke baad Python environment yahan banega
```

## Credits / Licence

- **Seed-VC** — Plachtaa/seed-vc, GPL-3.0. Voice conversion engine yahi hai.
- **uxplay-windows / FDH2-UxPlay** (GPL-3.0) aur **Pane** (GPL-3.0) —
  mirroring tools, alag se official page se install hote hain, pack me
  bundle nahi kiye gaye.
- **VB-CABLE** — VB-Audio ka hai, official site se alag install hota hai,
  pack me bundle nahi kiya gaya.
- Launcher, installer aur ye pack 4LE ka apna kaam hai.

---

## Next Level v2.0.0 — sab repo ek software me

v2.0.0 me har kaam ka best open-source engine ek hi app me module
bankar joda gaya hai. Upar **Dashboard** me ek nazar me dikhta hai:
Voice ready? Mirroring mila? Output sahi? OBS ready? Delay preset?

### ONE CLICK STREAM SETUP

App ke upar wala bada button dabao:

1. **Best Settings** apne aap lagegi (Fast preset + sahi device type).
2. Chuna hua **mirroring app khulega** (WiFi ya USB, pehle chun lo).
3. **OBS khulega** agar installed hai.
4. Neeche step-by-step checklist aayegi — iPhone join, OBS capture,
   game sound cable route, sab order me.

Consent tick aur **START LIVE** tumhe khud dabana hai — live tumhari
marzi se hi start hoga, app apne aap live nahi karegi.

### Modules (card 8)

| Module | Engine | Kahan se aayega |
|---|---|---|
| Voice clone + live | Seed-VC (GPL-3.0) | `1-INSTALL.bat` se `seed-vc/` me |
| Mirroring USB+WiFi | iPhoneMirror RayrenSX (GPL-3.0) | Official release se install, app khud dhundh legi |
| Mirroring WiFi | uxplay-windows / UxPlay (GPL-3.0) | Official release se install |
| Virtual mic | VB-CABLE (VB-Audio freeware) | Official site se install + PC restart |
| OBS live | OBS Studio + obs-websocket (GPL-2.0) | Official site se install |
| Clean voice | RNNoise (BSD, OBS ke andar) / DeepFilterNet (MIT/Apache-2.0, optional) | OBS filter / optional installer |

Jo cheez driver/runtime ki wajah se app ke andar embed nahi ho sakti,
wo official download se aati hai — app use auto-detect kar leti hai.
Mirror/OBS exe ko `modules\mirroring\` ya `modules\obs\` folder me
rakh do to bhi mil jayega. Poora credit **CREDITS.md** me hai.

**USB mirroring ke liye iPhoneMirror sabse best mila:** asli USB
picture + sound, OBS ke liye saaf window, driver manager saath aata
hai. WiFi par halka delay hamesha rahega (AirPlay ki limit hai),
sabse kam delay USB par milega.

### OBS Connect (card 9)

1. OBS kholo → **Tools → WebSocket Server Settings** → server ON karo,
   password set karo.
2. App ke card 9 me wahi password dalo (sirf is PC ki settings me
   rahega, kahin bheja nahi jayega).
3. **"OBS connect + canvas check"** dabao — app bata degi canvas
   **1080x1920 vertical** sahi hai ya badalna padega.

### Optional components

**`3-OPTIONAL-COMPONENTS.bat`** chalao — menu se ek-ek karke official
jagah se la sakte ho: iPhoneMirror, uxplay-windows, VB-CABLE, OBS,
pymobiledevice3 (USB check pakka karne ke liye), DeepFilterNet
(recorded audio safai ke liye). Jo nahi chahiye, wo mat lo — app
bina unke bhi chalegi, dashboard me laal/peela dikhega bas.

### AI Voice Change flow (sabse upar wala card)

1. **Audio do** — bade **VOICE BADLO** button se MP3/WAV upload karo,
   consent tick karo (sirf apni ya permission wali voice; kisi famous
   person ki voice clone ka feature is app me nahi hai). Clone ready
   ho jayega.
2. **Mic se bolo** — START LIVE ke baad real time me wahi cloned
   voice banegi.
3. **Samne wala sune** — output route bada dikhega: game ke liye USB
   sound card (cable route), Discord/OBS ke liye CABLE Input. Speaker/
   headphone par laal warning aayegi ki samne wala nahi sunega.

### Natural Voice — AI jaisi na lage

- Dashboard par **🌿 Natural Voice** status dikhega. Live preset:
  **Fast** = delay kam, AI wala ehsaas zyada; **Natural** = live ke
  liye recommended; **Sabse Natural** = style sabse zyada, delay
  sabse zyada. Recorded clone hamesha sabse achhi quality
  (steps 25, CFG 0.9) me banta hai.
- **Reference quality check** apne aap hoga: duration, volume, shor
  ka andaza, clipping, pitch andaza. Kharab reference par Hinglish
  warning aayegi — saaf 15-30 second recording do warna voice AI
  jaisi lagegi.
- Ganda mic input robotic output ki sabse badi wajah hai: mic paas,
  gain sahi, pankha/AC band, OBS me RNNoise noise suppression.
  Recorded safai ke liye DeepFilterNet optional hai.
- Apni natural pitch me bolo — reference se bahut uncha/neecha
  bologe to AI jaisa lagega.
- Sach: 100% insaan jaisi guarantee koi AI nahi de sakta. Saaf
  reference + Natural preset + saaf mic se AI wala ehsaas sabse kam
  hoga.

### Mirroring quality — 8K ka sach

- **Real 8K mirroring possible nahi hai.** iPhone AirPlay mirroring
  ~1080p tak bhejta hai, iPhone 14 Pro Max ki screen khud 1290x2796
  hai (8K = 7680x4320). 8K matlab sirf saaf upscale, asli detail
  nahi badhegi.
- Best recipe: **USB mirroring sabse saaf source** > WiFi 5GHz par
  1080p60 > 2.4GHz. Mirror window bada/fullscreen rakho. OBS me
  Window Capture, canvas **1080x1920** (vertical live ke liye yahi
  sahi hai — 8K canvas live ko bhari aur delay wala karega),
  scaling **Lanczos**, encoder **NVENC**, bitrate **6000-8000 Kbps**.
- YouTube 1440p upscale trick vertical live me pakka fayda nahi
  deta aur load badhata hai — pehle 1080x1920 test karo, chaaho to
  1440x2560 khud compare karo.
- **Recording Quality (live ke liye nahi):** sirf recording ke liye
  OBS canvas 2160x3840 (4K vertical upscale) ya 4320x7680 (8K
  vertical upscale) rakh sakte ho. Warning: file badi, GPU load aur
  delay badhega, asli detail 1080p source se zyada nahi hogi.
- Dashboard par **🖥 Mirror Quality** status dikhega: source
  USB/WiFi, expected quality, OBS setting check baki hai ya sahi hai.
