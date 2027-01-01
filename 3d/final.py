"""Film 3D complet. python 3d/final.py images (environ 2 h, reprend ou il s'est arrete) puis python 3d/final.py video."""
import subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(Path(__file__).parent))
OUT, MP4, N = ROOT / "out/final", ROOT / "bonne-annee-2027-3d.mp4", 360

def images():
    import rendu as R
    OUT.mkdir(parents=True, exist_ok=True); S = R.Scene(720, 1280, 24)
    for f in range(N):
        p = OUT / f"{f:04d}.png"
        if p.exists(): continue
        z, tmp = time.time(), OUT / f"_{f:04d}.png"; S.frame(f / R.FPS, tmp); tmp.rename(p); print("IMAGE", f, round(time.time() - z, 1), flush=True)

def video():
    manque = [f for f in range(N) if not (OUT / f"{f:04d}.png").exists()]
    if manque: sys.exit(f"Il manque {len(manque)} images, la premiere est la {manque[0]} : relancer « images ».")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "24", "-i", OUT / "%04d.png", "-i", ROOT / "out/son-3d.wav",
        "-vf", "scale=1080:1920:flags=lanczos,unsharp=5:5:0.35:5:5:0,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "22M", "-bufsize", "30M", "-profile:v", "high",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", "15", "-movflags", "+faststart", MP4], check=True)
    print(MP4, round(MP4.stat().st_size / 1e6, 1), "Mo")

if __name__ == "__main__": {"images": images, "video": video}[sys.argv[1]]()
