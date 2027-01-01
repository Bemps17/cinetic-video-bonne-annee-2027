"""Toute l'animation 3D : geom(t) donne les points de chaque forme a l'instant t. Rien n'est rigide.
Monde : x a droite, y vers le fond, z en haut. Le 2026 est en y=0, le BF devant en y=YB."""
import math
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
import squelette as sq

ROOT = Path(__file__).resolve().parents[1]; F = np.load(ROOT / "out/formes.npz"); PI = math.pi
T_IN, T_ON, T_OPEN, T_SHOT, T_HIT, T_POP, T_GULP, T_JUMP, T_LAND = 7.80, 8.05, 8.28, 8.50, 9.00, 9.16, 9.42, 9.88, 10.45
T_ZOOM, T_WINK = 12.85, 14.15
K, KB, YB, HB = .0045, 1.2 / 989, -9.5, 1.2                      # echelle du cameleon : sur le 2026, sur le BF
AX = [float(F[f"an{i}_x"]) for i in range(4)]; TOP = 3.24
HIDE = np.array([0, 60., -40.])

T_FIN, T_KO, T_SEPT, T_TOP, DUREE = 14.75, 15.75, 16.52, 17.35, 22.0          # fin 2028 : la boule arrive, renverse le BF, chasse le 7, le cameleon retombe dessus
RB, KT, XB = 1.80, .0021, 4.32                                             # rayon de la boule, echelle du cameleon perche dessus

def sm(t, a, b): x = min(1, max(0, (t - a) / (b - a))); return x * x * (3 - 2 * x)
def sma(x, a, b): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def spring(t, a, hz=4, d=6): x = t - a; return 0. if x <= 0 else 1 - math.exp(-d * x) * math.cos(2 * PI * hz * x)
def wob(t, a, hz=4, d=6): x = t - a; return 0. if x <= 0 else math.exp(-d * x) * math.sin(2 * PI * hz * x)
def hit(t, a, hz=3.4, d=6): x = t - a; return 0. if x <= 0 else min(1, x / .035) * math.exp(-d * x) * math.cos(2 * PI * hz * x)   # ecrasement puis rebonds

def rubber(v, s=0, lean=0, twist=0, bend=0, h=TOP):
    """Caoutchouc : s ecrase (volume garde), lean penche, twist tord, bend courbe. Le pied reste pose."""
    s = min(.62, max(-.6, s)); u = np.clip(v[:, 2] / h, -.05, 1.2); q = 1 / math.sqrt(1 - s)
    belly = 1 + .30 * s * np.sin(PI * np.clip(u, 0, 1))           # le ventre gonfle quand ca s'ecrase
    a = twist * u; x, y = v[:, 0] * q * belly, v[:, 1] * q
    o = np.c_[x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a), v[:, 2] * (1 - s)]
    o[:, 0] += lean * u * u * h + bend * np.sin(PI * u); return o

# ---------- langue ----------
def reach(t):
    """Depart eclair, temps presque fige (la camera tourne), puis impact a 9,00 s et retour elastique."""
    k = [(T_SHOT - .10, 0), (T_SHOT - .02, .035), (T_SHOT, .03), (T_SHOT + .05, .50), (T_SHOT + .10, .60), (8.90, .74), (8.95, .80), (T_HIT, 1), (T_POP, 1.0), (T_POP + .05, .93), (T_GULP - .04, .05), (T_GULP, 0)]
    if t <= k[0][0] or t >= k[-1][0]: return 0.
    for (a, x), (b, y) in zip(k, k[1:]):
        if t <= b: return x + (y - x) * (t - a) / (b - a)

ANCH = np.array([AX[3] - .62, -.38, 2.72])                        # ou la langue colle sur le 6

def mouth(t): p, _ = cham_pts(t, np.array([[690, 562.]]), np.zeros(1), head=True); return p[0]

def tongue(t, n=70):
    r = reach(t)
    if r < .004: return np.repeat(HIDE[None], n, 0), np.zeros(n)
    a = mouth(t); d = ANCH - a; L = np.linalg.norm(d); u = 1 - (1 - np.linspace(0, 1, n)) ** 1.7; r_ = r * (1 + .015 * wob(t, T_HIT, 9, 12))
    p = a + d * (u * r_)[:, None]; slow = sm(t, 8.54, 8.62) * (1 - sm(t, 8.93, 8.99))
    up = .10 * np.sin(PI * u) * r + slow * .075 * np.sin(2 * PI * (2.1 * u - 1.6 * t)) * np.sin(PI * u) ** .7     # une onde parcourt la langue
    up += (.16 * wob(t, T_HIT, 8, 9) * np.sin(PI * u) + .07 * wob(t, T_HIT, 15, 11) * np.sin(2 * PI * u)) - .28 * np.sin(PI * u) * sm(t, T_POP, T_POP + .1) * (1 - sm(t, T_POP + .16, T_GULP))
    p[:, 2] += up; p[:, 1] += slow * .06 * np.cos(2 * PI * (1.7 * u - 1.3 * t)) * np.sin(PI * u)
    s = u * r_ * L; tot = s[-1]; f = hit(t, T_HIT, 5, 9) if t >= T_HIT else 0; club = min(tot * .8, .74)
    x = np.clip((s - tot + club) / club, 0, 1); stem = .078 - .030 * min(1, r)
    bulb = np.sin(PI * np.minimum(1, x ** 1.3 * .62)) ** 2; rad = .235 * (1 + .55 * f) * min(1, tot / .5)
    w = (stem + (rad - stem) * bulb) * np.sqrt(np.maximum(0, 1 - np.clip((x - .80) / .20, 0, 1) ** 2.4)) + .03 * np.exp(-s / .12)
    return p, np.maximum(w, 1e-4)

def tip(t): return mouth(t) + (ANCH - mouth(t)) * max(reach(t), 0)

# ---------- cameleon ----------
LAG_HEAD, LAG_TAIL = .034, .058                                  # secondes de retard : environ 1 et 2 images
def lerpk(t, keys):
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b: return x + (y - x) * sm(t, a, b)
    return keys[-1][1]

def air2(t): return min(1, max(0, (t - T_KO) / (T_TOP - T_KO)))
def air(t): return min(1, max(0, (t - T_JUMP) / (T_LAND - T_JUMP)))

def pose(t):
    o = lerpk(t, [(T_OPEN, 0), (T_SHOT - .04, 34), (T_SHOT + .05, 41), (8.95, 37), (T_HIT, 42), (T_GULP - .05, 38), (T_GULP + .01, 0), (9.50, 0), (9.56, 9), (9.63, 0), (9.69, 6), (9.76, 0)])
    s = .42 * hit(t, T_ON, 3.2, 6.5) + .20 * sm(t, T_OPEN, T_SHOT - .03) * (1 - sm(t, T_SHOT - .02, T_SHOT + .05)) - .10 * sm(t, T_SHOT, T_SHOT + .05) * (1 - sm(t, 8.95, 9.1))
    s += .20 * hit(t, T_GULP + .02, 3.6, 6) + .36 * sm(t, 9.68, T_JUMP - .03) * (1 - sm(t, T_JUMP - .02, T_JUMP + .06)) + .46 * hit(t, T_LAND, 3.0, 5.2)
    s -= .24 * math.sin(PI * air(t)) ** .6 + .30 * sm(t, T_IN, T_IN + .05) * (1 - sm(t, T_ON - .02, T_ON + .02)) - .015 * math.sin(4.2 * t)
    lean = -.26 * sm(t, T_OPEN, T_SHOT - .03) * (1 - sm(t, T_SHOT - .02, T_SHOT + .04)) + .24 * sm(t, T_SHOT, T_SHOT + .05) * (1 - sm(t, T_POP, T_GULP)) - .13 * wob(t, T_GULP, 3.4, 6) + .16 * wob(t, T_LAND, 2.6, 4.5)
    nod = -6 * sm(t, T_OPEN, T_SHOT - .03) + 15 * sm(t, T_SHOT - .03, T_SHOT + .04) * (1 - sm(t, T_POP, T_GULP)) + 6 * sm(t, T_SHOT, T_GULP) + 9 * wob(t, T_GULP, 4, 6) + 12 * wob(t, T_LAND, 2.8, 4.5) + 1.6 * math.sin(2.3 * t) + 4 * sm(t, 14.0, 14.3)
    curl = -.30 * sm(t, T_IN, T_IN + .05) * (1 - sm(t, T_ON, T_ON + .25)) + .20 * wob(t, T_ON, 2.6, 4) + .16 * sm(t, T_OPEN, T_SHOT - .03) * (1 - sm(t, T_SHOT - .02, T_SHOT + .06)) - .24 * sm(t, T_SHOT, T_SHOT + .06) * (1 - sm(t, 9.2, 9.6))
    if t > T_FIN:
        fear = sm(t, 15.05, 15.45) * (1 - sm(t, T_KO - .02, T_KO + .04)); s += .22 * fear - .26 * math.sin(PI * air2(t)) + .46 * hit(t, T_TOP, 3.0, 5.0); lean += .20 * fear + .20 * wob(t, T_TOP, 2.4, 4.2)
        nod += -9 * fear + 14 * wob(t, T_TOP, 2.6, 4); curl += .30 * fear - .30 * math.sin(PI * air2(t)) + .24 * wob(t, T_TOP + .04, 2.4, 3.6)
    curl += -.26 * math.sin(PI * air(t)) ** .8 + .22 * wob(t, T_LAND + .04, 2.4, 3.6) + .035 * math.sin(2.9 * t + 1)
    return o, s, lean, nod, curl

def tail(curl):
    """La queue est un vrai ressort : on change sa courbure et on la redessine depuis le dos."""
    P = sq.SPIRAL[::-1]; d = np.diff(P, axis=0); ds = np.hypot(*d.T); a = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); da = np.diff(a)
    u = np.linspace(0, 1, len(da)); a2 = a[0] + np.r_[0, np.cumsum(da * (1 + curl * sma(u, 0, .35)))]
    return np.vstack([P[:1], P[0] + np.cumsum(np.c_[np.cos(a2), np.sin(a2)] * ds[:, None], 0)])[::-1]

def base(t):
    """(x, y, z) du point d'appui, echelle, part de la pose finale (pattes qui agrippent le BF)."""
    if t < T_JUMP:
        z = TOP * (1 - digit_s(1, t)) + .05
        return np.array([AX[1] - .02, 0, z + 9 * (1 - min(1, (t - T_IN) / (T_ON - T_IN)) ** 1.6)]), K, 0.
    u = air(t); a = np.array([AX[1] - .02, 0, TOP + .05]); b = np.array([(645 - 206) * KB, YB, (1926.5 - 940) * KB])
    p = a + (b - a) * np.array([u, u ** 1.15, u]); p[2] = a[2] + (b[2] - a[2]) * u * u + 2.1 * 4 * u * (1 - u) * .62
    if t >= T_LAND: p[2] = HB * (1 - bf_s(t)) + b[2] - HB
    if t >= T_KO:                                                                          # projete en l'air, il retombe sur la boule
        w = air2(t); q = np.array([ball_at(t)[0][0], ball_at(t)[0][1], 2 * RB + .03]); p = p + (q - p) * np.array([w, w, w]); p[2] += 4 * 6.4 * w * (1 - w)
        return p, KB + (KT - KB) * sm(w, .12, .6), 1 - sm(w, .10, .45)
    return p, K + (KB - K) * sm(u, .05, .95), sm(u, .35, .92)

def cham_pts(t, P, D, head=False, hw=None):
    """Points du dessin (px) -> monde, avec toutes les deformations du corps."""
    o, s, lean, nod, curl = pose(t); P = np.array(P, float); p1, p2 = pose(t - LAG_HEAD), pose(t - LAG_TAIL)
    w = np.ones(len(P)) if head else (sma(P[:, 0], 380, 600) * sma(-P[:, 1], -700, -560) if hw is None else hw)
    q = (1 - w) * (0 if head else np.maximum(sma(-P[:, 1], -700, -560), sma(-P[:, 0], -490, -400)))      # la tete suit le corps, la queue suit encore apres
    s = s * (1 - w - q) + p1[1] * w + p2[1] * q; lean = lean * (1 - w - q) + p1[2] * w + p2[2] * q; nod = p1[3]
    a = np.radians(nod - .42 * o) * w; c = np.array([560, 470.]); q = P - c
    P = c + np.c_[q[:, 0] * np.cos(a) - q[:, 1] * np.sin(a), q[:, 0] * np.sin(a) + q[:, 1] * np.cos(a)]
    X, Z = P[:, 0] - 645, 940 - P[:, 1]; s = np.clip(s, -.45, .6); g = 1 / np.sqrt(1 - s)
    X = X * g + lean * Z * np.clip(Z / 900, 0, 1); Z = Z * (1 - s)
    u = air(t); r = -math.radians(26 * math.sin(PI * min(1, u * 1.02))) * (1 if 0 < u < 1 else 0)
    if 0 < air2(t) < 1: r = -4 * PI * (1 - (1 - air2(t)) ** 1.35)                                # deux saltos
    X, Z = X * math.cos(r) - (Z - 400) * math.sin(r), 400 + X * math.sin(r) + (Z - 400) * math.cos(r) if r else Z
    b, k, _ = base(t); return np.c_[b[0] + X * k, b[1] + np.asarray(D) * k, b[2] + Z * k], k

def resample(P, n):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; u = np.linspace(0, s[-1], n); return np.c_[np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])]

JAW = sq.bez((0, 0), (95, 3), (190, 6), (262, -4), n=24); NB = len(sq.BODY)
_f = sq.FOOT; _m = _f[len(_f) // 2]; _h1, _h2 = resample(_f[len(_f) // 2:], 20), resample(_f[:len(_f) // 2 + 1][::-1], 20)
LOOP0 = np.vstack([_h1, _h1[::-1], _h2, _h2[::-1]]); G = sq.GRIP

def bump(t):
    """Le 6 avale : une bosse lumineuse descend de la gorge jusqu'a la queue."""
    if not T_GULP < t < T_GULP + .6: return np.zeros(NB)
    c = NB - 30 - (NB - sq.NS + 20) * sm(t, T_GULP, T_GULP + .5); return np.exp(-((np.arange(NB) - c) / 11) ** 2) * (1 - sm(t, T_GULP + .40, T_GULP + .6))

def lines(t):
    """Les traits du cameleon : (points monde, rayon)."""
    o, s, lean, nod, curl = pose(t); curl = pose(t - LAG_TAIL)[4]; mix = base(t)[2]; out = []
    B = sq.BODY.copy(); B[:sq.NS] = tail(curl); u = np.linspace(0, 1, NB); ns = sq.NS
    D = np.zeros(NB); D[:ns] = -150 * (1 - np.linspace(0, 1, ns)) ** 1.3                  # la queue s'enroule aussi vers la camera
    R = np.full(NB, sq.R_LINE)
    R = R * (1 + 1.15 * bump(t))
    hw = np.r_[np.zeros(ns), sma(np.linspace(0, 1, 59), .55, 1), np.ones(NB - ns - 59)]
    out.append(("corps", *cham(t, B, D, R, hw)))
    for i, l in enumerate(sq.STRIPES): out.append((f"raie{i}", *cham(t, l + [0, -14 * abs(s) * (i + 1)], np.full(len(l), 0), np.full(len(l), sq.R_LINE * .98), sma(l[:, 0], 330, 620) * .8)))
    a = math.radians(.55 * o + .42 * o); rot = lambda P: np.array(sq.HINGE) + np.c_[P[:, 0] * math.cos(a) - P[:, 1] * math.sin(a), P[:, 0] * math.sin(a) + P[:, 1] * math.cos(a)]
    J = rot(JAW * [1, min(1, o / 20)]); out.append(("machoire", *cham(t, J, np.zeros(24), np.full(24, sq.R_LINE * (.9 if o < 1 else .99)), np.ones(24))))
    T = resample(sq.THROAT, 40) * (1 - mix) + resample(sq.THROAT_GRIP, 40) * mix; w = np.linspace(0, 1, 40) ** 2; e = rot(np.array([[118., 0]]))[0]
    T = T + (e - T[-1])[None] * w[:, None]; out.append(("gorge", *cham(t, T, np.zeros(40), np.full(40, sq.R_LINE), w)))
    swing = mix * (1 - mix) * 4
    for i in (0, 1):
        L = resample(sq.LEG, 24) * (1 - mix) + resample(G[i], 24) * mix; q = np.sin(np.linspace(0, PI, 24))
        L[:, 0] += q * (1 if i else -1) * (70 * max(0, s) + 40 * swing); d = (-16 if i else 16) * mix
        out.append((f"patte{i}", *cham(t, L, d - mix * .30 * (.11 / KB + 24) * np.linspace(0, 1, 24) ** 2, np.full(24, sq.R_LINE), np.zeros(24))))
        l = resample(G[2 + i], 80); right = (l[:, 0] - l[:, 0].mean()) / np.ptp(l[:, 0]) * 2; front = -np.clip(right * 1.5 + .30, -1, 1) * (.11 / KB + 24)
        P = LOOP0 * (1 - mix) + l * mix; out.append((f"pied{i}", *cham(t, P, front * mix + d, np.full(80, sq.R_LINE), np.zeros(80))))
    # oeil : trois anneaux souples, la paupiere les ecrase en arc
    c = lid(t); th = np.linspace(0, 2 * PI, 65)[:-1]; gx, gy = gaze(t); wide = 1 + .13 * sm(t, T_SHOT - .1, T_SHOT) * (1 - sm(t, T_POP, T_GULP)) + .12 * wob(t, T_LAND, 4, 6) + .20 * sm(t, 15.0, 15.12) * (1 - sm(t, T_TOP, T_TOP + .3))
    for i, (r, lw, off) in enumerate(((102 * wide, 13.5, 0), (56, 12.5, 25), (13, 13, 39))):
        x, y = np.cos(th), np.sin(th); Y = y * r * (1 - c) + c * (-.58 * r * (1 - x * x) + .18 * r); k = 1 if i == 0 else max(.02, 1 - 1.15 * c)
        P = np.c_[731 + off * gx + x * r * k, 390 + off * gy + Y * k]; out.append((f"oeil{i}", *cham(t, P, np.full(64, -22. - 14 * i), np.full(64, (lw + (6 * c if i == 0 else 0)) * k) * (1 - .45 * c * np.abs(x) ** 10), np.ones(64))))
    return out

def cham(t, P, D, R, hw):
    if t < T_IN: return np.repeat(HIDE[None], len(P), 0), np.zeros(len(P))
    p, k = cham_pts(t, P, D, hw=hw); return p, np.asarray(R) * k

def lid(t):
    b = lambda a, h: sm(t, a, a + .07) * (1 - sm(t, a + h, a + h + .09))
    return max(b(8.18, .02), b(T_GULP, .14), b(T_LAND, .12), b(11.6, .03), b(T_WINK, .36), b(T_TOP, .16), b(18.75, .34), b(20.62, .05))

def gaze(t):
    return tuple(lerpk(t, [(a, v[i]) for a, v in ((8.1, (.9, -.1)), (8.3, (.8, .75)), (9.40, (.8, .75)), (9.55, (0, 0)), (9.70, (0, 0)), (9.8, (.5, .9)), (10.5, (.5, .9)), (10.8, (0, -1)), (12.3, (.3, -1)), (12.8, (0, 0)), (14.80, (0, 0)), (15.0, (-1, -.1)), (T_KO, (-1, .1)), (17.3, (-.6, 1)), (17.75, (-.6, 1)), (18.1, (0, 0)))]) for i in (0, 1))

def dome(t):
    """Globe de verre noir derriere les anneaux : il accroche un reflet vivant."""
    n, m = 24, 10; th, ph = np.meshgrid(np.linspace(0, 2 * PI, n, endpoint=False), np.linspace(.02, PI / 2, m)); c = lid(t)
    if t < T_IN: return np.repeat(HIDE[None], n * m, 0)
    p, k = cham_pts(t, np.c_[731 + 98 * (np.cos(th) * np.sin(ph)).ravel(), 390 + 98 * (1 - .97 * c) * (np.sin(th) * np.sin(ph)).ravel()], (-34 * np.cos(ph) * (1 - c) + 6).ravel(), hw=np.ones(n * m)); return p

# ---------- lettres ----------
DROP = [1.95 + .17 * i for i in range(4)]
def digit_s(i, t):
    s = .44 * hit(t, DROP[i] + .32, 3.0, 5.5)
    for j, b in enumerate((5, 6, 7)): s += (.17 + .03 * j) * hit(t, b + .03 * i, 3.4, 6.5)
    s += (.34, .40, .14, .07)[i] * hit(t, T_ON + .03 * abs(i - 1), 3.2, 5) + (.05, .16, .05, 0)[i] * (sm(t, T_OPEN, T_SHOT - .03) - 1.9 * sm(t, T_SHOT - .03, T_SHOT + .03) + .9 * sm(t, T_SHOT + .03, 8.9))
    s += (.10, .30, .08, 0)[i] * sm(t, 9.68, T_JUMP - .03) * (1 - sm(t, T_JUMP - .02, T_JUMP + .03)) - (.16, .34, .12, .06)[i] * hit(t, T_JUMP, 3.2, 5)
    s += .06 * hit(t, T_KO + .04, 3.2, 5) + (.05, .09, .18, 0)[i] * hit(t, T_SEPT + .05 * (2 - i), 3.0, 4.6) + .10 * hit(t, T_TOP + .04 * (3 - i), 3.2, 5)
    return s + .09 * hit(t, T_LAND + .05 + .03 * i, 3.2, 5) + .010 * math.sin(2.1 * t + i)

def digits(t):
    out = []
    for i in range(4):
        v = F[f"an{i}_v"].astype(float); u = min(1, max(0, (t - DROP[i]) / .32))
        if t < DROP[i] or (i == 3 and t >= T_GULP): out.append(np.repeat(HIDE[None], len(v), 0)); continue
        s = digit_s(i, t) - .30 * (u * (1 - sm(t, DROP[i] + .30, DROP[i] + .36)))
        lean = .05 * wob(t, DROP[i] + .32, 2.4, 4) * (-1) ** i + sum(.035 * (-1) ** (i + j) * wob(t, b, 2.6, 5) for j, b in enumerate((5, 6, 7)))
        lean += .16 * (i - .4) / 2.6 * wob(t, T_HIT + .035 * (3 - i), 3.1, 5) - .20 * (i / 2.) * wob(t, T_POP + .04 * (3 - i), 2.8, 4.6) + .012 * math.sin(1.7 * t + 1.3 * i) - (.04, .07, .13, 0)[i] * wob(t, T_SEPT + .06 * (2 - i), 2.4, 3.6)
        tw = .22 * wob(t, DROP[i] + .32, 2.1, 4) * (-1) ** i + .10 * wob(t, T_POP, 2.3, 4) * (i - 1)
        v = rubber(v, s, lean, tw, .10 * wob(t, T_ON, 2.7, 5) * (i - 1)); v[:, 0] += AX[i]; v[:, 2] += 10 * (1 - u * u)
        if i == 3 and t >= T_HIT:                                                         # le 6 : chewing-gum tire par la langue
            x = (t - T_HIT) / (T_POP - T_HIT); tp = tip(t); dd = np.linalg.norm(v - ANCH, axis=1)
            sig = .55 + .75 * min(1, x) + 7 * max(0, x - 1) ** 1.5; w = np.exp(-dd ** 2 / (2 * sig ** 2)); pull = tp - ANCH
            if x < 1: d0 = mouth(t) - ANCH; pull = pull + d0 / np.linalg.norm(d0) * 1.45 * x ** 1.3
            else: d0 = mouth(t) - ANCH; pull = pull + d0 / np.linalg.norm(d0) * 1.45 * (1 - sm(t, T_POP, T_POP + .10))
            v = v + w[:, None] * pull; e = sm(t, T_POP + .02, T_GULP - .03); v = tp + (v - tp) * (1 - .90 * e)
            z = np.linalg.norm(pull) * .08 * (1 - e); v[:, 1] += z * np.sin(3 * v[:, 2] + 20 * t) * w * (x > 1)
        out.append(v)
    return out

def seven(t):
    v = F["sept0_v"].astype(float)
    if t < T_POP + .02: return np.repeat(HIDE[None], len(v), 0)
    a = T_POP + .02; g = max(.03, 1.0 * spring(t, a, 2.7, 5.2)); tw = 2.6 * (1 - sm(t, a, a + .34)) - .35 * wob(t, a + .3, 2.5, 4)
    v = rubber(v, .10 * hit(t, T_LAND + .12, 3.2, 5) + .012 * math.sin(2 * t), .12 * wob(t, a + .1, 2.4, 3.6), tw)
    w = 1 / math.sqrt(max(.25, g)); v *= [min(1.5, w) * sm(t, a, a + .09), min(1.5, w) * sm(t, a, a + .09), g]; v[:, 0] += AX[3]
    x = t - T_SEPT
    if x > 0:                                                                              # chasse par la boule : il plie, puis s'envole en tournant
        if x > .62: return np.repeat(HIDE[None], len(v), 0)
        c = np.array([AX[3], 0, 1.6]); v = v - c; d = .8 * math.exp(-9 * x); v[:, 1] += d * np.cos(v[:, 2]) * .9; a, b = 7.5 * x, -5 * x
        v = np.c_[v[:, 0] * math.cos(b) - v[:, 2] * math.sin(b), v[:, 1], v[:, 0] * math.sin(b) + v[:, 2] * math.cos(b)]; v = np.c_[v[:, 0], v[:, 1] * math.cos(a) - v[:, 2] * math.sin(a), v[:, 1] * math.sin(a) + v[:, 2] * math.cos(a)]
        v = v + c + [7.5 * x, 9 * x, 13 * x - 6 * x * x]
    return v

def bf_s(t): return .30 * hit(t, 1.02, 2.8, 4.6) + .46 * hit(t, T_LAND, 3.0, 5.2) + .05 * hit(t, 5, 3, 6) + .05 * hit(t, 6, 3, 6) + .05 * hit(t, 7, 3, 6) + .07 * hit(t, T_POP, 3, 6)
def logo(t):
    v = F["bf0_v"].astype(float); u = sm(t, .25, 1.02)
    if t < .25: return np.repeat(HIDE[None], len(v), 0)
    v = rubber(v, bf_s(t) - .35 * math.sin(PI * u) * (t < 1.02), .10 * wob(t, 1.02, 2.2, 3.5) + .10 * wob(t, T_LAND, 2.5, 4.5), 3.2 * (1 - u) + .25 * wob(t, 1.02, 2, 3.5), .05 * wob(t, T_LAND, 3.2, 5), h=HB)
    x = t - T_KO
    if x > 0:                                                                              # renverse : il bascule, glisse, puis tombe sur le dos
        v = rubber(v, 0, .55 * wob(t, T_KO, 3.2, 7), 0, 0, h=HB); a = 1.5708 * (1 - math.exp(-7 * x) * math.cos(7.5 * x)); b = -1.5708 * sm(x, .34, .66) + .16 * wob(t, T_KO + .66, 4.5, 7); w = 2.3 * (1 - math.exp(-7.6 * x))
        v = v - [0, 0, .6]; v = np.c_[v[:, 0] * math.cos(a) + v[:, 2] * math.sin(a), v[:, 1], -v[:, 0] * math.sin(a) + v[:, 2] * math.cos(a)]
        v = np.c_[v[:, 0], v[:, 1] * math.cos(b) - v[:, 2] * math.sin(b), v[:, 1] * math.sin(b) + v[:, 2] * math.cos(b)]; h = 1.1 * max(0, math.sin(PI * min(1, x / .36))) + .22 * max(0, math.sin(PI * min(1, max(0, (x - .66) / .2))))
        g = -1.5708 * sm(x, .30, .85) - .10 * sm(x, .3, .9); v = np.c_[v[:, 0] * math.cos(-g) - v[:, 1] * math.sin(-g), v[:, 0] * math.sin(-g) + v[:, 1] * math.cos(-g), v[:, 2] - v[:, 2].min() + h]
        return v + [w, YB - .55 * sm(x, .02, .22) + 1.25 * sm(x, .2, .95), .0]
    return v + [0, YB, -1.45 * (1 - u)]

# ---------- boule numero 8 ----------
_P = PchipInterpolator([0, .8, 1.5, 2.2, 2.9, 3.5, 4], [[-11.0, YB - .2], [-2.45, YB - .1], [.45, -7.6], [2.5, -5.0], [3.72, -2.45], [4.26, -.75], [XB, -.25]])
_U = PchipInterpolator([15.10, T_KO, T_SEPT, 16.95, 17.25], [0, .8, 2.95, 3.93, 4]); _BT = np.arange(15.1, DUREE + .1, 1 / 480)
def _path(t):
    q = _P(np.clip(_U(np.clip(t, 15.1, 17.25)), 0, 4)); x = np.asarray(t) - 16.95; y = np.where(x > 0, np.exp(-3.0 * np.maximum(x, 0)) * np.sin(2 * PI * 1.25 * np.maximum(x, 0)), 0)
    z = np.asarray(t) - T_TOP; y2 = np.where(z > 0, np.exp(-3.2 * np.maximum(z, 0)) * np.sin(2 * PI * 1.3 * np.maximum(z, 0)), 0); return np.stack([q[..., 0] + .16 * y - .13 * y2, q[..., 1] + .05 * y], -1)     # elle se balance avant de se figer
def _rot(ax, a): x, y, z = ax; c, s = math.cos(a), math.sin(a); K_ = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + s * K_ + (1 - c) * K_ @ K_
def _roll():
    """Roule sans glisser : on remonte le temps depuis la pose finale, ou le 8 est droit face a la camera."""
    p = _path(_BT); M_ = np.empty((len(_BT), 3, 3)); M_[-1] = _rot((0, 0, 1), -.20) @ _rot((1, 0, 0), -.02)
    for i in range(len(_BT) - 2, -1, -1):
        d = p[i + 1] - p[i]; n = np.hypot(*d); M_[i] = M_[i + 1] if n < 1e-9 else _rot((d[1] / n, -d[0] / n, 0), n / RB) @ M_[i + 1]
    return p, M_
_BP, _BM = _roll()
def ball_at(t): i = int(np.clip(round((t - 15.1) * 480), 0, len(_BT) - 1)); return np.array([*_BP[i], RB]), _BM[i]
_bn, _bm = 128, 65; _bt, _bp = np.meshgrid(np.linspace(0, 2 * PI, _bn, endpoint=False), np.linspace(0, PI, _bm)); BALL = RB * np.c_[(np.cos(_bt) * np.sin(_bp)).ravel(), -np.cos(_bp).ravel(), (np.sin(_bt) * np.sin(_bp)).ravel()]      # poles sur l'axe du 8
def boule(t):
    if t < 15.12: return np.repeat(HIDE[None], len(BALL), 0)
    c, m = ball_at(t); return BALL @ m.T + c

def words(t, key, t0, step, z, out, size, t1=None):
    """Chaque lettre jaillit, depasse, puis ondule ; elle s'etire en sortant."""
    for i in range(int(F[key + "_n"])):
        v = F[f"{key}{i}_v"].astype(float); a = t0 + step * i; g = spring(t, a, 2.6, 5.5); q = 0 if t1 is None else sm(t, t1 + .03 * i, t1 + .03 * i + .2)
        if t < a or q >= 1: out[f"{key}{i}"] = np.repeat(HIDE[None], len(v), 0); continue
        v = rubber(v, .5 * (1 - g) + .03 * math.sin(3 * t - .7 * i) - .5 * q + .12 * hit(t, T_LAND + .5, 3, 5) * (key == "bonne"), .25 * (1 - g) + .03 * math.sin(2.2 * t - .6 * i), 1.1 * (1 - g) + 2 * q, h=size)
        v *= max(.02, min(1, 1.6 * (t - a) / .2)) * (1 - q); out[f"{key}{i}"] = v + [float(F[f"{key}{i}_x"]) + .45 * (key == "revoit"), -.1, z + .07 * math.sin(2.4 * t - .55 * i) + 2.2 * q * q]

def geom(t):
    o = {f"an{i}": v for i, v in enumerate(digits(t))}; o["sept0"] = seven(t); o["bf0"] = logo(t)
    words(t, "merci", 2.75, .08, 3.95, o, 1.4, 4.55); words(t, "bonne", 10.62, .055, 3.72, o, 1.1, T_FIN + .05); words(t, "revoit", 17.55, .05, 5.95, o, 1.05); o["boule"] = boule(t)
    for i in range(3):
        v = F[f"compte{i}_v"].astype(float); a = 5 + i; x = t - a
        if not 0 <= x < 1: o[f"compte{i}"] = np.repeat(HIDE[None], len(v), 0); continue
        g = spring(t, a, 2.9, 6); q = sm(x, .84, 1); v = rubber(v, .55 * (1 - g) * (x < .5) - .7 * q * .8 + .02 * math.sin(9 * t), .10 * wob(t, a, 2.4, 4), 1.5 * (1 - sm(x, 0, .3)) - 2.2 * q, h=2.1)
        o[f"compte{i}"] = v * max(.02, sm(x, -.02, .1) * (1 - q)) + [0, 0, 4.35 + .1 * math.sin(5 * x) + 1.2 * q]
    return o

# ---------- etincelles, feux d'artifice ----------
rng = np.random.default_rng(7); E = np.array([1, .20, .018]); WH = np.array([1, .80, .62]); RD = np.array([1, .07, .012]); AM = np.array([1, .36, .05])
def ball(n): v = rng.normal(size=(n, 3)); return v / np.linalg.norm(v, axis=1)[:, None]
BURSTS = [(9.55, 5.6, 14, 13.5, E, .9), (10.15, -5.6, 14, 12.5, WH, .9), (10.62, 4.8, 14, 12.5, AM, 1.1), (11.05, -3.2, 9, 9.6, E, 1.1), (11.45, 1.2, 16, 14, WH, 1.2), (11.85, -5.6, 13, 11.5, RD, 1.1), (12.25, 4.4, 10, 10, E, 1.2), (12.75, -2.2, 12, 11.5, AM, 1.2), (13.35, 3.4, 9, 8, WH, 1.), (13.85, -2.6, 10, 7.5, E, 1.)]
_am = (rng.uniform([-8, -7, 0], [8, 14, 11], (330, 3)), rng.normal(size=(330, 3)) * .25 + [0, 0, .22], rng.uniform(.006, .02, 330), rng.uniform(0, 6.3, 330))
_ri = (rng.uniform(0, 2 * PI, 700), rng.normal(0, 1, (700, 3)), rng.uniform(.008, .026, 700)); _bf = (ball(260), rng.uniform(.4, 2.6, 260))
_hit = (ball(170), rng.uniform(1.5, 9, 170)); _pop = (ball(260) * [1, 1, 1], rng.uniform(1.5, 8, 260)); _du = (rng.uniform(0, 2 * PI, 420), rng.uniform(.8, 4.6, 420), rng.uniform(0, 1.5, 420), rng.uniform(.006, .02, 420))
_fw = [(ball(230), rng.uniform(.82, 1.06, 230)) for _ in BURSTS]
B2 = [(16.15, -4.6, 14, 12.5, E, 1.), (16.75, 5.4, 13, 13, WH, 1.1), (17.40, -2.6, 12, 12.5, AM, 1.2), (17.95, 4.6, 13, 12, E, 1.25), (18.35, -5.4, 12, 11.5, WH, 1.15), (18.75, .6, 15, 14, RD, 1.15), (19.15, -3.4, 11, 12, AM, 1.2), (19.45, 4.9, 12, 12.5, E, 1.2)]
_fw += [(ball(230), rng.uniform(.82, 1.06, 230)) for _ in B2]; BURSTS = BURSTS + B2
B3 = [(19.95, -1.4, 15, 14.2, WH, 1.25), (20.30, 5.2, 13, 12, RD, 1.15), (20.62, -5.2, 13, 13, E, 1.25), (20.98, 2.2, 15, 13.9, AM, 1.3), (21.30, -2.6, 12, 12, WH, 1.1)]      # bouquet final
_r3 = np.random.default_rng(2028); _v3 = _r3.standard_normal((len(B3), 230, 3)); _fw += [(v / np.linalg.norm(v, axis=1, keepdims=True), _r3.uniform(.82, 1.06, 230)) for v in _v3]; BURSTS = BURSTS + B3
_ko = (ball(220), rng.uniform(1.2, 7, 220)); _s7 = (ball(260), rng.uniform(1.5, 8.5, 260)); _tp = (ball(150), rng.uniform(1, 5, 150))

def sparks(t):
    """position, vitesse, grosseur, couleur*intensite. Nombre constant d'un instant a l'autre."""
    P, V, W, C = [], [], [], []
    def add(p, v, w, c): P.append(p); V.append(np.broadcast_to(v, p.shape)); W.append(np.broadcast_to(w, len(p))); C.append(np.broadcast_to(c, p.shape))
    def burst(d, sp, c, t0, drag, grav, life, w, col, e):
        x = t - t0
        if not 0 <= x < life: return add(np.repeat(HIDE[None], len(d), 0), np.zeros(3), 0, E)
        k = np.exp(-drag * x); v = d * sp[:, None]; p = c + v * (1 - k) / drag - [0, 0, .5 * grav * x * x]; p[:, 2] = np.abs(p[:, 2]) + .01
        f = (1 - x / life) ** 1.3; tw = .6 + .4 * np.sin(40 * x + 9 * sp * d[:, 0] * 7); add(p, v * k - np.array([0, 0, grav * x]), w * (.35 + .65 * f), (np.array(col)[None] * e * f) * tw[:, None])
    p0, v0, w0, f0 = _am; add(p0 + v0 * t + .2 * np.c_[np.sin(t + f0), np.cos(.8 * t + f0), np.sin(.6 * t + f0)], v0, w0, E[None] * (5 + 4 * np.sin(3 * t + f0))[:, None])
    a, j, w = _ri; on = sm(t, 4.7, 5.1) * (1 - sm(t, 7.75, 8.1)); flick = 1 + .9 * sum(math.exp(-5 * (t - b)) for b in (5, 6, 7) if t >= b)   # anneau de braises
    th = a + 1.9 * t + .5 * sum(sm(t, b, b + .25) for b in (5, 6, 7)); rr = 1 + .035 * j[:, 0] + .6 * (1 - on)
    q = np.c_[5.55 * rr * np.cos(th), 3.1 * rr * np.sin(th), 1.5 + .55 * np.sin(2 * th + t) + .10 * j[:, 1]]
    add(q if on > .01 else np.repeat(HIDE[None], 700, 0), np.c_[-np.sin(th) * 10, 5.6 * np.cos(th), 0 * th], w * on, E * 11 * flick * on)
    d, r = _bf; x = sm(t, 0, .95); sw = 3.5 * (1 - x); q = d * (r * (1 - x) ** .8 + .05)[:, None]; q = np.c_[q[:, 0] * math.cos(sw) - q[:, 1] * math.sin(sw), q[:, 0] * math.sin(sw) + q[:, 1] * math.cos(sw), np.abs(q[:, 2])] * [1.3, .6, 1]
    add(q + [0, YB, .15] if t < 1.1 else np.repeat(HIDE[None], 260, 0), -d * 1.2, .009 * (1 - sm(t, .8, 1.1)), E * 12)
    burst(*_hit, ANCH, T_HIT, 5, 6, .8, .020, AM, 20); burst(*_pop, np.array([AX[3], -.2, 1.5]), T_POP, 3.2, 7, 1.1, .024, E, 18)
    if t > T_FIN: burst(*_ko, np.array([-.55, YB - .1, .8]), T_KO, 3.4, 7, 1.1, .016, E, 18); burst(*_s7, np.array([AX[3], -.2, 1.6]), T_SEPT, 3.0, 7, 1.2, .025, AM, 18); burst(*_tp, np.array([XB, -.3, 2 * RB + .05]), T_TOP, 3.6, 6, .9, .018, E, 16)
    else: add(np.repeat(HIDE[None], 630, 0), np.zeros(3), 0, E)
    a, r, z, w = _du; x = t - T_LAND
    if 0 <= x < 1.5: e = 1 - math.exp(-3.4 * x); add(np.c_[r * e * np.cos(a), YB + r * e * np.sin(a), .03 + z * e * math.exp(-1.2 * x)], np.c_[np.cos(a), np.sin(a), 0 * a] * (r * 3.4 * math.exp(-3.4 * x))[:, None], w * (1 - x / 1.5), E * 9 * (1 - x / 1.5) * sm(x, .02, .22))
    else: add(np.repeat(HIDE[None], 420, 0), np.zeros(3), 0, E)
    for (t0, x, y, z, c, s), (d, r) in zip(BURSTS, _fw): burst(d, r * 11 * s, np.array([x, y, z]), t0, 2.9, 1.9, 1.75, .046, c, 17)
    return tuple(np.concatenate(l).astype(float) for l in (P, V, W, C))

def flashes(t):
    """Lumieres breves : impact, arrachage, chaque feu d'artifice."""
    L = [(ANCH + [0, -.8, .3], 420 * math.exp(-9 * (t - T_HIT)) * (t >= T_HIT), AM), (np.array([AX[3], -2.2, 2.6]), 420 * math.exp(-7 * (t - T_SEPT)) * (t >= T_SEPT), E) if t > T_FIN else (np.array([AX[3], -1.6, 1.6]), 330 * math.exp(-7 * (t - T_POP)) * (t >= T_POP), E), (np.array([-.5, YB - 1, 1.]), 130 * math.exp(-8 * (t - T_KO)) * (t >= T_KO), AM) if t > T_FIN else (np.array([0, YB - .6, .5]), 45 * math.exp(-7 * (t - T_LAND)) * (t >= T_LAND), E)]
    b = sorted(((9000 * s * math.exp(-4 * (t - t0)) * (t >= t0), i) for i, (t0, *_x, s) in enumerate(BURSTS)), reverse=True)[:2]
    return L + [(np.array(BURSTS[i][1:4]), e, BURSTS[i][4]) for e, i in b]

# ---------- camera ----------
CAM = [(0.0, (-1.9, -13.4, .50), (0, YB, .62), 42), (1.5, (.8, -14.0, .80), (0, YB, .70), 42), (2.7, (-2.6, -17.3, 2.9), (-.2, -1, 2.5), 29), (4.9, (-.6, -18.2, 4.5), (0, -.8, 2.8), 30),
       (6.2, (1.5, -18.0, 4.5), (0, -.8, 2.9), 28.5), (7.7, (-1.0, -17.4, 4.3), (-.2, -.6, 3.2), 30), (8.28, (-3.6, -12.6, 3.9), (-1.25, 0, 4.0), 29), (8.50, (-3.9, -11.0, 3.7), (-.9, 0, 4.0), 28),
       (8.90, (5.2, -11.2, 3.6), (.75, 0, 3.6), 25.5), (9.02, (5.6, -11.9, 3.5), (1.25, 0, 3.4), 25), (9.20, (4.2, -13.2, 3.7), (.75, -.1, 3.4), 26), (9.45, (1.9, -14.8, 4.0), (.25, -.3, 3.5), 27), (9.86, (-.6, -17.2, 4.5), (-.2, -1.0, 3.6), 29), (10.12, (-1.2, -17.3, 4.7), (-.1, -3, 3.8), 29),
       (10.47, (-1.3, -16.4, 3.9), (.05, -6, 1.9), 29), (11.15, (-.9, -18.0, 4.9), (0, -.8, 3.3), 28), (12.85, (1.1, -17.9, 5.0), (0, -.8, 3.4), 28), (13.95, (1.5, -12.3, 1.42), (.66, YB, 1.70), 41), (15.0, (1.15, -12.0, 1.36), (.66, YB, 1.74), 42)]
_T = [c[0] for c in CAM]; _C = PchipInterpolator(_T, [[*c[1], *c[2], c[3]] for c in CAM])
def shift(t):
    """Decentrement vertical : garde le BF au-dessus de la legende de TikTok."""
    return lerpk(t, [(1.6, 0), (2.7, -.045), (8.0, -.045), (8.4, 0), (9.2, 0), (9.7, -.07), (12.85, -.085), (13.95, -.02), (T_FIN, -.02), (15.5, -.07), (17.2, -.07), (18.2, -.05)])

_C2 = PchipInterpolator([14.9, 15.55, 16.1, 16.9, 17.6, 20.0], [[-.6, -18.6, 2.6, .1, -4, 2.3, 28], [-.9, -18.4, 2.7, .1, -3.5, 2.4, 28], [-.4, -18.4, 3.3, .3, -2.5, 2.8, 28], [.9, -18.3, 4.2, .42, -.9, 3.4, 27.6], [1.3, -18.3, 4.4, .55, -.8, 3.75, 27.2], [.55, -17.7, 4.3, .55, -.8, 3.8, 27.2]])
_TAU = np.array([.22, 1.2, .6, .6, .6, .6, .6])      # apres 20 s : la camera freine sur le cote et avance encore un peu
def camera(t):
    c = _C(min(15, max(0, t)))
    if t > T_FIN: c = c + (_C2(np.clip(t, 14.9, 20)) + (_C2(20, 1) * _TAU * (1 - np.exp(-(t - 20) / _TAU)) + np.array([0, .30, 0, 0, 0, 0, 0]) * sm(t, 20, 23) if t > 20 else 0) - c) * sm(t, T_FIN, 15.45)
    p, a, lens = c[:3].copy(), c[3:6].copy(), c[6]
    k = .10 * math.exp(-9 * (t - T_HIT)) * (t >= T_HIT) + .16 * math.exp(-7 * (t - T_POP)) * (t >= T_POP) + .07 * math.exp(-8 * (t - T_LAND)) * (t >= T_LAND) + .13 * math.exp(-7 * (t - T_KO)) * (t >= T_KO) + .13 * math.exp(-7 * (t - T_SEPT)) * (t >= T_SEPT) + .05 * math.exp(-8 * (t - T_TOP)) * (t >= T_TOP)
    p += [.03 * math.sin(1.3 * t), 0, .025 * math.sin(1.7 * t + 1)]; a += k * np.array([math.sin(83 * t), 0, math.sin(97 * t + 1)])      # camera a l'epaule + secousses
    f = np.array([0, YB, .8]) if t < 2 else np.array([-.5, 0, 3]) if t < T_IN else ANCH if T_SHOT < t < T_POP else np.array([-.3, -.1, 4])
    if t >= T_JUMP: f = base(min(t, T_LAND + .01))[0] if t < 10.9 else np.array([0, -3.5, 3])
    w = sm(t, 1.6, 2.6) if t < 4 else 1
    if t < 4: f = np.array([0, YB * (1 - w), 1.5])
    if t > 12.6: f = f * (1 - sm(t, 12.6, 13.4)) + np.array([.66, YB, 1.85]) * sm(t, 12.6, 13.4)
    if t > T_FIN: q = ball_at(max(t, 15.3))[0] * [1, 1, 1] if t < 17 else np.array([0, -.8, 3]); f = f + (q - f) * sm(t, T_FIN, 15.3)
    return p, a, lens, float(np.linalg.norm(f - p)), .5 - .36 * sm(t, 12.9, 13.9) * (1 - sm(t, T_FIN, 15.2))

def proche(t): return sm(t, 12.8, 13.8) * (1 - sm(t, T_FIN, 15.35))    # 1 pendant le gros plan

def dim(t): return 1 - .93 * sm(t, 12.9, 13.8)                       # le 2027 s'eteint derriere la tete pendant le zoom

# ---------- neons : qui est allume, et quand ----------
def on(t, a, peak=1.9):
    """Allumage d'un tube : il gresille, claque, puis se stabilise."""
    x = t - a
    if x < 0: return 0.
    if x < .26: return peak * (0.15 if math.sin(61 * x + 1.1) * math.sin(149 * x) < .05 else .9)
    return 1 + (peak - 1) * math.exp(-7 * (x - .26))

def level(k, t):
    """Puissance du ruban LED de chaque element. L'element important brille, les autres s'effacent."""
    beat = sum(math.exp(-4.5 * (t - b)) for b in (5, 6, 7) if t >= b); K = lambda *k: lerpk(t, k)
    if k == "bf0": return on(t, .45) * K((1.7, 1), (2.3, .30), (T_LAND, .30), (T_LAND + .04, 1.9), (11.0, .75), (12.9, .75), (13.8, .30), (T_FIN, .30), (15.3, .75)) * (1 if t < T_KO else (.15 if math.sin(71 * t) * math.sin(33 * t) > 0 else .8) if t < T_KO + .7 else .34)
    if k[:2] == "an":
        i = int(k[2]); a = on(t, DROP[i] + .32) * K((2.9, 1), (3.3, .75), (4.8, .75), (5, .30), (7.8, .30), (8.2, .13), (9.35, .13), (9.6, .55), (9.9, .55), (10.05, .16), (10.5, .16), (10.75, 1.), (12.9, 1.), (13.7, .06), (T_FIN, .06), (15.3, .42), (T_SEPT, .42), (T_SEPT + .1, 1.)) + .5 * math.exp(-6 * abs(t - T_TOP - .03)) * (t > T_TOP)
        a += .75 * beat * (t < 7.9) + .5 * math.exp(-6 * abs(t - T_LAND - .03)) * (t > T_LAND)
        if i == 3 and t > T_HIT: a = 1.5 * (.25 if math.sin(97 * t) * math.sin(41 * t) > .1 else 1) * (1 - .5 * sm(t, T_POP, T_GULP))                     # court-circuit
        return a
    if k == "sept0": return on(t, T_POP + .14, 2.6) * K((9.7, 1.25), (9.9, 1.1), (10.05, .35), (10.5, .35), (10.75, 1.1), (12.9, 1.1), (13.7, .06), (T_FIN, .06), (15.3, .5), (T_SEPT, .5), (T_SEPT + .03, 1.5)) * (1 if t < T_SEPT or math.sin(91 * t) > 0 else .3)
    if k[:5] == "merci": return on(t, 2.80 + .08 * int(k[5:]))
    if k[:5] == "bonne": return on(t, 10.70 + .055 * int(k[5:])) * K((12.9, 1), (13.7, .06))
    if k[:6] == "revoit": return on(t, 17.62 + .05 * int(k[6:]))
    if k == "boule": return 1.
    if k[:6] == "compte": return 1.25
    if k == "langue": return .75 + .5 * math.exp(-10 * abs(t - T_HIT))
    if k == "globe": return 0.
    e = 1.35 if k.startswith("oeil") else 1.                                                                                          # le cameleon
    return e * (.35 if t < T_ON else on(t, T_ON, 2.0)) * (1 + .5 * math.exp(-9 * abs(t - T_HIT)) + .25 * math.exp(-5 * abs(t - T_WINK - .1)))
