# cinetic-video-bonne-annee-2027

Vidéo verticale de 15 s (1080×1920, 60 i/s) : « Merci 2026 », compte à rebours, un caméléon avale le 6 pour révéler 2027, puis fait un clin d'œil. Thème noir profond, orange (#F97316) et blanc.
Conçue avec le skill [Cinetic Studio](https://github.com/Leonxlnx/cinetic) (licence MIT, copie dans `.agents/skills/`).

**[Voir ou télécharger la vidéo](bonne-annee-2027.mp4)** (bouton « Download raw file » sur GitHub)

![Storyboard](docs/storyboard.png)

## Contenu
- `bonne-annee-2027.mp4` : la vidéo finale
- `film.py` : le code de l'image
- `bande_son.py` : le code du son
- `docs/storyboard.png` : les 12 images clés
- `cameleon.py` : l'animation du caméléon (langue, saut, clin d'œil)
- `3d/` : la version 3D néon en préparation (Blender), storyboard dans `docs/storyboard-3d.png`
- `assets/` : le caméléon et le BF, en images séparées
- `audio/` : la musique utilisée (« Fanfare for Space »), l'alternative, leurs extraits et les bruitages (`sfx/`)
- `CREDITS.md` : crédits à recopier lors de la publication

## Utilisation
Il faut Python 3.10+, FFmpeg et, sous Linux, `libegl1 libgl1 libgles2`.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python film.py storyboard   # refait le storyboard
.venv/bin/python film.py still 7.4    # une image fixe dans out/
.venv/bin/python film.py final        # vidéo complète avec le son (environ 5 min)
.venv/bin/python film.py son          # refait seulement le son
```
