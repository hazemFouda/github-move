"""Generate "يا باسم يا ابن يونس": an Egyptian folk (Saidi) song sung by a male voice.

Voice: MBROLA ar1 (male Arabic diphone voice), driven note by note so it sings.
Music: synthesized mizmar, darbuka, tabl, riq and a drone, in maqam Bayati on D,
Saidi rhythm at 100 BPM.

Needs: mbrola + mbrola-ar1 (apt), numpy, scipy, ffmpeg, sox.
Run:   python3 make_song.py   (writes basem_younes.mp3 next to this file)
"""
import os
import subprocess
import tempfile

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

SR = 44100
BPM = 100
BEAT = 60.0 / BPM
BAR = 4 * BEAT
HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp()
rng = np.random.default_rng(7)

# Maqam Bayati on D3: D, E half-flat, F, G, A, Bb, C, D (degrees may go negative / above 7)
D3 = 146.83
STEPS = [0, 1.5, 3, 5, 7, 8, 10, 12]  # semitones


def freq(deg, octave=0):
    o, d = divmod(deg, 7)
    return D3 * 2 ** ((STEPS[d] + 12 * (o + octave)) / 12)


VOWELS = {"a", "i", "u", "a.", "i."}

# ---------------------------------------------------------------- lyrics
# Each line fills 2 bars (8 beats). Each syllable: (MBROLA phonemes, beats, scale degree)
CHORUS = [
    # يا باسم يا ابن يونس
    [("j a", .5, 4), ("b a", 1.5, 4), ("s i m", 1, 3), ("j a b", .5, 2), ("n i", .5, 3),
     ("j u", 1.5, 2), ("n i s", 2, 1)],
    # يا جدع يا ابن بلد
    [("j a", .5, 1), ("g a", 1, 2), ("d a H", 1.5, 3), ("j a b", .5, 2), ("n i", .5, 1),
     ("b a", 1.5, 1), ("l a d", 2, 0)],
    # ضحكتك نور في الدنيا
    [("d. i. X", 1, 4), ("k i", .5, 5), ("t a k", 1, 4), ("n u r", 1.5, 3), ("f i d", .5, 2),
     ("d u n", 1, 3), ("j a", 2, 4)],
    # وقلبك أبيض زي الفل
    [("w a", .5, 4), ("a l", .5, 3), ("b a k", 1, 2), ("a b", .5, 3), ("j a d.", 1, 2),
     ("z a j", .5, 1), ("j i l", 1, 1), ("f u l", 2.5, 0)],
]
VERSE1 = [
    # لما تهل علينا
    [("l a m", .5, 2), ("m a", .5, 3), ("t i h", 1, 4), ("h i l", 1, 4), ("H a", .5, 5),
     ("l i", 1.5, 4), ("n a", 2.5, 3)],
    # تفرح كل الناس
    [("t i f", .5, 3), ("r a X", 1, 4), ("k u l", 1, 3), ("l i n", 1, 2), ("n a s", 3.5, 1)],
    # كلمتك زي العسل
    [("k i l", .5, 2), ("m i", .5, 3), ("t a k", 1, 4), ("z a j", 1, 3), ("j i l", .5, 2),
     ("H a", 1, 3), ("s a l", 3, 2)],
    # وطيبتك ملهاش قياس
    [("w i", .5, 2), ("t. i. j", .5, 2), ("b i", .5, 1), ("t a k", 1, 2), ("m a l", .5, 1),
     ("h a S", 1.5, 1), ("i", .5, 0), ("j a s", 2.5, 0)],
]
VERSE2 = [
    # يا صاحب يا حبيب
    [("j a", .5, 4), ("s. a.", 1.5, 6), ("X i b", 1, 5), ("j a", .5, 4), ("X a", 1, 5),
     ("b i b", 3, 4)],
    # يا اللي في وقت الضيق
    [("j a l", .5, 4), ("l i", .5, 3), ("f i", .5, 4), ("w a ?", 1, 5), ("t i d.", 1, 4),
     ("d. i.", 3, 3)],
    # دايماً سابق خطوتك
    [("d a j", .5, 2), ("m a n", .5, 3), ("s a", 1, 4), ("b i ?", 1, 3), ("x a t.", .5, 2),
     ("w i", .5, 3), ("t a k", 3, 2)],
    # وبتنور الطريق
    [("w i", .5, 1), ("b i t", .5, 2), ("n a w", 1, 3), ("w a r", 1, 2), ("i t.", .5, 1),
     ("t. a.", 1, 1), ("r i ?", 3, 0)],
]

# Song layout in bars
INTRO, INTERLUDE, OUTRO = 4, 2, 4
SECTIONS = [("intro", INTRO), ("chorus", 8), ("inter", INTERLUDE), ("verse1", 8),
            ("chorus", 8), ("inter", INTERLUDE), ("verse2", 8), ("chorus", 8), ("outro", OUTRO)]
TOTAL_BARS = sum(n for _, n in SECTIONS)
N = int((TOTAL_BARS * BAR + 3) * SR)


def section_lines():
    """Yield (start_time, line) for every sung line."""
    t = 0.0
    for name, bars in SECTIONS:
        lines = {"chorus": CHORUS, "verse1": VERSE1, "verse2": VERSE2}.get(name)
        if lines:
            for i, line in enumerate(lines):
                yield t + i * 2 * BAR, line
        t += bars * BAR


# ---------------------------------------------------------------- voice (MBROLA)
def sing_line(line):
    """Return a .pho string singing one line, starting exactly at t=0, lasting 8 beats."""
    out = []
    used = 0.0
    prev_f = None
    for phon, beats, deg in line:
        dur_ms = beats * BEAT * 1000
        f = freq(deg)
        ph = phon.split()
        vi = max(i for i, p in enumerate(ph) if p in VOWELS)
        cons = [p for i, p in enumerate(ph) if i != vi]
        cdur = [65 if p not in ("j", "w", "l", "m", "n", "r") else 55 for p in cons]
        vdur = max(80, dur_ms - sum(cdur))
        for i, p in enumerate(ph):
            if i == vi:
                pts = []
                start = prev_f if prev_f else f
                pts += [(0, start), (min(99, 45 / vdur * 100), f)]
                # vibrato after 180 ms on long notes
                if vdur > 350:
                    k = 180
                    s = 1
                    while k < vdur - 40:
                        pts.append((k / vdur * 100, f * (1 + 0.018 * s)))
                        s = -s
                        k += 1000 / 11.0
                pts.append((100, f * 0.985 if beats >= 2 else f))
                out.append(f"{p} {vdur:.0f} " + " ".join(f"{a:.0f} {b:.1f}" for a, b in pts))
            else:
                d = cdur[cons.index(p)] if p in cons else 60
                out.append(f"{p} {d} 50 {f:.1f}")
        used += dur_ms
        prev_f = f
    rest = 8 * BEAT * 1000 - used
    out.append(f"_ {max(10, rest):.0f}")
    return "_ 20\n" + "\n".join(out) + "\n"


def render_vocals():
    vox = np.zeros(N)
    for idx, (t0, line) in enumerate(section_lines()):
        pho = os.path.join(TMP, f"l{idx}.pho")
        wav = os.path.join(TMP, f"l{idx}.wav")
        with open(pho, "w") as fh:
            fh.write(sing_line(line))
        subprocess.run(["mbrola", "-e", "/usr/share/mbrola/ar1/ar1", pho, wav],
                       check=True, capture_output=True)
        sr, y = wavfile.read(wav)
        y = y.astype(float) / 32768
        if sr != SR:
            idxs = np.arange(0, len(y), sr / SR)
            y = np.interp(idxs, np.arange(len(y)), y)
        # syllables start on the beat; shift the 20 ms lead so the first one lands early
        s = int((t0 - 0.02) * SR)
        s = max(s, 0)
        vox[s:s + len(y)] += y[: N - s]
    # light doubling (slightly detuned copy, a few ms late) for a fuller singer
    d = int(0.012 * SR)
    dbl = np.zeros_like(vox)
    dbl[d:] = vox[:-d]
    vox = vox + 0.35 * dbl
    return vox / (np.abs(vox).max() + 1e-9)


# ---------------------------------------------------------------- instruments
def bp(x, lo, hi, order=2):
    b, a = butter(order, [lo / (SR / 2), hi / (SR / 2)], btype="band")
    return lfilter(b, a, x)


def lp(x, cut, order=2):
    b, a = butter(order, cut / (SR / 2))
    return lfilter(b, a, x)


def add(buf, t, sig, gain=1.0):
    s = int(t * SR)
    if s >= len(buf):
        return
    e = min(len(buf), s + len(sig))
    buf[s:e] += gain * sig[: e - s]


def dum(big=False):
    n = int((0.7 if big else 0.35) * SR)
    t = np.arange(n) / SR
    f0, f1 = (95, 55) if big else (150, 95)
    ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 25)) / SR
    env = np.exp(-t * (6 if big else 11))
    click = lp(rng.standard_normal(n), 900) * np.exp(-t * 90) * 0.4
    return (np.sin(ph) + 0.15 * np.sin(2 * ph)) * env + click


def tek(soft=False):
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    noise = bp(rng.standard_normal(n), 2500, 7000) * np.exp(-t * 60)
    ring = np.sin(2 * np.pi * 760 * t) * np.exp(-t * 70) * 0.5
    return (noise * 1.4 + ring) * (0.45 if soft else 1.0)


def riq(accent):
    n = int(0.18 * SR)
    t = np.arange(n) / SR
    jingle = bp(rng.standard_normal(n), 6000, 12000) * np.exp(-t * 22)
    jingle *= 1 + 0.5 * np.sin(2 * np.pi * 40 * t)
    return jingle * (1.0 if accent else 0.45)


def mizmar_note(f, dur, vib=True):
    """Nasal double-reed tone: bright harmonics shaped by two formants."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    vibr = 1 + (0.012 * np.sin(2 * np.pi * 6.2 * t) * np.clip((t - 0.12) * 6, 0, 1) if vib else 0)
    ph = 2 * np.pi * np.cumsum(f * vibr) / SR
    y = np.zeros(n)
    for k in range(1, 22):
        fk = f * k
        if fk > 11000:
            break
        w = k ** -0.55 * (1 + 2.2 * np.exp(-((fk - 1300) / 500) ** 2)
                          + 1.4 * np.exp(-((fk - 2900) / 700) ** 2))
        y += w * np.sin(k * ph + 0.3 * k)
    breath = bp(rng.standard_normal(n), 1500, 5000) * 0.04
    att = np.clip(t / 0.025, 0, 1)
    rel = np.clip((dur - t) / 0.04, 0, 1)
    return (y / 8 + breath) * att * rel


def pluck(f, dur):
    """Karplus-Strong string (oud-like bass)."""
    n = int(dur * SR)
    p = int(SR / f)
    buf = rng.uniform(-1, 1, p)
    out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * 0.996
    return lp(out, 2500)


# Instrumental mizmar phrases: (degree, beats), in the mizmar's octave (+1)
INTRO_MEL = [(4, .5), (5, .5), (4, .5), (3, .5), (2, 1), (3, .5), (4, .5),
             (5, .25), (6, .25), (5, .5), (4, .5), (3, .5), (2, .5), (1, .5), (2, .5),
             (3, .5), (4, .5), (3, .5), (2, .5), (1, 1), (2, .5), (1, .5),
             (0, .5), (1, .5), (2, .5), (1, .5), (0, 2)]
INTER_MEL = [(7, .5), (6, .5), (5, .5), (4, .5), (5, .5), (4, .5), (3, .5), (2, .5),
             (3, .5), (2, .5), (1, .5), (2, .5), (0, 2)]
OUTRO_MEL = INTRO_MEL[:-1] + [(0, 6)]


def play_phrase(buf, t, mel, gain):
    for deg, beats in mel:
        d = beats * BEAT
        add(buf, t, mizmar_note(freq(deg, 1), d * 0.97), gain)
        t += d


def render_band():
    perc = np.zeros(N)
    miz = np.zeros(N)
    bass = np.zeros(N)
    E = BEAT / 2
    D_BIG, D_SMALL, TEK = dum(True), dum(False), tek()
    pk = {deg: pluck(freq(deg, -1), BEAT * 1.6) for deg in (-3, -1, 0, 3, 4)}

    t = 0.0
    for name, bars in SECTIONS:
        for b in range(bars):
            bt = t + b * BAR
            final = name == "outro" and b == bars - 1
            if final:
                add(perc, bt, D_BIG, 1.0)
                add(perc, bt, D_SMALL, 0.8)
                continue
            # Saidi:  DUM tek . DUM DUM . tek .
            add(perc, bt, D_BIG, 0.9)
            add(perc, bt, D_SMALL, 0.7)
            add(perc, bt + E, TEK, 0.6)
            add(perc, bt + 3 * E, D_SMALL, 0.75)
            add(perc, bt + 4 * E, D_SMALL, 0.75)
            add(perc, bt + 4 * E, D_BIG, 0.55)
            add(perc, bt + 6 * E, TEK, 0.6)
            for s in (2, 5, 7):
                add(perc, bt + s * E, tek(True), 0.5)
            if b % 2 == 1:  # little fill on the last eighth
                add(perc, bt + 7.5 * E, tek(True), 0.4)
            for s in range(8):
                add(perc, bt + s * E, riq(s % 2 == 0), 0.22)
            # oud-like bass: tonic, fifth, fourth pattern
            for i, deg in enumerate((0, -3, 0, 4 if b % 2 else 3)):
                add(bass, bt + i * BEAT, pk[deg], 0.5 if i == 0 else 0.35)
        if name == "intro":
            play_phrase(miz, t, INTRO_MEL * (bars // 4), 0.55)
        elif name == "inter":
            play_phrase(miz, t, INTER_MEL, 0.55)
        elif name == "outro":
            play_phrase(miz, t, OUTRO_MEL, 0.55)
        t += bars * BAR

    # mizmar follows the singer an octave up, quietly (heterophony), and answers at line ends
    # (no mizmar doubling under the singer: it masked the voice)
    # drone (D + A), very soft
    tt = np.arange(N) / SR
    drone = (np.sin(2 * np.pi * freq(0, -1) * tt) + 0.5 * np.sin(2 * np.pi * freq(4, -1) * tt)
             + 0.3 * np.sin(2 * np.pi * freq(0) * tt))
    drone = lp(drone, 600) * 0.08 * np.clip(tt / 3, 0, 1)
    return perc, miz, bass, drone


def reverb(x, wet=0.25):
    out = x.copy()
    for delay, g in ((0.029, .5), (0.037, .45), (0.041, .4), (0.053, .35), (0.071, .3),
                     (0.089, .25), (0.113, .2), (0.157, .15)):
        d = int(delay * SR)
        y = np.zeros_like(x)
        y[d:] = x[:-d]
        for _ in range(3):
            y2 = np.zeros_like(y)
            y2[d:] = y[:-d]
            y = y + 0.4 * y2
        out += wet * g * lp(y, 4000, 1) / 3
    return out


def norm(x):
    return x / (np.abs(x).max() + 1e-9)


def main():
    print("singing...")
    vox = render_vocals()
    print("playing band...")
    perc, miz, bass, drone = render_band()
    vox = bp(vox, 120, 7500)
    vox = vox + 0.8 * bp(vox, 1800, 4200)  # presence boost so the words cut through
    vox = reverb(norm(vox), 0.18)
    miz = reverb(miz, 0.3)
    # duck the band while the voice sings
    sung = np.zeros(N)
    for t0, _ in section_lines():
        sung[int(t0 * SR):int((t0 + 2 * BAR) * SR)] = 1
    k = int(0.15 * SR)
    duck = 1 - 0.45 * np.convolve(sung, np.ones(k) / k, mode="same")
    band = (0.42 * norm(perc) + 0.38 * norm(miz) + 0.3 * norm(bass) + drone) * duck
    mix = 1.6 * norm(vox) + band
    # fade in / out
    tt = np.arange(N) / SR
    mix *= np.clip(tt / 0.3, 0, 1) * np.clip((N / SR - tt) / 2.5, 0, 1)
    mix = np.tanh(1.3 * norm(mix)) / np.tanh(1.3) * 0.95
    stereo = np.stack([mix, mix], axis=1)
    wav = os.path.join(TMP, "mix.wav")
    wavfile.write(wav, SR, (stereo * 32767).astype(np.int16))
    mp3 = os.path.join(HERE, "basem_younes.mp3")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af", "loudnorm=I=-14:TP=-1",
                    "-ar", "44100", "-b:a", "192k",
                    "-metadata", "title=يا باسم يا ابن يونس", "-metadata", "genre=Egyptian Folk",
                    mp3], check=True)
    print("wrote", mp3)


if __name__ == "__main__":
    main()
