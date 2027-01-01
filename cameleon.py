"""Le cameleon et le BF : pose, regard, langue, saut, clin d'oeil. Tout est fonction du temps."""
import math
from pathlib import Path
import numpy as np
import skia as sk

A = Path(__file__).resolve().parent / "assets"
ORANGE, WHITE, TONGUE = sk.Color(249, 115, 22), sk.Color(242, 239, 247), sk.Color(255, 250, 246)
S = sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear)
load = lambda n: sk.Image.open(str(A / n))
CAM, CAM_POSE, BF, BF_POSE = map(load, ("cameleon.png", "cameleon_pose.png", "bf.png", "bf_pose.png"))

# reperes : pixels de cameleon.png ; le meme dessin est 1,365 fois plus grand dans le logo
EYE, FOOT, MOUTH, RATIO = (731, 390), (645, 939), (925, 535), 1.365
POSE_EYE = (1609.6, 553.7)
LH = 360                                          # hauteur du logo complet a l'ecran
G = LH / 2513; LX, LY = 540 - 1871 * G / 2, 1178
BFBOX = sk.Rect.MakeXYWH(LX + 1 * G, LY + (1301 - 138) * G, 1784 * G, 1350 * G)
HOME = (LX + (POSE_EYE[0] - 107) * G, LY + (POSE_EYE[1] - 138) * G); KHOME = G * RATIO
K0 = .41; PERCH = (325 + (EYE[0] - FOOT[0]) * K0, 872 + (EYE[1] - FOOT[1]) * K0)   # debout sur le 20 de 2026

T_IN, T_SHOT, T_HIT, T_PULL, T_GULP, T_JUMP, T_LAND = 7.9, 8.93, 9.0, 9.15, 9.42, 9.78, 10.45   # tir : 4 images
T_ZOOM, T_WINK = 12.85, 14.15

def sm(t, a, b):
    x = min(1, max(0, (t - a) / (b - a))); return x * x * (3 - 2 * x)

def spring(t, a, hz=4.5, damp=.32):
    """0 -> 1 avec depassement puis rebonds amortis (ressort)."""
    x = t - a
    if x <= 0: return 0.0
    w = 2 * math.pi * hz; d = w * math.sqrt(1 - damp * damp)
    return 1 - math.exp(-damp * w * x) * (math.cos(d * x) + damp * w / d * math.sin(d * x))

def ring(t, a, hz=6, decay=9):                    # secousse amortie apres un choc
    x = t - a; return math.exp(-decay * x) * math.sin(2 * math.pi * hz * x) if x > 0 else 0.0

def fly(t):
    u = (t - T_JUMP) / (T_LAND - T_JUMP)
    return (PERCH[0] + (HOME[0] - PERCH[0]) * (1 - (1 - u) ** 1.6), PERCH[1] + (HOME[1] - PERCH[1]) * (2.05 * u * u - 1.05 * u), u)

def pose(t):
    """oeil x, y, echelle, rotation, ecrasement vertical."""
    if t < T_JUMP:
        k = K0 * (.72 + .28 * spring(t, T_IN, 3.6, .42))
        crouch = .12 * sm(t, 8.52, 8.80) * (1 - sm(t, T_SHOT - .01, T_SHOT + .05))      # anticipation
        recoil = .09 * ring(t, T_SHOT, 5, 9)                                            # recul du tir
        gulp = .09 * ring(t, T_GULP + .05, 4.5, 8)
        ready = .17 * sm(t, 9.60, T_JUMP - .03)
        aim = sm(t, 8.50, 8.84) * (1 - sm(t, T_PULL + .12, 9.60))                       # il vise, museau vers le 6
        rot = 11 * aim - 4 * sm(t, 8.42, 8.52) * (1 - sm(t, 8.52, 8.66)) - 5 * ring(t, T_SHOT, 4, 8) - 4 * ring(t, T_GULP, 4.5, 8)
        return PERCH[0], PERCH[1], k, rot, 1 - crouch + recoil + gulp - ready + .008 * math.sin(t * 5)
    if t < T_LAND:                                # petit bond, puis il se laisse tomber
        x, y, u = fly(t); v = abs(fly(t + .01)[1] - y) / .01
        return x, y, K0 + (KHOME - K0) * sm(u, .05, .9), 24 * math.sin(math.pi * min(1, u * 1.02)) * (1 - .4 * u), 1 + .16 * min(1, v / 1800)
    a = t - T_LAND
    return HOME[0], HOME[1], KHOME, 0, 1 - .30 * math.exp(-a * 7) * math.cos(a * 23)

def jaw(t):
    """Ouverture de la machoire en degres : elle s'ouvre avant le tir, claque, puis mache."""
    if t < 8.5 or t > 10.2: return 0.0
    if t < T_GULP - .05: return 33 * min(1.1, spring(t, 8.55, 2.6, .6)) + 3 * ring(t, T_SHOT, 7, 10)
    shut = 33 * (1 - sm(t, T_GULP - .05, T_GULP + .02))
    chew = 8 * math.sin(math.pi * min(1, max(0, (t - 9.47) / .11))) + 5 * math.sin(math.pi * min(1, max(0, (t - 9.60) / .10)))
    return shut + chew

def gaze(t):
    """-1..1 en x, y ; (0,0) regarde la camera."""
    keys = [(0, .9, -.1), (8.3, .9, -.1), (8.45, .8, .75), (9.38, .8, .75), (9.5, 0, 0), (9.66, 0, 0), (9.76, .5, .9), (10.5, .5, .9),
            (10.75, 0, -1), (12.3, .3, -1), (12.7, 0, 0), (20, 0, 0)]
    for (a, x, y), (b, X, Y) in zip(keys, keys[1:]):
        if t <= b: p = sm(t, a, b); return x + (X - x) * p, y + (Y - y) * p
    return 0, 0

def lid(t):
    blink = lambda a, h: sm(t, a, a + .07) * (1 - sm(t, a + h, a + h + .09))
    return max(blink(8.38, .03), blink(T_GULP, .12), blink(T_LAND, .10), blink(11.6, .03), blink(T_WINK, .36))

def eye(c, g, k):
    """Oeil dessine : trois anneaux ; k=1 le ferme en un arc souriant."""
    p = sk.Paint(Color=ORANGE, AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=26 + 10 * k,
                 StrokeCap=sk.Paint.kRound_Cap, StrokeJoin=sk.Paint.kRound_Join)
    R = 102; xs = np.linspace(-1, 1, 49); arc = R * np.sqrt(np.maximum(0, 1 - xs * xs))
    bend = -.42 * R * (1 - xs * xs) + .18 * R     # paupiere fermee : arc vers le haut
    up, lo = -arc + (bend + arc) * k, arc + (bend - arc) * k
    path = sk.Path(); path.addPoly([sk.Point(float(x * R), float(y)) for x, y in zip(xs, up)] +
                                   [sk.Point(float(x * R), float(y)) for x, y in zip(xs[::-1], lo[::-1])], True)
    c.save(); c.translate(*EYE)
    if k < .97:
        c.save(); c.clipPath(path, doAntiAlias=True)
        q = sk.Paint(Color=ORANGE, AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=25)
        c.drawCircle(25 * g[0], 25 * g[1], 56, q)
        c.drawCircle(39 * g[0], 39 * g[1], 21.5, sk.Paint(Color=ORANGE, AntiAlias=True)); c.restore()
    c.drawPath(path, p); c.restore()

def matrix(t):
    x, y, k, rot, sq = pose(t); w = 1 / math.sqrt(max(.3, sq))
    fx, fy = FOOT
    if t >= T_LAND: fy = 939
    m = sk.Matrix(); m.setTranslate(x + (fx - EYE[0]) * k, y + (fy - EYE[1]) * k)
    m.preRotate(rot); m.preScale(k * w, k * sq); m.preTranslate(-fx, -fy)
    return m

HINGE = (657, 549)                                # charniere de la machoire
LINE = lambda w=42.5: sk.Paint(Color=ORANGE, AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=w,
                               StrokeCap=sk.Paint.kRound_Cap, StrokeJoin=sk.Paint.kRound_Join)

def on_jaw(d, deg):
    a = math.radians(deg); return HINGE[0] + d * math.cos(a), HINGE[1] + d * math.sin(a)

def throat(deg):
    x, y = on_jaw(118, deg); p = sk.Path(); p.moveTo(510, 697); p.cubicTo(640, 697, 742, 642 + (y - 549) * .5, x, y); return p

def _rig():                                       # le dessin sans la gorge ni le haut de la patte
    s = sk.Surface(1024, 1024); c = s.getCanvas(); c.clear(0); c.drawImage(CAM, 0, 0)
    q = LINE(54); q.setBlendMode(sk.BlendMode.kClear); c.save(); c.clipRect(sk.Rect.MakeLTRB(480, 571, 900, 1024)); c.drawPath(throat(0), q); c.restore()
    return s.makeImageSnapshot()
RIG = _rig()

def body(c, t):
    if t < T_IN: return
    if T_JUMP < t < T_LAND:                       # contour noir : il se detache du 2027 en tombant
        c.saveLayer(None, sk.Paint(ImageFilter=sk.ImageFilters.Dilate(9, 9), ColorFilter=sk.ColorFilters.Blend(0xFF050303, sk.BlendMode.kSrcIn)))
        figure(c, t); c.restore()
    figure(c, t)

def figure(c, t):
    c.save(); c.concat(matrix(t)); a = sm(t, T_IN, T_IN + .3)
    mix = sm(t, T_LAND - .03, T_LAND + .05)
    p = sk.Paint(AntiAlias=True)
    if mix < 1:
        o = jaw(t); q = LINE(); q.setAlphaf(a); p.setAlphaf(a)
        c.drawImage(RIG, 0, 0, S, p); c.drawPath(throat(o), q); c.drawLine(645.5, 690, 645.5, 800, q)
        if o > .2:                                # machoire du bas, legerement recourbee vers le haut
            j = sk.Path(); j.moveTo(*HINGE); m1, m2, e = on_jaw(95, o + 2), on_jaw(190, o + 2.5), on_jaw(262, o - 2)
            j.cubicTo(*m1, *m2, *e); c.drawPath(j, q)
    if mix > 0:
        p.setAlphaf(mix); c.save(); c.translate(*EYE); c.scale(1 / RATIO, 1 / RATIO); c.translate(-POSE_EYE[0], -POSE_EYE[1])
        c.drawImage(CAM_POSE, 0, 0, S, p); c.restore()
    if a > .5: eye(c, gaze(t), lid(t))
    c.restore()

def bf_big(t):                                    # grand au centre, puis a sa place
    return 1 - sm(t, 1.05, 1.75)

def bf_matrix(t):
    z = bf_big(t); s = 1 + 1.35 * z
    if t >= T_LAND: a = t - T_LAND; dy = 20 * math.exp(-a * 8) * math.sin(a * 24 + .35)
    else: dy = 0
    m = sk.Matrix(); m.setTranslate(540, BFBOX.centerY() + (900 - BFBOX.centerY()) * z + dy)
    m.preScale(s, s); m.preTranslate(-540, -BFBOX.centerY()); return m

def bf(c, t):
    a = sm(t, .55, 1.0)
    if a <= 0: return
    c.save(); c.concat(bf_matrix(t)); mix = sm(t, T_LAND - .03, T_LAND + .05)
    if mix < 1: c.drawImageRect(BF, BFBOX, S, sk.Paint(Alphaf=a, AntiAlias=True))
    if mix > 0: c.drawImageRect(BF_POSE, BFBOX, S, sk.Paint(Alphaf=mix, AntiAlias=True))
    c.restore()

PEEK = 112                                        # bout de langue visible avant le tir (px depuis la base)

def root(t):
    """Base de la langue, au fond de la bouche."""
    m = matrix(min(t, T_JUMP - .001)).mapXY(HINGE[0] + 62 * math.cos(math.radians(jaw(t) * .52)), HINGE[1] + 62 * math.sin(math.radians(jaw(t) * .52))); return np.array([m.x(), m.y()])

def reach(t, full):
    """Longueur : pointe qui sort lentement, tir balistique, tension, retour elastique."""
    if t < 8.70 or t > T_GULP: return 0.0
    if t < T_SHOT: return PEEK * sm(t, 8.70, 8.88) - 16 * sm(t, 8.87, T_SHOT)
    if t < T_HIT: x = (t - T_SHOT) / (T_HIT - T_SHOT); return PEEK - 16 + (full - PEEK + 16) * (1 - (1 - x) ** 1.35)
    if t < T_PULL: return full + 7 * ring(t, T_HIT, 9, 14)
    x = (t - T_PULL) / (T_GULP - T_PULL); return full * (1 - x ** 1.55)

def spine(t, target):
    a = root(t); d = np.array(target, float) - a; full = float(np.hypot(*d)); d /= full; n = np.array([-d[1], d[0]])
    L = reach(t, full); u = np.linspace(0, 1, 60)
    m = matrix(min(t, T_JUMP - .001)); o = jaw(min(t, T_GULP - .06)) * .52; p1 = m.mapXY(*on_jaw(62, o)); p2 = m.mapXY(*on_jaw(250, o))
    ax = np.array([p2.x() - p1.x(), p2.y() - p1.y()]); ax /= np.hypot(*ax)     # axe de la bouche
    off = float(ax @ n) * 95 * (1 - np.exp(-u * L / 95)) * (1 - u * min(1, L / full))
    wave = 15 * ring(t, T_HIT, 8, 9) * np.sin(np.pi * u) + 6 * ring(t, T_HIT, 15, 12) * np.sin(2 * np.pi * u)    # corde qui vibre
    slack = 20 * np.sin(np.pi * u) * sm(t, T_PULL, T_PULL + .1) * (1 - sm(t, T_PULL + .15, T_GULP))              # mou au retour
    return a + (u * L)[:, None] * d + (wave + slack + off)[:, None] * n, L, full, d, n

def tip(t, target): return tuple(spine(t, target)[0][-1])

def tongue(c, t, target):
    """Langue de cameleon : tige elastique qui s'affine en s'allongeant, bout charnu en ventouse."""
    q, L, full, d, n = spine(t, target)
    if L < 4: return
    stem = 9.5 - 2.8 * min(1, L / full)
    seg = np.hypot(*np.diff(q, axis=0).T); dense = np.linspace(0, 1, 140); cum = np.r_[0, np.cumsum(seg)]; L = cum[-1]
    q = np.c_[np.interp(dense * L, cum, q[:, 0]), np.interp(dense * L, cum, q[:, 1])]; s = dense * L
    tan = np.gradient(q, axis=0); tan /= np.maximum(1e-6, np.hypot(*tan.T))[:, None]; nn = np.c_[-tan[:, 1], tan[:, 0]]
    hit = math.exp(-max(0, t - T_HIT) * 9) if t >= T_HIT else 0        # le bout s'ecrase, puis reste colle
    fast = sm(t, T_SHOT, T_SHOT + .02) * (1 - sm(t, T_HIT - .015, T_HIT))
    club = min(L * .75, 58 * (1 + .35 * fast) * (1 - .30 * hit)); rad = 18 * (1 - .18 * fast) * (1 + .40 * hit)
    x = np.clip((s - (L - club)) / max(club, 1), 0, 1)
    bulb = np.sin(np.pi * np.clip(x, 0, 1) ** 1.25 * .5) ** 1.6 * np.sqrt(np.maximum(0, 1 - np.clip((x - .62) / .38, 0, 1) ** 2.6))
    w = np.maximum(stem * np.sqrt(np.maximum(0, 1 - np.clip((x - .8) / .2, 0, 1) ** 2)), stem + (rad - stem) * bulb) if L > 1 else s
    w = np.where(x > .62, rad * np.sqrt(np.maximum(0, 1 - np.clip((x - .62) / .38, 0, 1) ** 2.6)), w) + 2.5 * np.exp(-s / 30)
    pts = np.r_[q + nn * w[:, None], (q - nn * w[:, None])[::-1]]
    path = sk.Path(); path.addPoly([sk.Point(float(a), float(b)) for a, b in pts], True)
    c.drawPath(path, sk.Paint(Color=TONGUE, AntiAlias=True))

def camera(c, t):
    p = sm(t, T_ZOOM, 14.0)
    if p <= 0: return
    z = math.exp(math.log(8.2) * p); cx, cy = HOME
    push = 1 + .03 * sm(t, 14.0, 15.0)
    c.translate(cx + (560 - cx) * p, cy + (900 - cy) * p); c.scale(z * push, z * push); c.translate(-cx, -cy)
