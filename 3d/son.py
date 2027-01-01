"""Bande-son de la version 3D neon. Chaque pic est cale sur l'image du geste ; les souffles culminent juste avant."""
import sys, subprocess
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt, fftconvolve
ROOT = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(Path(__file__).parent)]
import bande_son as b, anim as an
b.DUR = an.DUREE; b.N = int(b.DUR * b.SR); b.T = np.arange(b.N) / b.SR; SR, N, T = b.SR, b.N, b.T
# geste, son, repere dans le son, instant du pic, niveau, x ecran, vitesse, duree max apres le pic ; impact=True : doit tomber a l'image pres
CUES = [("le BF s'allume", "neon-881763", 0.0, .45, .30, 540, 1, 1.1, 0), ("le BF se pose", "thud-584442", .538, 1.05, .22, 540, 1, .5, 1)]
CUES += [(f"chiffre {i+1} tombe", "thud-584442", .538, d + .33, .35, 250 + 190 * i, 1.0 + .09 * i, .4, 1) for i, d in enumerate(an.DROP)]
CUES += [(f"chiffre {i+1} s'allume", "neon-840285", .005, d + .40, .13, 250 + 190 * i, 1.0 + .06 * i, .4, 0) for i, d in enumerate(an.DROP)]
CUES += [("Merci jaillit", "shimmer-880771", .087, 2.95, .11, 540, 1, 1, 0)]
CUES += [(f"battement {3-i}", "clic-404049", .034, 5.01 + i, .20 + .03 * i, 540, 1, .3, 1) for i in range(3)]
CUES += [("il arrive", "swoosh-507466", .291, 7.93, .20, 400, 1, .2, 0), ("il atterrit", "thud-584442", .538, an.T_ON + .02, .60, 400, .92, .5, 1), ("il s'allume", "neon-881763", .83, an.T_ON + .24, .20, 400, 1, .5, 0),
         ("la bouche s'ouvre", "pop-394357", .116, 8.36, .20, 420, 1, .3, 0), ("la langue part", "swoosh-60004", .083, an.T_SHOT + .035, .60, 560, 1, .3, 1),
         ("IMPACT basse", "basse-512389", .101, an.T_HIT + .015, .70, 540, 1, 1.0, 1), ("IMPACT colle", "splat-445109", .036, an.T_HIT + .01, .75, 720, 1, .5, 1),
         ("court-circuit", "court-881277", .483, an.T_HIT + .10, .40, 780, 1, .35, 0), ("le 6 lache", "ventouse-386885", .239, an.T_POP + .01, .55, 760, 1, .3, 1),
         ("il l'aspire", "slurp-445974", .400, an.T_GULP - .03, .50, 560, 1, .2, 0), ("le 7 s'allume", "neon-840285", .005, an.T_POP + .15, .34, 880, .85, .5, 1), ("il avale", "gulp-449868", .119, an.T_GULP + .09, .60, 420, 1, .4, 0),
         ("il bondit", "jump-383240", .215, an.T_JUMP + .09, .45, 440, 1, .3, 0), ("il tombe", "fall-395443", 1.85, an.T_LAND - .03, .26, 560, 3.2, .1, 0),
         ("il se pose", "thud-584442", .538, an.T_LAND + .015, .95, 600, 1, .5, 1), ("il se pose, basse", "basse-512389", .101, an.T_LAND + .02, .42, 560, 1.15, .7, 1), ("le BF se rallume", "neon-840285", .005, an.T_LAND + .05, .26, 560, .7, .5, 0),
         ("Bonne annee jaillit", "shimmer-879797", .202, 10.95, .24, 540, 1, 1, 0), ("zoom", "whoosh-558827", .802, 13.28, .66, 540, 1, .9, 0), ("le decor s'eteint", "clic-404049", .034, 13.05, .34, 540, .7, .3, 0), ("clin d'oeil", "wink-882268", .004, an.T_WINK + .06, .42, 560, 1, 1, 1)]

K, S7, TP = an.T_KO, an.T_SEPT, an.T_TOP                                                          # la fin 2028
CUES += [("le 2027 se rallume", "neon-840285", .005, 15.02, .28, 540, .9, .5, 0), ("il voit la boule", "pop-824189", .173, 15.08, .22, 560, 1.2, .3, 0), ("la camera recule", "whoosh-558827", .802, 15.20, .34, 540, 1, .5, 0),
         ("BOULE clac", "clac-539854", .006, K + .01, .95, 480, 1, .25, 1), ("BOULE basse", "basse-512389", .101, K + .015, .62, 540, 1, .9, 1), ("il s'envole", "jump-383240", .215, K + .13, .55, 620, 1.1, .3, 0),
         ("le BF gresille", "court-881277", .483, K + .22, .50, 640, 1.1, .3, 0), ("le BF rebondit", "thud-584442", .538, K + .37, .52, 700, 1.5, .2, 1), ("le BF tombe a plat", "thud-584442", .538, K + .67, .90, 740, 1.2, .3, 1),
         ("le 7 est chasse", "casse-204187", .825, S7 + .01, .62, 850, 1, .9, 1), ("le 7 chasse, clac", "clac-539854", .006, S7 + .01, .70, 850, .9, .25, 1), ("le 7 s'envole", "swoosh-60004", .083, S7 + .09, .34, 900, .9, .3, 0),
         ("il retombe", "fall-395443", 1.85, TP - .04, .24, 800, 2.6, .05, 0), ("il se pose sur la boule", "thud-584442", .538, TP + .015, .98, 850, 1.1, .5, 1), ("On se revoit", "shimmer-879797", .202, 17.95, .36, 540, 1, 1, 0), ("2e clin d'oeil", "wink-882268", .004, 18.82, .52, 850, 1, 1, 1)]

def roulement(fx):
    """La boule roule : le son suit sa vitesse et la place de la boule a l'ecran."""
    x = b.sfx("roule-125744"); x = np.tile(x[int(.5 * SR):int(2.3 * SR)], 2); i0 = int(15.12 * SR); n = int(2.0 * SR); t = 15.12 + np.arange(n) / SR; q = np.linspace(15.12, 17.12, 400); p = an._path(q); v = np.hypot(*np.gradient(p, q, axis=0).T)
    g = np.interp(t, q, v) / 16 * np.interp(t, [15.12, 15.3, 17.0, 17.12], [0, 1, 1, 0]); pan = np.interp(t, q, np.clip(.5 + p[:, 0] / 14, .15, .85)) * np.pi / 2; fx[i0:i0 + n] += (.55 * 1.41 * g * x[:n])[:, None] * np.c_[np.cos(pan), np.sin(pan)]

def musique():
    """Le morceau continue, puis un raccord invisible (3,63 s plus loin, meme mesure) amene son accord final sous « On se revoit en 2028 »."""
    m = b.decode(b.MUSIC, extra=("-ss", str(b.START), "-t", str(b.DUR + 6))).reshape(-1, 2); i, d, h = int(16.90 * SR), int(3.63 * SR), int(.03 * SR); out = m[:N].copy(); z = m[i + d - h:][:N - i + h]
    f = np.ones(len(z)); f[:2 * h] = np.linspace(0, 1, 2 * h); out[i - h:i - h + len(z)] = out[i - h:i - h + len(z)] * np.sqrt(1 - f)[:, None] + z * np.sqrt(f)[:, None]; r = np.zeros((N, 2)); r[:len(out)] = out; return r

# morceaux pour la version « copains » : fichier, reprise placee au coup de langue, gros accord final place quand « On se revoit en 2028 » s'allume (reperes dans le morceau, s)
PISTES = {"hot-swing": ("Hot Swing", 17.80, 45.45), "boogie-party": ("Boogie Party", 21.50, 259.52), "rocket-power": ("Rocket Power", 129.56, 147.02)}
PISTE, REPRISE, FINAL, COUPE = None, an.T_HIT + .01, 17.95, (K + .005, S7 + .005)

def attaque(x, at):
    """Instant exact de la montee du son la plus forte autour de `at`."""
    g = int(.004 * SR); a = int((at - .07) * SR); y = x[a:a + int(.14 * SR)].mean(1); e = np.log10((y[:len(y) // g * g].reshape(-1, g) ** 2).mean(1) + 1e-6); d = e[3:] - e[:-3]; return (a + (d.argmax() + 2) * g) / SR

def musique_fete():
    """La musique se coupe net quand la boule frappe, puis repart quand le 7 est chasse, sur la vraie fin du morceau."""
    nom, m, f = PISTES[PISTE]; x = b.decode(ROOT / f"audio/{nom}.mp3", extra=("-vn",)).reshape(-1, 2); m, f = attaque(x, m), attaque(x, f); i, j = (round(c * SR) for c in COUPE); r = np.zeros((N, 2))
    a = round((m - REPRISE) * SR); k = max(0, -a); r[k:i] = x[a + k:a + i]; z = x[round((f - FINAL) * SR) + j:][:N - j]; r[j:j + len(z)] = z
    w = int(.012 * SR); r[i - w:i] *= np.linspace(1, 0, w)[:, None]; r[j:j + w // 3] *= np.linspace(0, 1, w // 3)[:, None]; v = r[int(2 * SR):int(15 * SR)]; return r * .30 / np.sqrt((v ** 2).mean())

# version privee entre amis : morceau fourni par l'utilisateur, range dans prive/ (jamais publie)
# Longs passages continus a la vitesse d'origine, jamais colles l'un a l'autre : entre deux, un blanc avec les bruitages seuls.
# passage : (attaque dans le morceau, instant vise dans la video), debut et fin dans la video, niveau (dB), points de volume (instant, 0 a 1)
PRIVE, VERSION = ROOT / "prive/Thunderstruck.mp3", None
OUVRE, STOP, SLAM = [(0, 0), (1.0, .18), (3.0, .55), (6.0, .85), (8.0, 1)], K + .012, 162.86
VERSIONS = {
    "prive-1": [((29.74, 9.01), 0, STOP, -15.5, OUVRE), ((SLAM, 17.95), 17.44, an.DUREE, -10.5, [(19.7, 1), (20.1, .9), (20.5, .62), (20.8, .34), (21.02, .12), (21.15, 0)])],                                             # la montee, puis THUNDERSTRUCK sur 2028
    "prive-2": [((SLAM, 9.01), 0, STOP, -11.5, [(0, 0), (1.0, .10), (3.0, .32), (6.0, .6), (8.0, .85), (8.5, 1)]), ((280.555, 17.95), 17.93, 20, -10, [(18.5, 1), (19.95, 0)])],  # une seule prise, puis l'accord de fin
    "prive-3": [((0.895, 2.95), 2.90, 8.03, -16, [(2.9, .12), (4.0, .3), (5.5, .6), (7.6, 1)]), ((SLAM, 9.01), 8.49, STOP, -11, []), ((280.555, 17.95), 17.93, 20, -10, [(18.5, 1), (19.95, 0)])]}  # des blancs partout

def queue(z, sec=1.1):
    """La salle resonne apres l'arret : la musique s'eteint naturellement au lieu d'etre coupee."""
    n = int(sec * SR); g = np.random.default_rng(8); ir = g.standard_normal((n, 2)) * np.exp(-np.arange(n) / SR / .20)[:, None]; ir = sosfiltfilt(butter(2, [180, 3800], "band", fs=SR, output="sos"), ir, axis=0)
    e = z[-int(.40 * SR):] * np.linspace(0, 1, int(.40 * SR))[:, None] ** 2; w = np.stack([fftconvolve(e[:, c], ir[:, c]) for c in (0, 1)], 1)[len(e):]; return w * np.sqrt((z[-int(.2 * SR):] ** 2).mean() / (w[:int(.1 * SR)] ** 2).mean()) * .35

def resonance(e, t, a, c, tau=.38, niveau=.30):
    """Pendant le fondu, ce qu'on enleve part resonner dans la salle : la fin s'eloigne au lieu de disparaitre."""
    n = int(1.6 * SR); ir = np.random.default_rng(9).standard_normal((n, 2)) * np.exp(-np.arange(n) / SR / tau)[:, None]; ir = sosfiltfilt(butter(2, [160, 3200], "band", fs=SR, output="sos"), ir, axis=0)
    w = np.stack([fftconvolve(e[:, k], ir[:, k])[:len(e)] for k in (0, 1)], 1); m = (t > a) & (t < c); return w * niveau * np.sqrt((e[m] ** 2).mean() / (w[m] ** 2).mean())

def musique_privee(bavard=False):
    x = b.decode(PRIVE, extra=("-vn",)).reshape(-1, 2); r = np.zeros((N, 2))
    for (src, at), t0, t1, niveau, vol in VERSIONS[VERSION]:
        d = attaque(x, src) - at; i, j = round(t0 * SR), round(t1 * SR); k = round((t0 + d) * SR); z = x[max(0, k):k + j - i].copy(); z = np.r_[np.zeros((j - i - len(z), 2)), z] if k < 0 else z; t = t0 + np.arange(len(z)) / SR
        z *= 10 ** (niveau / 20) / np.sqrt((z[-int(6 * SR):] ** 2).mean())
        if vol:
            v = np.interp(t, *zip(*vol))[:, None]
            if t1 > 20: salle = resonance(z * (1 - v) * np.clip((21.0 - t) / .08, 0, 1)[:, None], t, 20.75, 21.0) * np.clip((t1 - .05 - t) / .8, 0, 1)[:, None]; z = z * v + salle
            else: z *= v
        w = int(.02 * SR); z[:w] *= (np.sin(np.linspace(0, np.pi / 2, w)) ** 2)[:, None]
        if t1 < 17: q = queue(z); w = int(.03 * SR); z[-w:] *= (np.cos(np.linspace(0, np.pi / 2, w)) ** 2)[:, None]; r[j:j + len(q)] += q[:N - j]
        r[i:i + len(z)] += z
        if bavard: print(f"{VERSION} : morceau {t0 + d:7.2f} a {t1 + d:7.2f} -> video {t0:5.2f} a {t1:5.2f} sans coupe ; attaque {src} tombe a {at}")
    return r

def riser(a=8.56, z=8.975):
    """Montee avant l'impact : les scintillements CC0 joues a l'envers + souffle qui s'ouvre ; silence d'un souffle juste avant le choc."""
    n = int((z - a) * SR); u = np.linspace(0, 1, n); x = b.sfx("shimmer-880771")[:n][::-1]; x = np.r_[np.zeros(n - len(x)), x]
    w = np.random.default_rng(3).normal(0, .25, n); lo = sosfiltfilt(butter(2, [300, 1400], "band", fs=SR, output="sos"), w); hi = sosfiltfilt(butter(2, [1400, 6000], "band", fs=SR, output="sos"), w)
    return (x * .7 + lo * (1 - u) + hi * u * 1.4) * u ** 2.2 * np.clip((1 - u) * n / (.012 * SR), 0, 1)

def stems():
    music = musique_privee() if VERSION else musique_fete() if PISTE else musique()
    lp = sosfiltfilt(butter(2, 650, "low", fs=SR, output="sos"), music, axis=0); k = np.interp(T, [8.50, 8.60, 8.97, 8.985], [0, 1, 1, 0])[:, None]       # ralenti : la musique passe sous l'eau, puis explose
    if not VERSION: music = music * (1 - k) + lp * k * .85
    duck = np.interp(T, [0, .25, 8.50, 8.60, 8.97, 8.985, 9.12, 9.17, 9.60, 9.85, 10.40, 10.44, 10.62, 10.85, 12.9, 13.9, 14.15, 14.6, 15.2, 15.73, 15.755, 16.0, 16.3, 16.5, 16.53, 16.8, 17.1, 17.33, 17.36, 17.65, 19.5, 20], [0, 1, 1, .8, .55, 1, 1, .45, .45, .9, .9, .55, .6, 1, 1, .7, .38, .38, .72, .72, .45, .5, .8, .8, .5, .55, .95, .95, .6, 1, 1, 0]); 
    if VERSION: duck = np.interp(T, [0, 9.05, 9.30, 9.70, 10.1, 13.7, 14.15, 14.5, 15.1, 20], [1, 1, .8, .8, 1, 1, .62, .62, 1, 1])      # creux doux sous la langue et le clin d'oeil
    music *= duck[:, None]
    fx = np.zeros((N, 2)); [b.put(fx, b.tick(880), 0, at, .09, 540) for at in (5, 6, 7)]
    for _, name, mark, at, g, px, v, keep, _i in CUES:
        x = b.sfx(name, v); e = min(len(x), int((mark / v + keep) * SR)); x = x[:e].copy(); f = min(e, int(.06 * SR)); x[-f:] *= np.linspace(1, 0, f); b.put(fx, x, mark / v, at, g, px)
    b.put(fx, riser(), 0, 8.56, .45 if VERSION else 1.0, 560); b.put(fx, riser(15.30, 15.73), 0, 15.30, .55, 400); roulement(fx)
    hum = sum(a * np.sin(2 * np.pi * f * T) for f, a in ((100, .5), (200, .8), (300, .5), (600, .2))) * np.interp(T, [.5, .8, 1.6, 2.2, 8.52, 8.62, 8.96, 8.98, 13.6, 14.1, 14.7, 14.98], [0, .025, .025, 0, 0, .05, .05, 0, 0, .03, .03, 0]); fx += hum[:, None]      # ronronnement du neon
    for i, (t0, x, *_r, s) in enumerate(an.BURSTS): name, mark = b.BOOMS[i % 3]; b.put(fx, b.sfx(name), mark, t0 + .01, .17 * s * (1 if t0 > 10.5 else .55), 540 + 70 * x)
    return music, fx * np.clip((b.DUR - T) / .1, 0, 1)[:, None]

def check():
    m, f = stems(); w = butter(3, [400, 8000], "band", fs=SR, output="sos"); M, F = (sosfiltfilt(w, x.mean(1)) for x in (m, f)); G = f.mean(1); D = []
    print("geste | vise | attaque mesuree | ecart en images | bruitage / musique sur petit haut-parleur")
    for n, _, _, at, *_r, imp in CUES:
        i = slice(max(0, int((at - .05) * SR)), int((at + .07) * SR)); x = G if "basse" in n else F; e = np.convolve(x[i] ** 2, np.ones(144) / 144, "same"); pk = max(0, at - .05) + e.argmax() / SR; r = 10 * np.log10((F[i] ** 2).mean() / ((M[i] ** 2).mean() + 1e-12)); d = (pk - at) * 24
        if imp: D.append(abs(d))
        print(f"{n:22s} {at:6.2f} {pk:6.2f} {d:+5.2f} {r:+6.1f} dB {'IMPACT' if imp else ''}")
    print("impacts : ecart median", round(float(np.median(D)), 2), "image, pire", round(max(D), 2))

if __name__ == "__main__":
    A = sys.argv[1:]; PISTE = next((a for a in A if a in PISTES), None); VERSION = next((a for a in A if a in VERSIONS), None)
    if "controle" in A: check()
    else: b.stems = stems; b.build(ROOT / f"out/son-3d{'-' + (VERSION or PISTE) if VERSION or PISTE else ''}.wav")
