"""Nika guide illustration system (free, no AI credits).

Nika's cut-out photo is composited unchanged into drawn scenes. Props are
placed in "Nika units" (fractions of her image box) so they line up with her
hands in every output size: the desk hides the lower frame and the props sit
in front of what she is holding, so she appears to hold the guide's props.

Usage:
  python3 nika_scenes.py --nika nika.png --spec guides.json --out out/ [--only slug]

Scene types:
  checklist (alias refurb): Nika holds a checklist and shows a laptop whose
      screen lists 4 short checks. Spec keys: badge, screen[4], clip_title,
      checklist[5]. Fits most "how to buy / what to check" guides.
  monitors: Nika between two monitors on a desk. Fits desk/setup guides.
  tip: for tip posts. Nika holds a phone (title, 3 short lines, icon) and a
      sign with a big icon and one word. Keys: phone_title, phone_lines[3],
      phone_icon, sign_word, sign_icon, sign_color; or laptop=true + badge +
      screen[4] instead of the sign.
Free extras: icons = Lucide icon names (ISC licence, files in ./icons);
  photo = path to a free-licence photo (Unsplash) used as a soft wall, with
  photo_credit = "Photo: <name> / Unsplash". kicker = small label on the
  title badge (default BUYING GUIDE); footer = footer text.
Sizes: card 1200x900, header 1600x600, pin 1000x1500, post 1080x1350.
Common keys: scene, title, pin_title, pin_sub, chips[3], seasonal (string
lights on the wall; set false outside the holidays).
"""
import argparse, json, math, os, io
import cairocffi as cairo
from PIL import Image

BRAND = dict(cream=(1, .98, .96), coral=(.878, .439, .373), red=(.78, .37, .31),
             green=(.18, .56, .36), ink=(.17, .17, .17), orange=(.96, .55, .2),
             wall=(.99, .93, .88), wood=(.80, .60, .44), wood_d=(.66, .47, .33),
             grey=(.36, .38, .42), screen=(.12, .14, .18), white=(1, 1, 1))
SIZES = {"card": (1200, 900), "header": (1600, 600), "pin": (1000, 1500), "post": (1080, 1350)}
FONT = "Inter"


def rgb(c, a=1.0):
    return (*BRAND.get(c, c), a) if isinstance(c, str) else (*c, a)


def rrect(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def fill(cr, c, a=1.0):
    cr.set_source_rgba(*rgb(c, a)); cr.fill()


def text(cr, s, x, y, size, color="ink", weight="bold", anchor="left", maxw=None):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
                        cairo.FONT_WEIGHT_BOLD if weight == "bold" else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    w = cr.text_extents(s)[4]
    if maxw and w > maxw:
        size *= maxw / w; cr.set_font_size(size); w = maxw
    dx = {"left": 0, "center": -w / 2, "right": -w}[anchor]
    cr.move_to(x + dx, y); cr.set_source_rgba(*rgb(color)); cr.show_text(s)
    return w


def wrap(cr, s, size, maxw, weight="bold"):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
                        cairo.FONT_WEIGHT_BOLD if weight == "bold" else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    lines, cur = [], ""
    for word in s.split():
        t = (cur + " " + word).strip()
        if cr.text_extents(t)[4] > maxw and cur:
            lines.append(cur); cur = word
        else:
            cur = t
    lines.append(cur)
    return lines


def shadow(cr, x, y, w, h, r, k):
    for i in range(6, 0, -1):
        rrect(cr, x - i * k * .6, y + k * 1.2 - i * k * .3, w + i * k * 1.2, h + i * k * 1.2, r + i * k)
        fill(cr, (0, 0, 0), .025)


def check(cr, x, y, s, color="green"):
    cr.arc(x, y, s, 0, 2 * math.pi); fill(cr, color)
    cr.set_line_width(s * .32); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.move_to(x - s * .45, y); cr.line_to(x - s * .1, y + s * .38); cr.line_to(x + s * .5, y - s * .35)
    cr.set_source_rgba(*rgb("white")); cr.stroke()


def chip(cr, s, x, y, size, color="coral", icon=True):
    pad = size * .55
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size)
    w = cr.text_extents(s)[4] + pad * 2 + (size * 1.3 if icon else 0)
    h = size * 2.0
    shadow(cr, x, y, w, h, h / 2, size * .12)
    rrect(cr, x, y, w, h, h / 2); fill(cr, "white")
    rrect(cr, x, y, w, h, h / 2); cr.set_source_rgba(*rgb(color)); cr.set_line_width(size * .12); cr.stroke()
    tx = x + pad
    if icon:
        check(cr, x + pad + size * .45, y + h / 2, size * .5, color); tx += size * 1.3
    text(cr, s, tx, y + h * .5 + size * .36, size, "ink")
    return w, h


# ---------------------------------------------------------------- background
def room(cr, W, H, desk_y, seasonal):
    g = cairo.LinearGradient(0, 0, 0, desk_y)
    g.add_color_stop_rgb(0, *BRAND["wall"]); g.add_color_stop_rgb(1, *BRAND["cream"])
    cr.rectangle(0, 0, W, H); cr.set_source(g); cr.fill()
    # soft brand blobs
    for (fx, fy, fr, c, a) in [(.12, .18, .28, "coral", .10), (.9, .12, .22, "green", .08), (.75, .55, .3, "orange", .07)]:
        rg = cairo.RadialGradient(W * fx, H * fy, 0, W * fx, H * fy, max(W, H) * fr)
        rg.add_color_stop_rgba(0, *rgb(c, a)); rg.add_color_stop_rgba(1, *rgb(c, 0))
        cr.rectangle(0, 0, W, H); cr.set_source(rg); cr.fill()
    # window frame on the wall
    u = min(W, H) / 900
    wx, wy, ww, wh = W * .06, H * .08, 230 * u, 260 * u
    rrect(cr, wx, wy, ww, wh, 14 * u); fill(cr, (.86, .93, .97))
    cr.set_source_rgba(*rgb("white")); cr.set_line_width(10 * u)
    rrect(cr, wx, wy, ww, wh, 14 * u); cr.stroke()
    cr.move_to(wx + ww / 2, wy); cr.line_to(wx + ww / 2, wy + wh); cr.move_to(wx, wy + wh / 2); cr.line_to(wx + ww, wy + wh / 2); cr.stroke()
    if seasonal:  # string lights
        for i in range(14):
            x = W * (i + .5) / 14; y = H * .03 + math.sin(i * .9) * 10 * u + 18 * u
            cr.arc(x, y, 7 * u, 0, 2 * math.pi); fill(cr, ["coral", "green", "orange"][i % 3], .85)
    # desk
    cr.rectangle(0, desk_y, W, H - desk_y); fill(cr, "wood")
    cr.rectangle(0, desk_y, W, 16 * u); fill(cr, "wood_d")
    g2 = cairo.LinearGradient(0, desk_y, 0, H)
    g2.add_color_stop_rgba(0, 0, 0, 0, .0); g2.add_color_stop_rgba(1, 0, 0, 0, .18)
    cr.rectangle(0, desk_y, W, H - desk_y); cr.set_source(g2); cr.fill()


# ---------------------------------------------------------------- props
def laptop(cr, x, y, w, screen_lines, badge):
    """Open laptop seen from the front; (x,y) = top-left of lid, w = width."""
    h = w * .66
    shadow(cr, x, y, w, h * 1.08, w * .03, w * .01)
    rrect(cr, x, y, w, h, w * .035); fill(cr, "grey")
    m = w * .04
    rrect(cr, x + m, y + m, w - 2 * m, h - 2 * m, w * .015); fill(cr, "screen")
    # screen UI
    sx, sy, sw = x + m * 1.8, y + m * 1.8, w - 3.6 * m
    rrect(cr, sx, sy, sw * .55, w * .055, w * .02); fill(cr, "green")
    text(cr, badge, sx + w * .02, sy + w * .04, w * .034, "white", maxw=sw * .5)
    yy = sy + w * .1
    for s in screen_lines:
        check(cr, sx + w * .022, yy, w * .018)
        text(cr, s, sx + w * .055, yy + w * .012, w * .033, "white", "normal", maxw=sw * .9)
        yy += w * .07
    # base
    cr.move_to(x - w * .07, y + h); cr.line_to(x + w * 1.07, y + h)
    cr.line_to(x + w * 1.02, y + h + w * .05); cr.line_to(x - w * .02, y + h + w * .05); cr.close_path()
    fill(cr, (.62, .64, .68))
    rrect(cr, x + w * .4, y + h, w * .2, w * .015, w * .007); fill(cr, (.5, .52, .56))


def clipboard(cr, x, y, w, title, items, tilt=-.06):
    h = w * 1.3
    cr.save(); cr.translate(x + w / 2, y + h / 2); cr.rotate(tilt); cr.translate(-w / 2, -h / 2)
    shadow(cr, 0, 0, w, h, w * .05, w * .015)
    rrect(cr, 0, 0, w, h, w * .05); fill(cr, "wood_d")
    rrect(cr, w * .06, w * .1, w * .88, h - w * .16, w * .025); fill(cr, "white")
    rrect(cr, w * .3, -w * .03, w * .4, w * .12, w * .03); fill(cr, (.7, .72, .75))
    text(cr, title, w / 2, w * .25, w * .085, "red", anchor="center", maxw=w * .8)
    yy = w * .4
    for s in items:
        check(cr, w * .16, yy, w * .045)
        text(cr, s, w * .25, yy + w * .028, w * .068, "ink", "normal", maxw=w * .66)
        cr.move_to(w * .12, yy + w * .075); cr.line_to(w * .88, yy + w * .075)
        cr.set_source_rgba(0, 0, 0, .08); cr.set_line_width(w * .006); cr.stroke()
        yy += w * .15
    cr.restore()


def magnifier(cr, x, y, r):
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(x + r * .7, y + r * .7); cr.line_to(x + r * 1.7, y + r * 1.7)
    cr.set_line_width(r * .32); cr.set_source_rgba(*rgb("wood_d")); cr.stroke()
    cr.arc(x, y, r, 0, 2 * math.pi); cr.set_source_rgba(.85, .94, 1, .45); cr.fill_preserve()
    cr.set_line_width(r * .16); cr.set_source_rgba(*rgb("grey")); cr.stroke()
    cr.arc(x - r * .3, y - r * .3, r * .25, math.pi, 1.5 * math.pi); cr.set_line_width(r * .08)
    cr.set_source_rgba(1, 1, 1, .8); cr.stroke()


def monitor(cr, x, y, w, content, label):
    h = w * .6
    # stand
    cr.rectangle(x + w * .46, y + h, w * .08, w * .14); fill(cr, (.55, .57, .6))
    rrect(cr, x + w * .32, y + h + w * .13, w * .36, w * .035, w * .015); fill(cr, (.48, .5, .54))
    shadow(cr, x, y, w, h, w * .025, w * .01)
    rrect(cr, x, y, w, h, w * .025); fill(cr, "ink")
    m = w * .025
    rrect(cr, x + m, y + m, w - 2 * m, h - 2 * m, w * .012)
    g = cairo.LinearGradient(x, y, x + w, y + h)
    g.add_color_stop_rgb(0, *((.95, .72, .6) if content == "a" else (.6, .85, .72)))
    g.add_color_stop_rgb(1, *((.88, .44, .37) if content == "a" else (.18, .56, .36)))
    cr.set_source(g); cr.fill()
    ix, iy, iw = x + m * 2.5, y + m * 2.5, w - 5 * m
    for i in range(3):  # app windows
        rrect(cr, ix + i * iw * .05, iy + i * w * .06, iw * .62, w * .2, w * .012); fill(cr, "white", .85 - i * .15)
        rrect(cr, ix + i * iw * .05, iy + i * w * .06, iw * .62, w * .03, w * .012); fill(cr, "ink", .25)
    text(cr, label, x + w - m * 3, y + h - m * 3, w * .07, "white", anchor="right")


def cable(cr, x1, y1, x2, y2, sag):
    cr.move_to(x1, y1); cr.curve_to(x1, y1 + sag, x2, y2 + sag, x2, y2)
    cr.set_line_width(max(3, sag * .06)); cr.set_source_rgba(*rgb("ink", .8)); cr.stroke()


# ---------------------------------------------------------------- scenes
def scene_refurb(cr, nk, spec):
    """Nika behind the desk, holding a checklist (covers her raised hand)
    and presenting a refurbished laptop (covers what she holds)."""
    X, Y, S = nk
    laptop(cr, X + S * .52, Y + S * .36, S * .46, spec["screen"], spec["badge"])
    clipboard(cr, X + S * .06, Y + S * .30, S * .33, spec["clip_title"], spec["checklist"])
    magnifier(cr, X + S * .93, Y + S * .70, S * .07)


def scene_monitors(cr, nk, spec):
    """Nika between two monitors that sit in front of her hands."""
    X, Y, S = nk
    monitor(cr, X - S * .07, Y + S * .355, S * .48, "a", "1")
    monitor(cr, X + S * .59, Y + S * .365, S * .48, "b", "2")
    # little keyboard + mug
    rrect(cr, X + S * .32, Y + S * .71, S * .36, S * .06, S * .015); fill(cr, (.92, .92, .94))
    for r in range(2):
        for c in range(10):
            rrect(cr, X + S * (.335 + c * .034), Y + S * (.72 + r * .022), S * .028, S * .016, S * .004); fill(cr, (.78, .78, .8))
    rrect(cr, X + S * .72, Y + S * .74, S * .07, S * .08, S * .012); fill(cr, "coral")
    cr.arc(X + S * .795, Y + S * .78, S * .022, -math.pi / 2, math.pi / 2); cr.set_line_width(S * .01); cr.set_source_rgba(*rgb("coral")); cr.stroke()


def phone(cr, x, y, w, title, lines, icon_name):
    h = w * 1.9
    shadow(cr, x, y, w, h, w * .14, w * .03)
    rrect(cr, x, y, w, h, w * .14); fill(cr, "ink")
    m = w * .06
    rrect(cr, x + m, y + m, w - 2 * m, h - 2 * m, w * .1); fill(cr, "white")
    rrect(cr, x + w * .38, y + m * 1.4, w * .24, w * .05, w * .025); fill(cr, "ink")
    rrect(cr, x + m, y + w * .2, w - 2 * m, w * .42, 0); fill(cr, "coral", .14)
    icon(cr, icon_name, x + w / 2, y + w * .41, w * .32, "coral", 2.2)
    text(cr, title, x + w / 2, y + w * .8, w * .1, "red", anchor="center", maxw=w * .8)
    yy = y + w * .98
    for ln in lines[:3]:
        check(cr, x + w * .17, yy, w * .045)
        text(cr, ln, x + w * .26, yy + w * .028, w * .072, "ink", "normal", maxw=w * .66)
        yy += w * .2


def board(cr, x, y, w, word, icon_name, color="green"):
    """Hand-held sign with a big free icon and one word."""
    h = w * .95
    cr.save(); cr.translate(x + w / 2, y + h / 2); cr.rotate(.05); cr.translate(-w / 2, -h / 2)
    shadow(cr, 0, 0, w, h, w * .06, w * .015)
    rrect(cr, 0, 0, w, h, w * .06); fill(cr, color)
    rrect(cr, w * .04, w * .04, w * .92, h - w * .08, w * .045); cr.set_source_rgba(1, 1, 1, .35); cr.set_line_width(w * .012); cr.stroke()
    icon(cr, icon_name, w / 2, h * .42, w * .44, "white", 2.0)
    text(cr, word, w / 2, h * .85, w * .13, "white", anchor="center", maxw=w * .84)
    cr.restore()


def scene_tip(cr, nk, spec):
    """Tip posts: Nika holds a phone (raised hand) and a sign (other hand).
    Spec: phone_title, phone_lines[3], phone_icon, sign_word, sign_icon,
    sign_color (green/coral/red/orange), optional laptop=true to swap the sign
    for a laptop (uses badge + screen like the checklist scene)."""
    X, Y, S = nk
    if spec.get("laptop"):
        laptop(cr, X + S * .52, Y + S * .36, S * .46, spec.get("screen", []), spec.get("badge", ""))
    else:
        board(cr, X + S * .56, Y + S * .40, S * .40, spec.get("sign_word", "TIP"), spec.get("sign_icon", "badge-check"), spec.get("sign_color", "green"))
    phone(cr, X + S * .10, Y + S * .26, S * .27, spec.get("phone_title", "Nika's tip"), spec.get("phone_lines", []), spec.get("phone_icon", "smartphone"))


SCENES = {"refurb": scene_refurb, "checklist": scene_refurb, "monitors": scene_monitors, "tip": scene_tip}

# Nika placement per size: (x, y, size) in canvas fractions of W/H; desk line
# is Nika-y + DESK*S. Text panel placement per size.
DESK = .62
LAYOUT = {
    "card":   dict(nika=(.5, .03, .96), side="none"),
    "header": dict(nika=(.62, .02, 1.12), side="left"),
    "pin":    dict(nika=(.5, .30, .74), side="top"),
    "post":   dict(nika=(.5, .27, .66), side="top"),
}


HERE = os.path.dirname(os.path.abspath(__file__))
ICON_DIR = os.environ.get("NIKA_ICONS", os.path.join(HERE, "icons"))


def pil_surface(im):
    import numpy as np
    im = im.convert("RGBA")
    w, h = im.size
    r, g, b, a = im.split()
    arr = np.array(Image.merge("RGBA", (b, g, r, a))).astype(np.uint16)
    arr[..., :3] = arr[..., :3] * arr[..., 3:4] // 255
    data = arr.astype("uint8").tobytes()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    stride, buf = surf.get_stride(), surf.get_data()
    for row in range(h):
        buf[row * stride: row * stride + w * 4] = data[row * w * 4:(row + 1) * w * 4]
    surf.mark_dirty()
    return surf


def icon(cr, name, x, y, size, color="coral", stroke=2.0):
    """Draw a Lucide icon (ISC licence, free) centred at x,y."""
    path = os.path.join(ICON_DIR, name + ".svg")
    if not os.path.exists(path):
        return False
    import cairosvg
    c = rgb(color)
    hexc = "#%02x%02x%02x" % tuple(int(v * 255) for v in c[:3])
    svg = open(path).read().replace("currentColor", hexc).replace('stroke-width="2"', 'stroke-width="%s"' % stroke)
    png = cairosvg.svg2png(bytestring=svg.encode(), output_width=int(size), output_height=int(size))
    cr.set_source_surface(pil_surface(Image.open(io.BytesIO(png))), x - size / 2, y - size / 2); cr.paint()
    return True


def photo_room(cr, W, H, desk_y, spec):
    """Free photo (e.g. Unsplash licence) as a soft, brand-tinted wall."""
    from PIL import ImageFilter
    im = Image.open(spec["photo"]).convert("RGB")
    sc = max(W / im.width, desk_y / im.height)
    im = im.resize((max(1, int(im.width * sc / 4)), max(1, int(im.height * sc / 4))), Image.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(4)).resize((int(im.width * 4), int(im.height * 4)), Image.LANCZOS)
    x0 = (im.width - W) // 2
    im = im.crop((x0, 0, x0 + W, int(desk_y) + 2))
    cr.set_source_surface(pil_surface(im), 0, 0); cr.paint()
    cr.rectangle(0, 0, W, desk_y); fill(cr, "cream", .55)


def load_nika(path):
    im = Image.open(path).convert("RGBA")
    return im


def nika_surface(im, size):
    return pil_surface(im.resize((size, size), Image.LANCZOS))


def _old_nika_surface(im, size):
    im = im.resize((size, size), Image.LANCZOS)
    r, g, b, a = im.split()
    bgra = Image.merge("RGBA", (b, g, r, a))
    # premultiply for cairo
    import numpy as np
    arr = np.array(bgra).astype(np.uint16)
    arr[..., :3] = arr[..., :3] * arr[..., 3:4] // 255
    arr = arr.astype("uint8")
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    stride = surf.get_stride()
    buf = surf.get_data()
    data = arr.tobytes()
    for row in range(size):
        buf[row * stride: row * stride + size * 4] = data[row * size * 4:(row + 1) * size * 4]
    surf.mark_dirty()
    return surf


def render(spec, kind, nika_img, out_path):
    W, H = SIZES[kind]
    L = LAYOUT[kind]
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    fx, fy, fs = L["nika"]
    S = int(min(W, H) * fs) if kind not in ("pin", "post") else int(W * fs * 1.25)
    X = W * fx - S / 2
    Y = H * fy
    desk_y = Y + DESK * S
    room(cr, W, H, desk_y, spec.get("seasonal", True))
    if spec.get("photo") and os.path.exists(spec["photo"]):
        photo_room(cr, W, H, desk_y, spec)
        if spec.get("seasonal", True):
            u0 = min(W, H) / 900
            for i in range(14):
                x = W * (i + .5) / 14; y = H * .03 + math.sin(i * .9) * 10 * u0 + 18 * u0
                cr.arc(x, y, 7 * u0, 0, 2 * math.pi); fill(cr, ["coral", "green", "orange"][i % 3], .9)

    # Nika (photo unchanged), soft contact shadow behind her
    rg = cairo.RadialGradient(X + S / 2, desk_y, 0, X + S / 2, desk_y, S * .45)
    rg.add_color_stop_rgba(0, 0, 0, 0, .12); rg.add_color_stop_rgba(1, 0, 0, 0, 0)
    cr.rectangle(0, 0, W, H); cr.set_source(rg); cr.fill()
    cr.save(); cr.rectangle(0, 0, W, desk_y + 2); cr.clip()
    cr.set_source_surface(nika_surface(nika_img, S), X, Y); cr.paint(); cr.restore()
    # desk front edge redrawn over her
    cr.rectangle(0, desk_y, W, 16 * min(W, H) / 900); fill(cr, "wood_d")

    SCENES[spec["scene"]](cr, (X, Y, S), spec)

    u = min(W, H) / 900
    # label chips
    chips = spec.get("chips", [])
    if kind == "card":
        cx, cy = 28 * u, H - 70 * u
        for c in chips[:3]:
            w, h = chip(cr, c, cx, cy, 24 * u); cx += w + 14 * u
    elif kind in ("pin", "post"):
        # one centred row above the footer
        cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(26 * u)
        ws = [cr.text_extents(c)[4] + 26 * u * 2.4 for c in chips[:3]]
        gap = 14 * u; total = sum(ws) + gap * (len(ws) - 1)
        cx = (W - total) / 2
        for c, w in zip(chips[:3], ws):
            chip(cr, c, cx, H - 200 * u, 26 * u); cx += w + gap

    # title panels
    if L["side"] == "left":
        pw = W * .44
        g = cairo.LinearGradient(0, 0, pw * 1.15, 0)
        g.add_color_stop_rgba(0, *rgb("cream", 1)); g.add_color_stop_rgba(.78, *rgb("cream", 1)); g.add_color_stop_rgba(1, *rgb("cream", 0))
        cr.rectangle(0, 0, pw * 1.15, H); cr.set_source(g); cr.fill()
        x0 = 64 * u
        rrect(cr, x0, 70 * u, 190 * u, 44 * u, 22 * u); fill(cr, "coral")
        text(cr, spec.get("kicker", "BUYING GUIDE"), x0 + 95 * u, 100 * u, 21 * u, "white", anchor="center")
        lines = wrap(cr, spec["title"], 60 * u, pw - x0)
        yy = 185 * u
        for ln in lines[:4]:
            text(cr, ln, x0, yy, 60 * u, "ink"); yy += 70 * u
        cx = x0
        for c in chips[:2]:
            w, h = chip(cr, c, cx, yy + 6 * u, 22 * u); cx += w + 12 * u
    elif L["side"] == "top":
        ts = (66 if kind == "pin" else 58) * u
        lines = wrap(cr, spec.get("pin_title", spec["title"]), ts, W - 160 * u)[:3]
        ph = 200 * u + (len(lines) - 1) * ts * 1.18 + (64 * u if spec.get("pin_sub") else 10 * u) + 30 * u
        rrect(cr, 40 * u, 40 * u, W - 80 * u, max(ph, H * .2), 34 * u); fill(cr, "white", .94)
        rrect(cr, W / 2 - 120 * u, 70 * u, 240 * u, 52 * u, 26 * u); fill(cr, "coral")
        text(cr, spec.get("kicker", "BUYING GUIDE"), W / 2, 105 * u, 25 * u, "white", anchor="center", maxw=220 * u)
        yy = 200 * u
        for ln in lines:
            text(cr, ln, W / 2, yy, ts, "ink", anchor="center"); yy += ts * 1.18
        text(cr, spec.get("pin_sub", ""), W / 2, yy + 6 * u, 32 * u, "red", "normal", anchor="center", maxw=W - 160 * u)
        # footer bar
        cr.rectangle(0, H - 90 * u, W, 90 * u); fill(cr, "green")
        text(cr, spec.get("footer", "Nikayana Smart Deals  ·  Guides by Nika"), W / 2, H - 34 * u, 30 * u, "white", anchor="center")

    if spec.get("photo_credit"):
        u = min(W, H) / 900
        yb = H - (100 if kind in ("pin", "post") else 12) * u
        text(cr, spec["photo_credit"], W - 14 * u, yb, 15 * u, (1, 1, 1), "normal", anchor="right")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    buf = io.BytesIO(); surf.write_to_png(buf)
    Image.open(buf).convert("RGB").save(out_path, "PNG")
    if out_path.endswith(".png"):
        Image.open(out_path).save(out_path[:-4] + ".jpg", "JPEG", quality=86)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nika", required=True); ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--only")
    ap.add_argument("--sizes", default="card,header,pin")
    a = ap.parse_args()
    nika = load_nika(a.nika)
    specs = json.load(open(a.spec))
    for slug, spec in specs.items():
        if a.only and slug != a.only:
            continue
        for kind in a.sizes.split(","):
            p = os.path.join(a.out, f"{slug}-{kind}.png")
            render(spec, kind, nika, p); print("wrote", p)


if __name__ == "__main__":
    main()
