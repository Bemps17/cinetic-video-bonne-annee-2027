"""Merci 2026 -> Bonne annee 2027. 15 s, 1080x1920, 60 i/s.

Chaque image est une fonction du temps : draw(canvas, t).
  python film.py storyboard      planche d'images fixes
  python film.py still 7.0       une image
  python film.py render          film muet out/video.mp4
"""
import math, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
import numpy as np
import skia as sk

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / ".agents/skills/cinetic-studio/scripts"))
from lettering import shape            # outils de lettrage de Cinetic
from kinetic import roll
import fx
import cameleon as cam

W, H, FPS, DUR = 1080, 1920, 60, 15.0
FONT = str(ROOT / "fonts/InterDisplay-Medium.otf")
ORANGE, WHITE = (249/255, 115/255, 22/255), (1.0, .985, .97)   # orange #F97316
GLOW = (1.0, .33, .035)     # orange plus rouge : additionne a lui-meme, il redonne #F97316 au lieu de jaunir
PALETTE = [GLOW, (1, .93, .86), (1, .45, .09), (1, .16, .03), GLOW]   # orange, blanc, ambre, braise

def sm(t, a, b):
    x = np.clip((t - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)

def col(c, a=1.0):
    return sk.Color4f(c[0], c[1], c[2], float(min(1, max(0, a))))

def text(s, size, y, tracking=0.0, tnum=False):
    return shape(FONT, s, tracking=tracking, features={"tnum": True} if tnum else None
                 ).place(size, W / 2, y, align=.5)

MERCI, BONNE = text("Merci", 210, 800, -.015), text("Bonne année", 158, 800, -.015)
Y26, Y27 = text("2026", 330, 1110, -.02, True), text("2027", 330, 1110, -.02, True)
COUNT = {n: text(str(n), 210, 655, 0, True) for n in (3, 2, 1)}
RING = (W / 2, 580, 175)
FIXED, SIX, SEVEN = Y26.select("202"), Y26.select("6"), Y27.select("7")

def samples(ink, n, seed):
    s = sk.Surface(W, H); c = s.getCanvas(); c.clear(0)
    c.drawPath(ink.path, sk.Paint(Color=0xFFFFFFFF, AntiAlias=True))
    return fx.ink_points(s.toarray()[..., 3].astype(np.float32) / 255, n, seed=seed)

def image_points(draw_it, n, seed):
    s = sk.Surface(W, H); c = s.getCanvas(); c.clear(0); draw_it(c)
    return fx.ink_points(s.toarray()[..., 3].astype(np.float32) / 255, n, seed=seed)

@lru_cache(1)
def world():
    r = np.random.default_rng(2027)
    n1, n2 = 900, 1100
    w = {"merci": samples(MERCI, n1, 1), "year": samples(Y26, n2, 2), "bonne": samples(BONNE, 1100, 3), "bf": image_points(lambda c: cam.bf(c, 1.04), 1100, 4),
         "cam": image_points(lambda c: cam.body(c, 8.449), n1, 5)}
    for k, n in (("merci", n1), ("year", n2), ("bonne", 1100), ("bf", 1100)):
        w[k + "0"] = np.c_[r.uniform(-60, W + 60, n), r.uniform(150, 1750, n)]
        w[k + "p"] = r.uniform(0, 2 * np.pi, n); w[k + "s"] = r.uniform(.7, 2.3, n)
        w[k + "r"] = r.uniform(0, 1, n)
    w["amb"] = np.c_[r.uniform(0, W, 620), r.uniform(0, H, 620), r.uniform(.7, 3.6, 620), r.uniform(0, 6.28, 620)]
    # depart, x, y, puissance, couleur, graine ; la premiere gerbe part du coup de langue
    shots = [(9.00, 850, 960, 900, 0), (9.62, 930, 330, 800, 2), (10.45, 300, 380, 850, 1),
             (10.85, 720, 300, 950, 0), (11.25, 170, 1500, 620, 3), (11.55, 905, 1510, 640, 2),
             (11.95, 290, 320, 850, 4), (12.25, 800, 420, 850, 3)]
    w["shots"] = []
    for i, (t0, x, y, v, c) in enumerate(shots):
        q = np.random.default_rng(100 + i); n = 230 if v > 900 else 160
        z = q.uniform(-1, 1, n); a = q.uniform(0, 2 * np.pi, n); k = np.sqrt(1 - z * z)
        sp = v * q.uniform(.82, 1.05, n)
        w["shots"].append((t0, x, y, np.c_[np.cos(a) * k * sp, np.sin(a) * k * sp], PALETTE[c],
                           q.uniform(1.25, 2.1, n), q.uniform(0, 6.28, n)))
    return w

def dots(c, p, size, a, color):
    """Points lumineux, groupes par taille et opacite."""
    a = np.broadcast_to(a, len(p)); qa = np.clip((a * 8).astype(int), 0, 8); qs = np.round(size * 2).astype(int)
    for key in np.unique(qa * 100 + qs):
        ia, s = divmod(int(key), 100)
        if not ia: continue
        m = (qa == ia) & (qs == s)
        c.drawPoints(sk.Canvas.kPoints_PointMode, [sk.Point(float(x), float(y)) for x, y in p[m]],
            sk.Paint(Color4f=col(color, ia / 8), StrokeWidth=max(1., s) * 1.5, StrokeCap=sk.Paint.kRound_Cap,
                     AntiAlias=True, BlendMode=sk.BlendMode.kPlus))

def gather(w, k, t, a, b):
    """La poussiere quitte sa derive et se pose sur les lettres, de gauche a droite."""
    tgt, src = w[k], w[k + "0"]
    d = (tgt[:, 0] - 120) / 840 * .45 + w[k + "r"] * .25
    p = sm(t, a + d, b + d)[:, None]
    drift = np.c_[np.sin(t * .9 + w[k + "p"]) * 26, np.cos(t * .7 + w[k + "p"]) * 20 - t * 8]
    q = src + drift
    swirl = np.sin(p * np.pi) * np.c_[-(tgt - q)[:, 1], (tgt - q)[:, 0]] * .22
    return q + (tgt - q) * p + swirl, p[:, 0]

def lights(c, t):
    w = world()
    A = w["amb"]
    y = (A[:, 1] + t * (9 + 7 * A[:, 2])) % H
    x = A[:, 0] + np.sin(t * .5 + A[:, 3]) * 18
    dots(c, np.c_[x, y], A[:, 2], (.42 + .34 * np.sin(t * 2 + A[:, 3])) * (1 - .45 * sm(t, 4.6, 5.4)), GLOW)
    if t < 1.3:                                   # 0-1 s : la poussiere dessine le BF
        p, u = gather(w, "bf", t, -.45, .5)
        dots(c, p, w["bfs"], .8 * (1 - sm(t, .85, 1.25)) * (.55 + .45 * u), GLOW)
    if t < 3.6:                                   # puis ecrit Merci 2026
        for k, a in (("merci", .95), ("year", 1.2)):
            p, u = gather(w, k, t, a, a + 1.05)
            dots(c, p, w[k + "s"], .8 * (1 - sm(t, 2.9, 3.5)) * (.35 + .65 * u), GLOW)
    if 4.45 < t < 8.5:                            # Merci redevient poussiere puis cadran
        n = len(w["merci"]); ang = np.arange(n) / n * 2 * np.pi - np.pi / 2
        order = np.argsort(w["merci"][:, 0]); src = w["merci"][order]
        jit = (w["mercir"] - .5) * 16
        ring = np.c_[RING[0] + np.cos(ang) * (RING[2] + jit), RING[1] + np.sin(ang) * (RING[2] + jit)]
        p = sm(t, 4.5 + w["mercir"] * .12, 4.95 + w["mercir"] * .12)[:, None]
        pos = src + (ring - src) * p
        left = 1 - ((t - 5) % 1) if 5 <= t < 8 else (1. if t < 5 else 0.)
        on = np.where(np.arange(n) / n <= left, .85, .10)
        if t >= 7.85:                             # le cadran devient le cameleon
            f = sm(t, 7.85 + w["mercir"] * .1, 8.2 + w["mercir"] * .1)[:, None]
            pos = pos + (w["cam"] - pos) * f; on = .8 * (1 - sm(t, 8.25, 8.5)) * np.ones(n)
        dots(c, pos, w["mercis"], on * sm(t, 4.45, 4.65), GLOW)
    if 9.85 < t < 11.6:                           # la poussiere ecrit Bonne annee
        u = sm(t, 9.85 + w["bonner"] * .25, 10.5 + w["bonner"] * .25)[:, None]
        pos = np.array([540, 1000]) + (w["bonne"] - [540, 1000]) * u
        dots(c, pos, w["bonnes"], .8 * sm(u[:, 0], .2, .5) * (1 - sm(t, 10.95, 11.5)), GLOW)
    for t0, x, y, v, color, life, ph in w["shots"]:
        if t0 > 9.1 and t0 - .6 < t < t0:         # fusee montante
            for j in range(14):
                u = (t - j * .012 - (t0 - .6)) / .6
                if u > 0:
                    yy = H + 40 + (y - H - 40) * (1 - (1 - u) ** 2)
                    c.drawCircle(x + math.sin(u * 9) * 5, yy, 4.2 - j * .25,
                        sk.Paint(Color4f=col(WHITE, .8 * (1 - j / 14)), AntiAlias=True, BlendMode=sk.BlendMode.kPlus))
        age = t - t0
        if 0 <= age < 2.2:
            def at(s):
                s = np.maximum(s, 0); e = (1 - np.exp(-2.1 * s)) / 2.1
                return np.c_[x + v[:, 0] * e, y + v[:, 1] * e + 62 * s * s]
            fade = np.clip(1 - age / life, 0, 1) ** 1.1
            fade = fade * np.where(age > .9, .65 + .35 * np.sin(age * 38 + ph), 1)
            for lag, g, wd in ((.20, .28, 2.2), (.10, .55, 3.0), (.045, 1., 4.0)):
                p0, p1 = at(np.full(len(v), age - lag)), at(np.full(len(v), age))
                q = np.clip((fade * g * 6).round().astype(int), 0, 6)
                for lv in range(1, 7):
                    m = q == lv
                    if m.any():
                        pts = np.stack([p0[m], p1[m]], 1).reshape(-1, 2)
                        mix = tuple(ch + (1 - ch) * max(0, 1 - age * 3) for ch in color)
                        c.drawPoints(sk.Canvas.kLines_PointMode, [sk.Point(float(a), float(b)) for a, b in pts],
                            sk.Paint(Color4f=col(mix, lv / 6), StrokeWidth=wd, StrokeCap=sk.Paint.kRound_Cap,
                                     AntiAlias=True, BlendMode=sk.BlendMode.kPlus))

def ink(c, item, a, reveal=1.0, color=WHITE):
    """Lettre nette ; reveal la decouvre de gauche a droite avec un bord doux."""
    if a <= 0 or reveal <= 0: return
    p = sk.Paint(Color4f=col(color, a), AntiAlias=True)
    if reveal < 1:
        l, _, r, _ = item.ink; e = l - 140 + (r - l + 280) * reveal
        p.setShader(sk.GradientShader.MakeLinear([sk.Point(e - 140, 0), sk.Point(e, 0)],
            [col(color, a).toColor(), col(color, 0).toColor()]))
    c.drawPath(item.path, p)

TARGET = (SIX.ink[0] + 34, SIX.anchor()[1] - 42)

def stuck(t):                                     # la langue reste collee au 6 pendant qu'il vibre
    b = cam.ring(t, cam.T_HIT, 7, 11) if t < cam.T_PULL else 0
    return TARGET[0] + 15 * b, TARGET[1] + 6 * b          # la ou la langue touche le 6

def words(c, t):
    cam.bf(c, t)
    ink(c, MERCI, 1 - sm(t, 4.45, 4.75), sm(t, 1.75, 2.85))
    ink(c, FIXED, 1, sm(t, 2.0, 2.9), ORANGE)
    if t < cam.T_PULL:                            # le 6 encaisse le choc, puis part avec la langue
        b = cam.ring(t, cam.T_HIT, 7, 11); x, y = SIX.anchor()
        c.save(); c.translate(x + 15 * b, y + 6 * b); c.rotate(5 * b); c.scale(1 - .12 * b, 1 + .10 * b); c.translate(-x, -y)
        ink(c, SIX, 1, sm(t, 2.5, 3.1), ORANGE); c.restore()
    else:
        cool = float(sm(t, 9.45, 10.15)); k = .4 + .6 * cam.spring(t, cam.T_PULL + .02, 4.2, .34); x, y = SEVEN.anchor()
        c.save(); c.translate(x, y); c.scale(k, k); c.translate(-x, -y)
        ink(c, SEVEN, sm(t, cam.T_PULL + .01, cam.T_PULL + .07), 1, tuple(a + (b - a) * cool for a, b in zip(WHITE, ORANGE))); c.restore()
    for n, t0 in ((3, 5), (2, 6), (1, 7)):
        if t0 <= t < t0 + 1:
            u = t - t0; s = 1 + .16 * math.exp(-u * 11); item = COUNT[n]; x, y = item.anchor()
            c.save(); c.translate(W / 2, RING[1]); c.scale(s, s); c.translate(-x, -y)
            ink(c, item, 1 - sm(u, .84, .94)); c.restore()
    ink(c, BONNE, 1, sm(t, 10.25, 11.05))
    if cam.T_PULL <= t < cam.T_GULP:              # le 6, colle a la ventouse, file vers la bouche
        x, y = SIX.anchor(); X, Y = cam.tip(t, TARGET); u = (t - cam.T_PULL) / (cam.T_GULP - cam.T_PULL); k = 1 - .9 * u ** 1.1
        c.save(); c.translate(X, Y); c.rotate(-34 * math.sin(math.pi * min(1, u * 1.15)) ); c.scale(k * (1 + .18 * u), k * (1 - .12 * u)); c.translate(-TARGET[0], -TARGET[1])
        ink(c, SIX, 1, 1, ORANGE); c.restore()
    cam.tongue(c, t, stuck(t))
    cam.body(c, t)

@lru_cache(4)
def small(s): return sk.Surface(W // 4, H // 4)

def draw(c, t):
    c.drawPaint(sk.Paint(Dither=True, Shader=sk.GradientShader.MakeLinear(
        [sk.Point(0, 0), sk.Point(0, H)], [0xFF030202, 0xFF070504, 0xFF0D0805], [0, .62, 1])))
    flash = sum(math.exp(-(t - s[0]) * 7) * s[3].__abs__().max() / 1200 for s in world()["shots"] if t >= s[0])
    if flash > .01:
        c.drawPaint(sk.Paint(Dither=True, BlendMode=sk.BlendMode.kPlus, Shader=sk.GradientShader.MakeRadial(
            sk.Point(540, 800), 1300, [col((.42, .17, .04), min(.5, flash * .42)).toColor(), 0])))
    s = small(0); q = s.getCanvas(); q.clear(0)   # halo : lumieres floutees a 1/4 de taille
    q.save(); q.scale(.25, .25); lights(q, t)
    glow = .45 + .35 * math.exp(-max(0, t - 9) * 3) * (t > 9)
    glow *= 1 - sm(t, 12.85, 13.3)
    if t > 2.6: ink(q, FIXED, glow * sm(t, 2.6, 3.4), 1, ORANGE); ink(q, SEVEN if t > 9.05 else SIX, glow * sm(t, 2.6, 3.4) * (1 - sm(t, 8.95, 9.05) + sm(t, 9.2, 9.5)), 1, ORANGE)
    q.restore()
    lights(c, t)
    for sig, a in ((9, .75), (30, .6)):
        p = sk.Paint(BlendMode=sk.BlendMode.kPlus, Alphaf=a, ImageFilter=sk.ImageFilters.Blur(sig, sig))
        c.drawImageRect(s.makeImageSnapshot(), sk.Rect.MakeWH(W, H), sk.SamplingOptions(sk.FilterMode.kLinear), p)
    if t > 9:                                     # zone calme sous le texte
        a = .62 * float(sm(t, 9.9, 10.6))
        c.drawRect(sk.Rect.MakeLTRB(0, 540, W, 1600), sk.Paint(Dither=True, Shader=sk.GradientShader.MakeLinear(
            [sk.Point(0, 540), sk.Point(0, 1600)], [0x00050303, col((.018, .013, .010), a).toColor(),
             col((.018, .013, .010), a).toColor(), 0x00050303], [0, .22, .8, 1])))
    c.save(); cam.camera(c, t); words(c, t); c.restore()

def shot(t, z):
    s = sk.Surface(W // z, H // z); c = s.getCanvas(); c.scale(1 / z, 1 / z); draw(c, t)
    return s.toarray(colorType=sk.kRGBA_8888_ColorType)[..., :3]

FAST = [(cam.T_SHOT - .02, cam.T_HIT + .03, 9), (cam.T_PULL, cam.T_GULP + .03, 5), (cam.T_JUMP + .1, cam.T_LAND + .06, 5)]

def image(t, z=1, blur=True):
    n = next((n for a, b, n in FAST if a <= t <= b), 1) if blur else 1
    if n == 1: return shot(t, z)
    ts = t + (np.arange(n) + .5) / n / FPS / 2 - 1 / FPS / 4
    return (sum(shot(float(u), z).astype(np.uint16) for u in ts) / n + .5).astype(np.uint8)

BOARD = [(.95, "0,9 s", "La poussière dessine", "le BF"), (3.6, "3,6 s", "« Merci 2026 »", "s'écrit au-dessus"),
         (5.3, "5,3 s", "Compte à rebours", "3, 2, 1"), (8.34, "8,3 s", "Le cadran devient", "le caméléon"),
         (8.9, "8,9 s", "Il ouvre la bouche,", "la langue pointe"), (9.03, "9,0 s", "Tir en 4 images :", "elle colle au 6"),
         (9.28, "9,3 s", "Il avale le 6 :", "le 7 est dessous"), (10.12, "10,1 s", "Il saute et se", "laisse tomber"),
         (11.9, "11,9 s", "Posé sur le BF,", "feux d'artifice"), (13.5, "13,5 s", "Zoom sur", "sa tête"),
         (14.1, "14,1 s", "Il regarde", "la caméra"), (14.4, "14,4 s", "Clin d'œil,", "fin à 15 s")]

def storyboard(out):
    w, h, g, cap = 400, 711, 32, 150
    S = sk.Surface(g + 6 * (w + g), g + 2 * (h + cap)); c = S.getCanvas(); c.clear(0xFF1A1816)
    face = sk.Typeface.MakeFromFile(FONT)
    for i, (t, tc, a, b) in enumerate(BOARD):
        x, y = g + i % 6 * (w + g), g + i // 6 * (h + cap)
        arr = np.ascontiguousarray(np.dstack([image(t), np.full((H, W), 255, np.uint8)]))
        c.drawImageRect(sk.Image.fromarray(arr, colorType=sk.kRGBA_8888_ColorType), sk.Rect.MakeXYWH(x, y, w, h),
                        sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear))
        for s, dy, size, k in ((tc, 36, 27, 0xFFF97316), (a, 72, 27, 0xFFF4F1E8), (b, 106, 27, 0xFFF4F1E8)):
            c.drawString(s, x, y + h + dy, sk.Font(face, size), sk.Paint(Color=k, AntiAlias=True))
    S.makeImageSnapshot().save(str(out), sk.kPNG)

def segment(job):
    a, b, out = job
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "faster",
        "-crf", "16", "-threads", "1", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(out)],
        stdin=subprocess.PIPE)
    for f in range(a, b): p.stdin.write(image((f + .5) / FPS).tobytes())
    p.stdin.close(); assert p.wait() == 0
    return out

def render(out):
    n = int(DUR * FPS); cuts = np.linspace(0, n, 13).astype(int)
    jobs = [(int(a), int(b), ROOT / f"out/part{i:02}.mp4") for i, (a, b) in enumerate(zip(cuts, cuts[1:]))]
    with ProcessPoolExecutor(4) as ex: parts = list(ex.map(segment, jobs))
    lst = ROOT / "out/parts.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
    for p in parts + [lst]: p.unlink()

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "storyboard"
    if cmd == "storyboard": storyboard(ROOT / "docs/storyboard.png")
    elif cmd == "still": sk.Image.fromarray(np.ascontiguousarray(np.dstack([image(float(sys.argv[2])), np.full((H, W), 255, np.uint8)])), colorType=sk.kRGBA_8888_ColorType).save(str(ROOT / "out/still.png"), sk.kPNG)
    elif cmd == "render": render(ROOT / "out/video.mp4")
    elif cmd in ("final", "son"):                 # final : image + son ; son : refait le son sans recalculer l'image
        import bande_son; bande_son.build(ROOT / "out/son.wav")
        if cmd == "final": render(ROOT / "out/video.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ROOT / "out/video.mp4", "-i", ROOT / "out/son.wav", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "256k", "-t", str(DUR), "-movflags", "+faststart", ROOT / "bonne-annee-2027.mp4"], check=True)
