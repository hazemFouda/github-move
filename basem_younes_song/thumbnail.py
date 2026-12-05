"""YouTube thumbnail (1280x720) from the animated scene, with a big title.

Run:  python3 thumbnail.py  -> thumbnail.png
"""
import os

import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import animate as an
import make_video as mv

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, an.W, an.H)
    cr = cairo.Context(surf)
    labels = {"mom": an.text_surface("ماما", 64, an.PAL["gold"]),
              "kid": an.text_surface("يونس", 64, an.PAL["gold"])}
    an.render(15.3, cr, an.build_background(), labels)  # a chorus moment: confetti, stick up
    surf.flush()
    a = np.frombuffer(bytes(surf.get_data()), np.uint8).reshape(an.H, surf.get_stride() // 4, 4)
    img = Image.fromarray(a[:, :an.W, [2, 1, 0]].copy())

    d = ImageDraw.Draw(img)
    # title over the bottom panel
    f = ImageFont.truetype(mv.FONT, 165, layout_engine=ImageFont.Layout.RAQM)
    d.text((an.W / 2, 925), "يا باسم يا ابن يونس", font=f, fill=(250, 200, 70),
           anchor="mm", direction="rtl", stroke_width=12, stroke_fill=(45, 15, 25))
    # ribbon top-left
    d.rounded_rectangle([40, 250, 470, 360], 28, fill=(196, 50, 40), outline=(250, 200, 70),
                        width=6)
    f2 = ImageFont.truetype(mv.FONT, 78, layout_engine=ImageFont.Layout.RAQM)
    d.text((255, 298), "فلكلور صعيدي", font=f2, fill=(255, 245, 225), anchor="mm",
           direction="rtl")
    out = os.path.join(HERE, "thumbnail.png")
    img.resize((1280, 720), Image.LANCZOS).save(out, optimize=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
