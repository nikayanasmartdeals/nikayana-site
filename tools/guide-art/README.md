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
