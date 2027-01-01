# cinetic-video-bonne-annee-2027

Vidéo verticale de 15 s (1080×1920, 60 i/s) : « Merci 2026 », compte à rebours, puis « Bonne année 2027 », signée BEMPS.
Conçue avec le skill [Cinetic Studio](https://github.com/Leonxlnx/cinetic) (licence MIT, copie dans `.agents/skills/`).

**État : storyboard à valider, vidéo pas encore rendue.**

![Storyboard](docs/storyboard.png)

## Contenu
- `film.py` : le code de la vidéo
- `docs/storyboard.png` : les 10 images clés
- `audio/` : deux musiques au choix et leurs extraits de 15 s
- `CREDITS.md` : crédits à recopier lors de la publication

## Utilisation
Il faut Python 3.10+, FFmpeg et, sous Linux, `libegl1 libgl1 libgles2`.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python film.py storyboard   # refait le storyboard
.venv/bin/python film.py still 7.4    # une image fixe dans out/
.venv/bin/python film.py render       # vidéo muette dans out/
```
