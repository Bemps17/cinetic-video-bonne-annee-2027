"""Bande-son : Fanfare for Space + tics et feux d'artifice synthetises (bruit filtre, aucun enregistrement)."""
import subprocess
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

ROOT, SR, DUR = Path(__file__).resolve().parent, 48000, 15.0
MUSIC, START = ROOT / "audio/Fanfare for Space.mp3", 30.93   # le grand accord (39,93 s) tombe a 9,00 s

def band(x, lo, hi): return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)

def boom(r, near):
    t = np.arange(int(1.6 * SR)) / SR
    low = np.sin(2 * np.pi * (48 * t + 5 * (1 - np.exp(-t * 18)))) * np.exp(-t * 6)
    air = band(r.normal(size=len(t)), 90, 1500) * np.exp(-t * 7) * 1.4
    cr = r.normal(size=len(t)) * (r.random(len(t)) < .0035)       # crepitement
    cr = band(cr, 2200, 9000) * np.clip((t - .25) * 4, 0, 1) * np.exp(-t * 2.2) * 5
    return (low * .8 + air + cr) * np.clip(t / .002, 0, 1) * near

def tick(f):
    t = np.arange(int(.35 * SR)) / SR
    return (np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t * 20) * np.clip(t / .001, 0, 1)

def build(out):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(START), "-t", str(DUR), "-i", str(MUSIC), "-ac", "2", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    n = int(DUR * SR); mix = np.zeros((n, 2)); m = np.frombuffer(raw, np.float32).reshape(-1, 2)[:n]; mix[:len(m)] = m
    t = np.arange(n) / SR
    mix *= (np.clip(t / .25, 0, 1) * np.cos(np.clip((t - 13.2) / 1.75, 0, 1) * np.pi / 2) ** 1.5)[:, None]
    def add(x, at, gain, pan=.5):
        i = int(at * SR); x = x[:n - i]
        mix[i:i + len(x)] += gain * np.c_[x * np.cos(pan * np.pi / 2), x * np.sin(pan * np.pi / 2)]
    for at in (5, 6, 7): add(tick(880), at, .13)
    add(tick(1320), 8.06, .17)
    from film import world
    r = np.random.default_rng(7)
    for t0, x, y, v, *_ in world()["shots"]: add(boom(r, 1), t0, .15 * float(np.abs(v).max()) / 900, .2 + .6 * x / 1080)
    mix *= np.clip((DUR - t) / .12, 0, 1)[:, None]
    tmp = Path(out).with_suffix(".brut.wav"); tmp.parent.mkdir(exist_ok=True)
    wavfile.write(tmp, SR, (mix / max(1, np.abs(mix).max()) * .9).astype(np.float32))
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(tmp), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    lufs = float(log.rsplit("I:", 1)[1].split()[0])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af", f"volume={-14.5 - lufs}dB,aresample=192000,alimiter=limit=0.78:level=0,aresample=48000",
                    "-c:a", "pcm_s24le", str(out)], check=True)
    tmp.unlink()
