"""Bande-son : Fanfare for Space + bruitages CC0 (audio/sfx) cales sur les gestes de cameleon.py."""
import subprocess
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
import cameleon as cam

ROOT, SR, DUR = Path(__file__).resolve().parent, 48000, 15.0
N = int(DUR * SR); T = np.arange(N) / SR
MUSIC, START = ROOT / "audio/Fanfare for Space.mp3", 30.93   # le grand accord (39,93 s) tombe a 9,00 s

# geste, son, repere dans le son (s), instant vise dans la video (s), niveau, x a l'ecran, vitesse
CUES = [
    ("la poussiere dessine le BF", "shimmer-880771", 0, .10, .10, 540, 1),
    ("le BF descend", "swoosh-507466", .291, 1.40, .16, 540, 1),
    ("Merci 2026 s'ecrit", "shimmer-879797", 0, 1.85, .09, 540, 1),
    ("le cameleon apparait", "pop-824189", .173, cam.T_IN + .10, .24, 330, 1),
    ("la bouche s'ouvre", "pop-394357", .116, 8.64, .14, 430, 1),
    ("la langue part", "swoosh-60004", .083, 8.965, .42, 600, 1),
    ("elle colle au 6", "splat-445109", .036, cam.T_HIT + .01, .55, 800, 1),
    ("elle ramene le 6", "slurp-445974", .400, cam.T_GULP - .02, .42, 560, 1),
    ("il avale", "gulp-449868", .119, 9.57, .46, 400, 1),
    ("il saute", "jump-383240", .215, cam.T_JUMP + .16, .34, 340, 1),
    ("il tombe", "fall-395443", 1.85, cam.T_LAND - .03, .22, 540, 3.0),
    ("il atterrit sur le BF", "thud-584442", .538, cam.T_LAND + .01, .90, 580, 1),
    ("zoom sur la tete", "whoosh-558827", .802, 13.45, .60, 540, 1),
    ("clin d'oeil", "wink-882268", .004, cam.T_WINK + .05, .34, 560, 1),
]
BOOMS = [("boom-376660", .171), ("boom-167242", .119), ("boom-422079", .004)]

def decode(f, speed=1, extra=()):
    af = ["-af", f"atempo={speed}"] if speed != 1 else []
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", *extra, "-i", str(f), *af, "-ac", "1" if not extra else "2", "-ar", str(SR),
                                         "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float)

def sfx(name, speed=1):
    x = sosfilt(butter(2, 70, "high", fs=SR, output="sos"), decode(ROOT / f"audio/sfx/{name}.mp3", speed))
    e = np.sqrt(np.convolve(x * x, np.ones(480) / 480, "same")); x = x / e.max() * .5
    k = min(len(x), 480); x[-k:] *= np.linspace(1, 0, k); return x

def put(bus, x, mark, at, gain, px):
    i = round((at - mark) * SR)
    if i < 0: x, i = x[-i:], 0
    x = x[:N - i]; p = (.25 + .5 * px / 1080) * np.pi / 2
    bus[i:i + len(x)] += gain * 1.41 * np.c_[x * np.cos(p), x * np.sin(p)]

def tick(f):
    t = np.arange(int(.35 * SR)) / SR
    return (np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t * 20) * np.clip(t / .001, 0, 1)

def stems():
    m = decode(MUSIC, extra=("-ss", str(START), "-t", str(DUR))).reshape(-1, 2)[:N]; music = np.zeros((N, 2)); music[:len(m)] = m
    duck = np.interp(T, [0, .25, 9.10, 9.16, 9.62, 9.85, 10.40, 10.44, 10.60, 10.8, 12.9, 14.0, 14.15, 14.95, 15],
                        [0, 1, 1, .42, .42, .9, .9, .6, .6, 1, 1, .6, .28, 0, 0])
    music *= duck[:, None]; fx = np.zeros((N, 2))
    for at in (5, 6, 7): put(fx, tick(880), 0, at, .11, 540)
    for _, name, mark, at, gain, px, v in CUES: put(fx, sfx(name, v), mark / v, at, gain, px)
    from film import world
    for i, (t0, x, y, v, *_r) in enumerate(world()["shots"]):
        name, mark = BOOMS[i % 3]; put(fx, sfx(name), mark, t0 + .01, .20 * float(np.abs(v).max()) / 900, x)
    fx *= np.clip((DUR - T) / .1, 0, 1)[:, None]
    return music, fx

def build(out):
    music, fx = stems(); mix = music + fx; out = Path(out); out.parent.mkdir(exist_ok=True)
    tmp = out.with_suffix(".brut.wav"); wavfile.write(tmp, SR, (mix / max(1, np.abs(mix).max()) * .9).astype(np.float32))
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(tmp), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    lufs = float(log.rsplit("I:", 1)[1].split()[0])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af", f"volume={-14.5 - lufs}dB,aresample=192000,alimiter=limit=0.78:level=0,aresample=48000",
                    "-c:a", "pcm_s24le", str(out)], check=True)
    tmp.unlink()
