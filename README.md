# Portfolio 3D — Mehdi Beghdadi

Portfolio / CV 3D interactif de **Mehdi Beghdadi**, Lead Développeur Full Stack — Intégration IA.

La chambre-bureau de Mehdi, la nuit, modélisée dans Blender et explorée au défilement (Three.js). Chaque section mène à un endroit de la pièce :

| Section | Lieu | Objets |
|---|---|---|
| Accueil | Bureau | Mehdi de dos, code et agents IA à l'écran, Axe Majeur de Cergy par la fenêtre |
| Expérience | Étagère | MyIntranet (BizLab), voiture (stage concession), pylône (RTE) |
| Compétences | Baie serveur | un tiroir par famille de compétences |
| Projets | Six niches | un objet par projet, relié à sa carte (survol et clic) |
| Parcours & contact | Coin lecture | toque et diplôme |

Mode CV classique, bouton 3D, état GitHub en direct et `prefers-reduced-motion` (vues fixes) inclus.

## Contenu

- `index.html` — la page
- `CV_Mehdi_alternance.pdf` — le CV téléchargé depuis le site
- `src/` — code de la 3D et de l'interface ; `assets/3d/` — fichiers générés
- `blender/build_scene.py` — construit la pièce ; `blender/bake.py` — cuit la lumière et exporte

## Lancer en local

La 3D doit être servie par un serveur (pas d'ouverture directe du fichier) :

```bash
npx serve .
```

## Modifier

```bash
npm i --no-save three@0.188.0 esbuild && ./build.sh        # après un changement dans src/
blender -b --python blender/build_scene.py                 # après un changement du modèle
blender -b blender/chambre.blend --python blender/bake.py -- 2048 64 "$PWD/assets/3d"
```

## Contact

- Email : beghdadimehdi95@gmail.com
- LinkedIn : https://www.linkedin.com/in/mehdi-beghdadi-ab6a04201
- GitHub : https://github.com/Yamcha95
