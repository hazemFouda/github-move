"""Build a 1080p YouTube video for basem_younes.mp3: folk-styled background,
audio waveform, and lyrics timed to the song.

Needs: Pillow (with raqm), fonts-hosny-amiri, ffmpeg with libass.
Run after make_song.py:  python3 make_video.py
"""
import math
import os
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import make_song as song

W, H = 1920, 1080
HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp()
AMIRI = "/usr/share/fonts/truetype/fonts-hosny-amiri/Amiri-Bold.ttf"
GOLD = (233, 182, 77)
TERRA = (190, 74, 46)
TEAL = (24, 110, 112)
CREAM = (246, 232, 200)

LINES = {
    "chorus": ["يا باسم يا ابن يونس", "يا جدع يا ابن بلد",
               "ضحكتك نور في الدنيا", "وقلبك أبيض زي الفُل"],
    "verse1": ["لما تهل علينا", "تفرح كل الناس",
               "كلمتك زي العسل", "وطيبتك ملهاش قياس"],
    "verse2": ["يا صاحب يا حبيب", "يا اللي في وقت الضيق",
               "دايماً سابق خطوتك", "وبتنوّر الطريق"],
}


def find_font():
    for p in (AMIRI, "/usr/share/fonts/truetype/fonts-hosny-amiri/Amiri-Regular.ttf"):
        if os.path.exists(p):
            return p
    out = subprocess.run(["fc-match", "-f", "%{file}", "Amiri:bold"], capture_output=True, text=True)
    return out.stdout


FONT = find_font()


def khayamiya_band(draw, y0, h):
    """A strip of Egyptian tent-textile style geometry (khayamiya)."""
    draw.rectangle([0, y0, W, y0 + h], fill=TERRA)
    step = h
    for i, x in enumerate(range(-step, W + step, step)):
        cx, cy = x + step / 2, y0 + h / 2
        r = h * 0.42
        pts = [(cx + r * math.cos(a * math.pi / 4), cy + r * math.sin(a * math.pi / 4))
               for a in range(8)]
        draw.polygon(pts, fill=GOLD if i % 2 else TEAL)
        r2 = h * 0.22
        pts2 = [(cx + r2 * math.cos(a * math.pi / 2 + math.pi / 4),
                 cy + r2 * math.sin(a * math.pi / 2 + math.pi / 4)) for a in range(4)]
        draw.polygon(pts2, fill=CREAM)
        draw.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=TERRA)
    draw.line([0, y0, W, y0], fill=GOLD, width=4)
    draw.line([0, y0 + h, W, y0 + h], fill=GOLD, width=4)


def background():
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        for x in range(0, W):
            d = math.hypot((x - W / 2) / W, (y - H * 0.45) / H)
            k = max(0.0, 1 - d * 1.6)
            px[x, y] = (int(22 + 70 * k), int(20 + 38 * k), int(48 + 40 * k))
    draw = ImageDraw.Draw(img)
    # faint stars / lantern glow dots
    import random
    rnd = random.Random(3)
    for _ in range(140):
        x, y = rnd.randrange(W), rnd.randrange(110, H - 110)
        r = rnd.choice((1, 1, 2))
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(200, 180, 140))
    # palm silhouettes and a felucca-free horizon: simple Nile line
    draw.rectangle([0, 820, W, 860], fill=(16, 40, 60))
    for px0, s in ((150, 1.0), (260, 0.75), (1700, 0.9), (1790, 0.65)):
        base = 860
        top = base - int(330 * s)
        draw.line([px0, base, px0 + 12 * s, top], fill=(12, 14, 26), width=int(16 * s))
        for a in range(-80, 260, 40):
            ang = math.radians(a)
            ex = px0 + 12 * s + math.cos(ang) * 120 * s
            ey = top + math.sin(ang) * 60 * s + 30 * s
            draw.line([px0 + 12 * s, top, ex, ey], fill=(12, 14, 26), width=int(12 * s))
    khayamiya_band(draw, 0, 96)
    khayamiya_band(draw, H - 96, 96)
    # small title plate at the top-left of the lyric area
    f = ImageFont.truetype(FONT, 46, layout_engine=ImageFont.Layout.RAQM)
    draw.text((W / 2, 150), "فلكلور مصري  •  يا باسم يا ابن يونس", font=f, fill=GOLD,
              anchor="mm", direction="rtl")
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    p = os.path.join(TMP, "bg.png")
    img.save(p)
    return p


def ass_time(t):
    t = max(0, t)
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def subtitles(now_y=400, next_y=590, title_y=390, sub_y=600, scale=1.0, extra=()):
    fam = "Amiri"
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Now,{fam},{int(210*scale)},&H0094E6F6,&H0094E6F6,&H00180C10,&H64000000,-1,0,0,0,100,100,0,0,1,6,4,5,60,60,0,178
Style: Next,{fam},{int(115*scale)},&H00A0B4C8,&H00A0B4C8,&H00180C10,&H64000000,-1,0,0,0,100,100,0,0,1,3,2,5,60,60,0,178
Style: Title,{fam},250,&H004DB6E9,&H004DB6E9,&H00180C10,&H64000000,-1,0,0,0,100,100,0,0,1,7,5,5,60,60,0,178
Style: Sub,{fam},120,&H00C8E8F6,&H00C8E8F6,&H00180C10,&H64000000,-1,0,0,0,100,100,0,0,1,3,2,5,60,60,0,178

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    BAR = song.BAR
    total = song.TOTAL_BARS * BAR

    def add(style, a, b, text, y, fade=(250, 250)):
        ev.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},{style},,0,0,0,,"
                  f"{{\\pos({W // 2},{y})\\fad({fade[0]},{fade[1]})}}{text}")

    # title over the intro and over the outro
    intro = song.INTRO * BAR
    add("Title", 0.3, intro - 0.2, "يا باسم يا ابن يونس", title_y, (800, 300))
    add("Sub", 1.2, intro - 0.2, "أغنية فلكلور مصري", sub_y, (800, 300))
    out_start = total - song.OUTRO * BAR
    add("Title", out_start + 0.2, total + 2, "يا باسم يا ابن يونس", title_y, (600, 1500))
    add("Sub", out_start + 1.0, total + 2, "مع كل المحبة ♥", sub_y, (600, 1500))

    # sung lines: current line large, next line small underneath
    timeline = []
    t = 0.0
    for name, bars in song.SECTIONS:
        if name in LINES:
            for i, text in enumerate(LINES[name]):
                timeline.append((t + i * 2 * BAR, text))
        t += bars * BAR
    for i, (start, text) in enumerate(timeline):
        end = start + 2 * BAR
        add("Now", start - 0.15, end - 0.1, text, now_y, (150, 150))
        if i + 1 < len(timeline) and abs(timeline[i + 1][0] - end) < 0.01:
            add("Next", start - 0.15, end - 0.1, timeline[i + 1][1], next_y, (150, 150))
        elif i + 1 < len(timeline):  # an instrumental break follows: show what is coming
            nxt_start, nxt = timeline[i + 1]
            add("Next", end, nxt_start - 0.15, nxt, next_y, (300, 150))
    ev.extend(extra)
    p = os.path.join(TMP, "lyrics.ass")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(head + "\n".join(ev) + "\n")
    return p


def main():
    audio = os.path.join(HERE, "basem_younes.mp3")
    if not os.path.exists(audio):
        song.main()
    bg = background()
    ass = subtitles()
    out = os.path.join(HERE, "basem_younes.mp4")
    fc = (
        "[1:a]showwaves=s=1400x150:mode=cline:rate=30:colors=0xE9B64D|0xE9B64D:scale=sqrt:draw=full,"
        "format=rgba[wave];"
        "[0:v][wave]overlay=(W-w)/2:700,"
        f"ass={ass}:fontsdir=/usr/share/fonts/truetype/fonts-hosny-amiri,format=yuv420p[v]"
    )
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", bg,
        "-i", audio, "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-tune", "stillimage", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
        "-metadata", "title=يا باسم يا ابن يونس", out], check=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
