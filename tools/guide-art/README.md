# Nika guide images

Makes the three images every guide needs, with Nika's photo kept exactly as it is:

| Size | File | Used for |
|---|---|---|
| 1200x900 | `assets/guides/<slug>-card.jpg` | card on guides.html |
| 1600x600 | `assets/guides/<slug>-header.jpg` | header on the guide page, share image |
| 1000x1500 | `assets/guides/<slug>-pin.jpg` | Pinterest pin ("Save this guide" button) |

Free method only: Nika (`assets/nika-real.png`) is placed into scenes drawn in code. No AI image credits.

## Add images for a new guide

1. `pip install cairocffi pillow numpy`
2. Add an entry to `guides.json` keyed by the page name without `.html`
   (for example `guide-usb-c-hubs`). Pick a scene (`checklist` or `monitors`)
   and write short texts that match the guide: see the two existing entries.
3. Render:
   `python3 nika_scenes.py --nika ../../assets/nika-real.png --spec guides.json --out /tmp/ga --only <slug>`
4. Copy `/tmp/ga/<slug>-card.jpg`, `-header.jpg` and `-pin.jpg` into `assets/guides/`.
5. In `assets/guides/manifest.json`, add the slug under `pending` with an `alt`
   text (what the image shows). Commit and push.
6. After Julius approves the preview, move the entry from `pending` to `guides`
   and push. Agent 28 (n8n, hourly at :10) then adds the card, header,
   Pinterest button and share image to the live pages.

## Tip posts (Facebook, Instagram, Threads, Pinterest)

Every tip post gets two images with Nika, made the same free way:

| Size | Used for |
|---|---|
| 1080x1350 (`post`) | Facebook / Instagram / Threads card (Posts tab column AF "cardImage") |
| 1000x1500 (`pin`) | Pinterest pin |

1. Pick a free-licence wall photo with the Unsplash connector (free photos only, never Unsplash+):
   search a calm room/desk photo that fits the tip, call `download_asset` on it
   (this records the download, as Unsplash asks) and download that URL
   with `&w=1600` added. Note the photographer's name for `photo_credit`.
2. Write a spec with `"scene": "tip"` (see `tips-example.json`): phone title + 3 short
   lines, a sign word + icon, 3 chips, `kicker` "NIKA'S TIP", `footer`
   "Nikayana Smart Deals  ·  Tips by Nika", `photo`, `photo_credit`.
   Icons: names from ./icons (Lucide, ISC licence). For more icons run
   `npm pack lucide-static`, unpack it, and point `NIKA_ICONS` at `package/icons`.
3. Render: `python3 nika_scenes.py --nika ../../assets/nika-real.png --spec tips.json --out /tmp/tips --sizes post,pin`
4. Look at both images; fix any text that overlaps or is cut off (shorten it).

## Approved style

Julius approved the sample tip image (`tips-example.json`, "3 Signs a Deal Is a Scam") on 2026-12-19
as the look for tip posts: Nika with a phone and a sign, a soft free photo wall, free icons,
3 chips, green footer. Keep this look. Its wording was a sample only and was not posted: a real
tip on this topic must be fact-checked against official sources (FTC) first.
