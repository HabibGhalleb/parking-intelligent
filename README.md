# Parking intelligent – pointage par plaque tunisienne

Application Python/Tkinter : détection de voiture (YOLOv8), localisation et lecture de la
plaque tunisienne (OpenCV + EasyOCR), pointage entrée/sortie dans SQLite et calcul de la durée.

## Installation
```bash
python -m venv venv
source venv/Scripts/activate      # Git Bash (Windows)
pip install -r requirements.txt
python main.py
```

## Utilisation
1. « Ouvrir la caméra » (ou « Charger une image… » pour tester avec une photo).
2. Choisir **Entrée** ou **Sortie**.
3. « Capturer et analyser » : rectangle vert = voiture, rectangle rouge = plaque.
4. Corriger le numéro si besoin, puis « Valider le pointage »
   (ou cocher « Pointage automatique »).

## Structure
| Fichier | Rôle |
|---|---|
| `detecteur.py` | Fonctionnalité 1 – détection de la voiture |
| `plaque.py` | Fonctionnalité 2 – localisation, amélioration, OCR |
| `database.py` | Fonctionnalité 3 – pointage et durée (SQLite) |
| `gui.py` / `main.py` | Interface Tkinter |
