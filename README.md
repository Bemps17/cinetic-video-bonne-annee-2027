# cinetic-video-bonne-annee-2027

## Version 3D néon (la plus récente)
15 s, 1080×1920, 24 i/s, Blender. Image calculée en 720×1280 puis agrandie.

**[Voir ou télécharger la vidéo 3D](bonne-annee-2027-VF-3D.mp4)** (bouton « Download raw file » sur GitHub)

![Storyboard 3D](docs/storyboard-3d.png)

## Version 2D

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
- `bonne-annee-2027-VF-3D.mp4` : la vidéo 3D finale
- `3d/` : le code de la version 3D (`anim.py` animation, `rendu.py` image, `son.py` son, `controle.py` contrôles, `export.py` fichiers Blender)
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

### Version 3D
Python 3.13 et environ 2 h de calcul sur 4 cœurs, sans carte graphique.

```sh
.venv/bin/pip install -r requirements.txt -r 3d/requirements.txt
.venv/bin/python 3d/formes.py         # fabrique les lettres
.venv/bin/python 3d/final.py images   # calcule les 360 images (reprend où il s'est arrêté)
.venv/bin/python 3d/son.py            # fabrique le son
.venv/bin/python 3d/final.py video    # assemble la vidéo
```
