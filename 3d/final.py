"""Film 3D complet, avec la fin 2028. python 3d/final.py images (environ 3 h, reprend ou il s'est arrete) puis python 3d/final.py video [son.wav sortie.mp4 [crf debit_max]]."""
import subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(Path(__file__).parent))
OUT, MP4, N = ROOT / "out/final2028", ROOT / "bonne-annee-2027-VF2-3D-boule-8.mp4", 528

def images():
    import rendu as R
    OUT.mkdir(parents=True, exist_ok=True); S = R.Scene(720, 1280, 24)
    for f in range(N):
        p = OUT / f"{f:04d}.png"
        if p.exists(): continue
        z, tmp = time.time(), OUT / f"_{f:04d}.png"; S.frame(f / R.FPS, tmp); tmp.rename(p); print("IMAGE", f, round(time.time() - z, 1), flush=True)

def video(son=ROOT / "out/son-3d.wav", mp4=MP4, crf="18", debit=None):
    manque = [f for f in range(N) if not (OUT / f"{f:04d}.png").exists()]
    if manque: sys.exit(f"Il manque {len(manque)} images, la premiere est la {manque[0]} : relancer « images ».")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "24", "-i", OUT / "%04d.png", "-i", son,
        "-vf", "scale=1080:1920:flags=lanczos,unsharp=5:5:0.35:5:5:0,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,fade=t=out:st=21.3:d=0.62", "-c:v", "libx264", "-preset", "medium", "-crf", crf, *(["-maxrate", debit, "-bufsize", debit] if debit else []), "-profile:v", "high",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", "22", "-movflags", "+faststart", mp4], check=True)
    print(mp4, round(Path(mp4).stat().st_size / 1e6, 1), "Mo")

if __name__ == "__main__": {"images": images, "video": video}[sys.argv[1]](*sys.argv[2:])
