# Sakinah.day: тестовый вертикальный ролик на 20 с (KG)

1080×1920, 30 fps, H.264, 20 с. Субтитры на кыргызском. Ролик собран **только из готовых иллюстраций**
(`assets/scenes`): персонажи не перерисовывались и не генерировались. Их «оживляет» код: наезды камеры,
2.5D-параллакс, дыхание, частицы, блики, переходы.

## Структура

| Папка | Что внутри |
|---|---|
| `assets/scenes/` | исходные иллюстрации 941×1672 (из `Sakinah-2D-Scenes.zip`) |
| `assets/recordings/invite-8s.mp4` | запись экрана приглашения S1 (390×844 @3x → 1170×2532, 30 fps, 8 с) |
| `assets/sfx/` | синтезированные звуки: вибрация, whoosh, «динь», общая SFX-дорожка; `vo-track.wav` — дорожка озвучки |
| `assets/vo/` | реплики озвучки ElevenLabs (eleven_v4), по одной на сцену |
| `assets/brand/` | логотип sakinah.day (с сайта sakinah-day.vercel.app) |
| `src/prep/prepare_scenes.py` | апскейл x2, вырезка персонажа (rembg), дорисовка фона (OpenCV inpaint), поиск экрана телефона |
| `src/record/` | запись приглашения через Playwright и сборка ровных 30 fps |
| `src/audio/make_sfx.py` | синтез звуков |
| `src/video/` | монтаж в Remotion (React) |
| `src/video/public/scenes/` | подготовленные слои (`NN-bg.jpg`, `NN-fg.webp`) и `meta.json` с 4 углами экрана |
| `out/` | готовые ролики (mp4 в git не попадают) |

## Сборка

```bash
# 0. зависимости
pip install opencv-python-headless rembg onnxruntime pillow numpy scipy soundfile
(cd src/video && npm install)

# 1. (необязательно, слои уже лежат в src/video/public/scenes) подготовка картинок
#    Real-ESRGAN x4 (realesrgan-ncnn-vulkan, модель realesrgan-x4plus-anime) -> build/x4/<имя>_x4.png
#    на CPU работает через lavapipe: VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json
python3 src/prep/prepare_scenes.py --x4dir build/x4

# 2. (необязательно) перезаписать экран приглашения
node src/record/record-invite.mjs "https://sakinah-s1.vercel.app/?lang=ky" build/rec
python3 src/record/assemble.py build/rec assets/recordings/invite-8s.mp4

# 3. звуки и озвучка
python3 src/audio/make_sfx.py
python3 src/audio/make_vo.py   # из assets/vo/*.mp3 -> assets/sfx/vo-track.wav

# 4. рендер
cd src/video && ./sync-assets.sh && npm run render   # -> out/sakinah-test-20s.mp4
```

Кадры для проверки (середина каждой сцены): `cd src/video && node stills.mjs` → `build/stills/`.

## Озвучка (ElevenLabs, модель eleven_v4)

| Время | Голос | Реплика |
|---|---|---|
| 0.25 | Kari — Айдана | Тойго үч күн калды! |
| 2.08 | Жусуп Кыргыз — Азамат | Ресторан сурап жатат... канча стол коёбуз? (×1.12) |
| 5.25 | Kari — Айдана | Ким келет? Ким келбейт? |
| 8.15 | Svetlana — апа | Баарына чалдыңарбы?! |
| 10.05 | Kari — Айдана | Токто... бир идея бар! (×1.08) |
| 12.45 | Kari — Айдана | Онлайн чакыруу жөнөтөбүз — коноктор өздөрү белгилейт! |
| 17.65 | Жусуп Кыргыз — диктор | Сакина. WhatsApp аркылуу жазыңыз! |

Чтобы заменить реплику, положите новый mp3 в `assets/vo/<сцена>.mp3` и пересоберите `make_vo.py` и рендер.
Без озвучки: `--props='{"vo":false}'`.

## Музыка

Музыки в проекте пока нет. Музыка идёт отдельной дорожкой: положите трек в `assets/music/`, затем
`./sync-assets.sh` и рендер с параметром:

```bash
npx remotion render src/index.ts SakinahAd ../../out/sakinah-test-20s.mp4 --public-dir=public \
  --props='{"music":"music/track.mp3","musicVolume":0.35,"sfx":true}'
```

## Монтажный лист

| Время | Сцена | Движение | Субтитр |
|---|---|---|---|
| 0.0–2.0 | 01 Айдана в панике | быстрый наезд на лицо, тряска, вибрация телефона, мерцающий голубой свет | Тойго 3 күн калды |
| 2.0–5.0 | 02 Азамат звонит | ручная камера, лёгкий наезд, параллакс | Ресторан: “Канча стол коёбуз?” |
| 5.0–8.0 | 03 список гостей | вид сверху, вращение и наезд, листки дрожат | Ким келет? Ким келбейт? |
| 8.0–10.0 | 05 апа в дверях | камера снизу едет к маме, пульсирующий контровой свет | Баарына чалдыңарбы?! |
| 10.0–12.0 | 07 идея | отъезд, тёплый свет усиливается, блёстки | Токто... бир идея бар! |
| 12.0–17.5 | 08 телефон | запись приглашения в экране (corner-pin, скругление), наезд до почти полного кадра | Коноктор өздөрү белгилейт |
| 17.5–20.0 | финал | логотип, WhatsApp +996 998 08 38 28, @sakinah.day | — |

Переходы: whip-pan (01→02, 07→08), вспышки (02→03, 05→07, 08→финал), склейка с толчком (03→05).
