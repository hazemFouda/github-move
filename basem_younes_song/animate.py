"""Animated cartoon video for the song: little Younes (galabeya, tarboush, Saidi stick dance)
and his mom (headscarf, tambourine) dancing in a festive village square, lyrics at the bottom.

Needs: pycairo, Pillow (raqm), numpy, ffmpeg with libass, Amiri font.
Run after make_song.py:  python3 animate.py   -> basem_younes_animated.mp4
"""
import math
import os
import random
import subprocess

import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import make_song as song
import make_video as mv

W, H = 1920, 1080
FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__))
BEAT, BAR = song.BEAT, song.BAR
TOTAL = song.TOTAL_BARS * BAR
GROUND = 640
FEET = 850


def rgb(c, a=1.0):
    return (c[0] / 255, c[1] / 255, c[2] / 255, a)


PAL = dict(
    gold=(240, 190, 70), terra=(196, 78, 48), teal=(26, 120, 118), pink=(214, 70, 120),
    cream=(248, 234, 204), skin=(214, 160, 118), skin_d=(176, 120, 84), dark=(40, 24, 30),
    blue=(110, 165, 225), red=(200, 35, 40), green=(70, 150, 80), purple=(120, 60, 150),
)
FLAG_COLORS = [PAL["red"], PAL["gold"], PAL["teal"], PAL["pink"], PAL["green"], PAL["blue"],
               PAL["purple"]]


def section_at(t):
    s = 0.0
    for name, bars in song.SECTIONS:
        if t < s + bars * BAR:
            return name, t - s
        s += bars * BAR
    return "end", t - s


# ------------------------------------------------------------------ helpers
def circle(cr, x, y, r, col):
    cr.arc(x, y, r, 0, 2 * math.pi)
    cr.set_source_rgba(*rgb(col) if len(col) == 3 else col)
    cr.fill()


def ellipse(cr, x, y, rx, ry, col, alpha=1.0):
    cr.save()
    cr.translate(x, y)
    cr.scale(rx, ry)
    cr.arc(0, 0, 1, 0, 2 * math.pi)
    cr.restore()
    cr.set_source_rgba(*rgb(col, alpha))
    cr.fill()


def limb(cr, pts, width, col):
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.move_to(*pts[0])
    for p in pts[1:]:
        cr.line_to(*p)
    cr.set_line_width(width)
    cr.set_source_rgba(*rgb(col))
    cr.stroke()


def arm_points(shoulder, hand, elbow_out):
    sx, sy = shoulder
    hx, hy = hand
    mx, my = (sx + hx) / 2, (sy + hy) / 2
    dx, dy = hx - sx, hy - sy
    n = math.hypot(dx, dy) or 1
    return [shoulder, (mx - dy / n * elbow_out, my + dx / n * elbow_out), hand]


def text_surface(text, size, fill, stroke=(30, 15, 20)):
    font = ImageFont.truetype(mv.FONT, size, layout_engine=ImageFont.Layout.RAQM)
    pad = size // 2
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, r, b = probe.textbbox((0, 0), text, font=font, direction="rtl", stroke_width=5)
    img = Image.new("RGBA", (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((pad - l, pad - t), text, font=font, fill=fill + (255,),
                             direction="rtl", stroke_width=5, stroke_fill=stroke + (255,))
    a = np.asarray(img).astype(np.float32)
    alpha = a[..., 3:4] / 255
    bgra = np.concatenate([a[..., 2:3] * alpha, a[..., 1:2] * alpha, a[..., 0:1] * alpha,
                           a[..., 3:4]], axis=2).astype(np.uint8)
    h, w = bgra.shape[:2]
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, w)
    buf = np.zeros((h, stride // 4, 4), np.uint8)
    buf[:, :w] = bgra
    surf = cairo.ImageSurface.create_for_data(bytearray(buf.tobytes()), cairo.FORMAT_ARGB32, w, h,
                                              stride)
    return surf, w, h


# ------------------------------------------------------------------ static background
def build_background():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    g = cairo.LinearGradient(0, 0, 0, GROUND)
    g.add_color_stop_rgb(0, 0.09, 0.07, 0.24)
    g.add_color_stop_rgb(0.7, 0.30, 0.16, 0.36)
    g.add_color_stop_rgb(1, 0.62, 0.32, 0.34)
    cr.set_source(g)
    cr.paint()
    rnd = random.Random(5)
    for _ in range(170):
        circle(cr, rnd.uniform(0, W), rnd.uniform(0, GROUND - 200), rnd.choice((1, 1.5, 2.2)),
               (1, 0.95, 0.8, rnd.uniform(0.4, 0.95)))
    # crescent moon
    circle(cr, 1700, 150, 62, (1, 0.93, 0.7, 1))
    circle(cr, 1728, 132, 58, (0.10, 0.08, 0.25, 1))

    # houses
    rnd = random.Random(11)
    x = -30
    house_cols = [(205, 150, 100), (186, 124, 84), (222, 180, 128), (170, 110, 80),
                  (196, 160, 120)]
    while x < W:
        w = rnd.randint(170, 280)
        h = rnd.randint(190, 330)
        col = rnd.choice(house_cols)
        top = GROUND - h
        cr.rectangle(x, top, w, h)
        cr.set_source_rgba(*rgb(col))
        cr.fill()
        cr.rectangle(x, top, w, 14)
        cr.set_source_rgba(*rgb(tuple(int(c * 0.8) for c in col)))
        cr.fill()
        # arched windows, some lit
        for wx in range(x + 30, x + w - 50, 75):
            for wy in range(top + 50, GROUND - 90, 110):
                lit = rnd.random() < 0.7
                c = (255, 205, 110) if lit else (70, 45, 50)
                cr.move_to(wx, wy + 60)
                cr.line_to(wx, wy + 18)
                cr.arc(wx + 18, wy + 18, 18, math.pi, 0)
                cr.line_to(wx + 36, wy + 60)
                cr.close_path()
                cr.set_source_rgba(*rgb(c))
                cr.fill()
        x += w + rnd.randint(-10, 20)
    # dome and minaret on the left
    cr.rectangle(330, 230, 40, GROUND - 230)
    cr.set_source_rgba(*rgb((230, 200, 150)))
    cr.fill()
    cr.arc(350, 232, 26, math.pi, 0)
    cr.fill()
    cr.rectangle(320, 300, 60, 12)
    cr.fill()
    cr.arc(470, 400, 90, math.pi, 0)
    cr.set_source_rgba(*rgb((226, 190, 140)))
    cr.fill()
    cr.rectangle(380, 398, 180, GROUND - 398)
    cr.fill()
    # plaza floor
    g = cairo.LinearGradient(0, GROUND, 0, H)
    g.add_color_stop_rgb(0, 0.66, 0.45, 0.32)
    g.add_color_stop_rgb(1, 0.42, 0.27, 0.20)
    cr.rectangle(0, GROUND, W, H - GROUND)
    cr.set_source(g)
    cr.fill()
    for i in range(1, 9):
        y = GROUND + (H - GROUND) * (i / 9) ** 1.5
        cr.move_to(0, y)
        cr.line_to(W, y)
    for i in range(-12, 13):
        cr.move_to(W / 2 + i * 60, GROUND)
        cr.line_to(W / 2 + i * 260, H)
    cr.set_source_rgba(0, 0, 0, 0.08)
    cr.set_line_width(2)
    cr.stroke()
    # warm stage light under the dancers
    rg = cairo.RadialGradient(W / 2, FEET, 20, W / 2, FEET, 520)
    rg.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.45)
    rg.add_color_stop_rgba(1, 1, 0.85, 0.5, 0)
    cr.save()
    cr.translate(0, FEET * 0.65)
    cr.scale(1, 0.35)
    cr.arc(W / 2, FEET, 520, 0, 2 * math.pi)
    cr.restore()
    cr.set_source(rg)
    cr.fill()
    return surf


# ------------------------------------------------------------------ animated decorations
def catenary(x, x0, x1, y, sag):
    u = (x - x0) / (x1 - x0)
    return y + sag * 4 * u * (1 - u)


def draw_flags(cr, t, y, sag, offset):
    cr.set_source_rgba(0.15, 0.1, 0.1, 1)
    cr.set_line_width(3)
    cr.move_to(-10, y)
    for x in range(-10, W + 20, 20):
        cr.line_to(x, catenary(x, -10, W + 10, y, sag))
    cr.stroke()
    for i, x in enumerate(range(20 + offset, W, 58)):
        yy = catenary(x, -10, W + 10, y, sag)
        ang = 0.18 * math.sin(2 * math.pi * t / 1.7 + i * 0.7)
        cr.save()
        cr.translate(x, yy)
        cr.rotate(ang)
        cr.move_to(-22, 0)
        cr.line_to(22, 0)
        cr.line_to(0, 48)
        cr.close_path()
        cr.set_source_rgba(*rgb(FLAG_COLORS[i % len(FLAG_COLORS)]))
        cr.fill()
        cr.restore()


def draw_lantern(cr, x, length, t, phase, col):
    ang = 0.13 * math.sin(2 * math.pi * t / 2.1 + phase)
    cr.save()
    cr.translate(x, 0)
    cr.rotate(ang)
    cr.move_to(0, 0)
    cr.line_to(0, length)
    cr.set_source_rgba(0.12, 0.08, 0.08, 1)
    cr.set_line_width(3)
    cr.stroke()
    cr.translate(0, length)
    flick = 0.85 + 0.15 * math.sin(t * 13 + phase * 3)
    glow = cairo.RadialGradient(0, 60, 5, 0, 60, 150)
    glow.add_color_stop_rgba(0, 1, 0.8, 0.4, 0.55 * flick)
    glow.add_color_stop_rgba(1, 1, 0.8, 0.4, 0)
    cr.arc(0, 60, 150, 0, 2 * math.pi)
    cr.set_source(glow)
    cr.fill()
    # fanous: cap, body with coloured panes, base
    cr.move_to(-14, 0)
    cr.line_to(14, 0)
    cr.line_to(30, 26)
    cr.line_to(-30, 26)
    cr.close_path()
    cr.set_source_rgba(*rgb((150, 105, 40)))
    cr.fill()
    cr.move_to(-30, 26)
    cr.line_to(30, 26)
    cr.line_to(38, 85)
    cr.line_to(22, 112)
    cr.line_to(-22, 112)
    cr.line_to(-38, 85)
    cr.close_path()
    cr.set_source_rgba(*rgb((150, 105, 40)))
    cr.fill_preserve()
    cr.set_source_rgba(*rgb(col, 1))
    cr.set_line_width(1)
    cr.stroke()
    for px in (-24, -6, 12):
        cr.rectangle(px, 34, 13, 62)
        cr.set_source_rgba(*rgb(col))
        cr.fill()
        cr.rectangle(px + 3, 40, 7, 50)
        cr.set_source_rgba(1, 0.92, 0.6, flick)
        cr.fill()
    cr.move_to(-22, 112)
    cr.line_to(22, 112)
    cr.line_to(0, 132)
    cr.close_path()
    cr.set_source_rgba(*rgb((150, 105, 40)))
    cr.fill()
    cr.restore()


def draw_crowd(cr, t, p):
    people = [(70, 0, PAL["terra"]), (200, 1, PAL["purple"]), (1720, 0, PAL["green"]),
              (1850, 1, PAL["blue"])]
    for x, ph, col in people:
        bob = 8 * abs(math.sin(math.pi * (p + ph * 0.5)))
        base = 900
        shade = tuple(int(c * 0.45) for c in col)
        cr.move_to(x - 55, base)
        cr.curve_to(x - 50, base - 160, x + 50, base - 160, x + 55, base)
        cr.close_path()
        cr.set_source_rgba(*rgb(shade))
        cr.fill()
        circle(cr, x, base - 190 - bob, 34, tuple(int(c * 0.55) for c in PAL["skin_d"]))
        clap = abs(math.cos(math.pi * p))  # hands meet on every beat
        for s in (-1, 1):
            hx = x + s * (10 + 40 * (1 - clap))
            limb(cr, [(x + s * 35, base - 140), (x + s * 55, base - 190), (hx, base - 230 - bob)],
                 18, shade)


def draw_confetti(cr, t, strength):
    if strength <= 0:
        return
    rnd = random.Random(21)
    for i in range(110):
        x0 = rnd.uniform(0, W)
        sp = rnd.uniform(90, 190)
        y0 = rnd.uniform(0, H)
        col = FLAG_COLORS[i % len(FLAG_COLORS)]
        y = (y0 + sp * t) % (H + 40) - 20
        x = x0 + 30 * math.sin(t * 1.3 + i)
        cr.save()
        cr.translate(x, y)
        cr.rotate(t * 3 + i)
        cr.scale(1, abs(math.sin(t * 4 + i)) + 0.2)
        cr.rectangle(-7, -4, 14, 8)
        cr.set_source_rgba(*rgb(col, 0.9 * strength))
        cr.fill()
        cr.restore()


# ------------------------------------------------------------------ characters
def draw_face(cr, x, y, scale, t, seed, mouth_open):
    blink = (t * 0.37 + seed) % 3.3 < 0.12
    for s in (-1, 1):
        ex, ey = x + s * 18 * scale, y - 6 * scale
        if blink:
            cr.move_to(ex - 8 * scale, ey)
            cr.line_to(ex + 8 * scale, ey)
            cr.set_source_rgba(*rgb(PAL["dark"]))
            cr.set_line_width(3 * scale)
            cr.stroke()
        else:
            ellipse(cr, ex, ey, 7 * scale, 9 * scale, PAL["dark"])
            circle(cr, ex + 2.5 * scale, ey - 3 * scale, 2.4 * scale, (1, 1, 1, 1))
        circle(cr, x + s * 30 * scale, y + 12 * scale, 8 * scale, (0.95, 0.45, 0.45, 0.45))
    if mouth_open:
        cr.move_to(x - 14 * scale, y + 16 * scale)
        cr.curve_to(x - 10 * scale, y + 36 * scale, x + 10 * scale, y + 36 * scale,
                    x + 14 * scale, y + 16 * scale)
        cr.close_path()
        cr.set_source_rgba(*rgb((130, 30, 40)))
        cr.fill()
        ellipse(cr, x, y + 27 * scale, 6 * scale, 3.5 * scale, (230, 110, 110))
    else:
        cr.arc(x, y + 12 * scale, 13 * scale, 0.2 * math.pi, 0.8 * math.pi)
        cr.set_source_rgba(*rgb((130, 30, 40)))
        cr.set_line_width(4 * scale)
        cr.stroke()


def draw_mom(cr, x, t, p, energy, final):
    bounce = 0 if final else 12 * abs(math.sin(math.pi * p)) * energy
    sway = 0 if final else 0.06 * math.sin(math.pi * p) * energy
    cr.save()
    cr.translate(x, FEET - bounce)
    cr.rotate(sway)
    # shadow
    cr.save()
    cr.rotate(-sway)
    ellipse(cr, 0, bounce + 4, 120, 18, (0, 0, 0), 0.3)
    cr.restore()
    cr.push_group()
    dress, trim = PAL["teal"], PAL["gold"]
    # feet
    ellipse(cr, -40, -4, 26, 12, PAL["dark"])
    ellipse(cr, 40, -4, 26, 12, PAL["dark"])
    # dress (galabeya)
    cr.move_to(-58, -390)
    cr.curve_to(-80, -250, -120, -120, -120, -10)
    cr.line_to(120, -10)
    cr.curve_to(120, -120, 80, -250, 58, -390)
    cr.close_path()
    cr.set_source_rgba(*rgb(dress))
    cr.fill()
    for yy, ww in ((-40, 116), (-70, 112)):
        cr.rectangle(-ww, yy, 2 * ww, 10)
        cr.set_source_rgba(*rgb(trim))
        cr.fill()
    for i in range(-3, 4):
        circle(cr, i * 28, -150 + (i % 2) * 20, 6, PAL["cream"])
    # tambourine hand (left, raised) and hitting hand (right)
    shake = 0 if final else 14 * math.sin(2 * math.pi * p * 2)
    lh = (-150, -600 + shake)
    hit = 0 if final else max(0.0, math.cos(2 * math.pi * p)) ** 4 * energy
    rh = (150, -600) if final else (100 - 200 * hit, -300 - 260 * hit)
    limb(cr, arm_points((-50, -370), lh, -30), 36, dress)
    limb(cr, arm_points((50, -370), rh, 30), 36, dress)
    circle(cr, *lh, 17, PAL["skin"])
    circle(cr, *rh, 17, PAL["skin"])
    # riq (tambourine)
    tx, ty = lh[0], lh[1] - 30
    circle(cr, tx, ty, 50, (180, 120, 60))
    circle(cr, tx, ty, 40, (238, 222, 190))
    for k in range(5):
        a = k * 2 * math.pi / 5 + t * 2
        circle(cr, tx + 45 * math.cos(a), ty + 45 * math.sin(a), 8, (220, 220, 225))
    # head with headscarf (tarha)
    hy = -455
    circle(cr, 0, hy, 82, PAL["pink"])
    cr.move_to(-70, hy + 20)
    cr.curve_to(-95, hy + 110, -60, hy + 120, -40, hy + 90)
    cr.line_to(40, hy + 90)
    cr.curve_to(60, hy + 120, 95, hy + 110, 70, hy + 20)
    cr.close_path()
    cr.set_source_rgba(*rgb(PAL["pink"]))
    cr.fill()
    ellipse(cr, 0, hy + 8, 55, 62, PAL["skin"])
    cr.arc(0, hy - 40, 62, math.pi * 1.05, math.pi * 1.95)
    cr.set_source_rgba(*rgb((240, 200, 90)))
    cr.set_line_width(7)
    cr.stroke()
    draw_face(cr, 0, hy + 5, 1.2, t, 0.4, mouth_open=True)
    cr.pop_group_to_source()
    cr.paint()
    cr.restore()
    return FEET - bounce - 560


def draw_younes(cr, x, t, p, energy, twirl, final):
    hop = 0 if final else 26 * abs(math.sin(math.pi * p)) * energy
    side = 0 if final or twirl else 22 * math.sin(math.pi * p / 2) * energy
    cr.save()
    cr.translate(x + side, FEET - hop)
    cr.save()
    ellipse(cr, 0, hop + 4, 70, 12, (0, 0, 0), 0.3)
    cr.restore()
    gal = PAL["blue"]
    # legs/feet (sandals)
    kick = 0 if final else 10 * math.sin(math.pi * p)
    limb(cr, [(-18, -60), (-24 - kick, -6)], 18, PAL["skin"])
    limb(cr, [(18, -60), (24 - kick, -6)], 18, PAL["skin"])
    ellipse(cr, -26 - kick, -2, 18, 8, (120, 70, 40))
    ellipse(cr, 26 - kick, -2, 18, 8, (120, 70, 40))
    # galabeya
    cr.move_to(-36, -230)
    cr.curve_to(-50, -150, -66, -90, -64, -48)
    cr.line_to(64, -48)
    cr.curve_to(66, -90, 50, -150, 36, -230)
    cr.close_path()
    cr.set_source_rgba(*rgb(gal))
    cr.fill()
    cr.move_to(0, -230)
    cr.line_to(0, -170)
    cr.set_source_rgba(*rgb(PAL["cream"]))
    cr.set_line_width(5)
    cr.stroke()
    # stick arm (right) and waving arm (left)
    if final:
        rh, stick_ang = (70, -330), -math.pi / 2
        lh = (-75, -330)
    elif twirl:
        a = 2 * math.pi * p / 2
        rh = (40 + 18 * math.cos(a), -335 + 12 * math.sin(a))
        stick_ang = a
        lh = (-62, -200 + 10 * math.sin(math.pi * p))
    else:
        rh = (58, -250 + 12 * math.sin(math.pi * p))
        stick_ang = -math.pi / 2 + 0.35 * math.sin(math.pi * p)
        lh = (-80, -300 + 30 * abs(math.sin(math.pi * p)))
    # stick (asaya), held in the middle when twirling, near the end otherwise
    L = 250
    c, s = math.cos(stick_ang), math.sin(stick_ang)
    if twirl:
        a0 = (rh[0] - c * L / 2, rh[1] - s * L / 2)
        a1 = (rh[0] + c * L / 2, rh[1] + s * L / 2)
    else:
        a0 = (rh[0] - c * 40, rh[1] - s * 40)
        a1 = (rh[0] + c * (L - 40), rh[1] + s * (L - 40))
    limb(cr, [a0, a1], 11, (120, 72, 38))
    limb(cr, arm_points((-30, -215), lh, -16), 22, gal)
    limb(cr, arm_points((30, -215), rh, 16), 22, gal)
    circle(cr, *lh, 11, PAL["skin"])
    circle(cr, *rh, 11, PAL["skin"])
    # head
    hy = -275
    circle(cr, 0, hy, 50, PAL["skin"])
    circle(cr, -50, hy + 2, 11, PAL["skin_d"])
    circle(cr, 50, hy + 2, 11, PAL["skin_d"])
    cr.arc(0, hy - 6, 47, math.pi * 1.1, math.pi * 1.9)
    cr.set_source_rgba(*rgb((50, 30, 25)))
    cr.set_line_width(12)
    cr.stroke()
    draw_face(cr, 0, hy + 4, 0.95, t, 1.7, mouth_open=True)
    # tarboush with swinging tassel
    cr.move_to(-34, hy - 34)
    cr.line_to(-26, hy - 90)
    cr.line_to(26, hy - 90)
    cr.line_to(34, hy - 34)
    cr.close_path()
    cr.set_source_rgba(*rgb(PAL["red"]))
    cr.fill()
    ellipse(cr, 0, hy - 90, 26, 6, (170, 25, 30))
    tas = 0.6 * math.sin(math.pi * p + 0.6) if not final else 0.2
    tx, ty = 0, hy - 90
    ex, ey = tx + 40 * math.sin(tas + 0.8), ty + 40 * math.cos(tas + 0.8)
    limb(cr, [(tx, ty), (ex, ey)], 4, PAL["dark"])
    circle(cr, ex, ey, 7, PAL["dark"])
    cr.restore()
    return FEET - hop - 395


# ------------------------------------------------------------------ frame
def render(t, cr, bg, labels):
    p = t / BEAT
    name, local = section_at(t)
    final = t > TOTAL - BAR
    energy = {"intro": 0.8, "chorus": 1.0, "inter": 1.0, "verse1": 0.75, "verse2": 0.75,
              "outro": 1.0}.get(name, 0.0)
    twirl = name in ("chorus", "inter", "outro")
    cr.set_source_surface(bg, 0, 0)
    cr.paint()
    draw_flags(cr, t, 70, 110, 0)
    for i, (x, length) in enumerate(((260, 150), (690, 230), (1240, 200), (1660, 140))):
        draw_lantern(cr, x, length, t, i * 1.3, FLAG_COLORS[(i * 2) % len(FLAG_COLORS)])
    draw_flags(cr, t, 190, 80, 25)
    draw_crowd(cr, t, p)
    mom_x, kid_x = W / 2 - 190, W / 2 + 190
    mom_top = draw_mom(cr, mom_x, t, p, energy, final)
    kid_top = draw_younes(cr, kid_x, t, p, energy, twirl, final)
    # name tags
    for (surf, w, h), x, y in ((labels["mom"], mom_x - 240, FEET - 230),
                               (labels["kid"], kid_x + 200, kid_top + 140)):
        cr.set_source_surface(surf, x - w / 2, y - h / 2)
        cr.paint()
    conf = 1.0 if name == "chorus" else (0.6 if name == "outro" else 0.0)
    draw_confetti(cr, t, conf)
    # lyric panel
    cr.rectangle(0, 870, W, H - 870)
    cr.set_source_rgba(0.06, 0.03, 0.08, 0.55)
    cr.fill()
    cr.rectangle(0, 868, W, 4)
    cr.set_source_rgba(*rgb(PAL["gold"]))
    cr.fill()


def main():
    audio = os.path.join(HERE, "basem_younes.mp3")
    if not os.path.exists(audio):
        song.main()
    bg = build_background()
    labels = {"mom": text_surface("ماما", 64, PAL["gold"]),
              "kid": text_surface("يونس", 64, PAL["gold"])}
    ass = mv.subtitles(now_y=930, next_y=1035, title_y=935, sub_y=1038, scale=0.9)
    out = os.path.join(HERE, "basem_younes_animated.mp4")
    duration = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio],
        capture_output=True, text=True).stdout)
    frames = int(duration * FPS)
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", audio,
        "-vf", f"ass={ass}:fontsdir={os.path.dirname(mv.FONT)},format=yuv420p",
        "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
        "-metadata", "title=يا باسم يا ابن يونس", out], stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    for f in range(frames):
        render(f / FPS, cr, bg, labels)
        surf.flush()
        ff.stdin.write(bytes(surf.get_data()))
        if f % 300 == 0:
            print(f"frame {f}/{frames}", flush=True)
    ff.stdin.close()
    ff.wait()
    print("wrote", out)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:  # preview frames: python3 animate.py 5 22 40
        bg = build_background()
        labels = {"mom": text_surface("ماما", 64, PAL["gold"]),
                  "kid": text_surface("يونس", 64, PAL["gold"])}
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        cr = cairo.Context(surf)
        for a in sys.argv[1:]:
            render(float(a), cr, bg, labels)
            surf.write_to_png(f"/tmp/claude-0/s/114367600220/scratchpad/a{a}.png")
    else:
        main()
