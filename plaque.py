"""Fonctionnalité 2 : localisation, amélioration et lecture (OCR) de la plaque tunisienne.

Format d'une plaque tunisienne standard : « 123 تونس 4567 » (1 à 3 chiffres,
le mot « تونس », 1 à 4 chiffres). Elle est enregistrée sous la forme « 123 TUN 4567 ».
"""
import re

import cv2
import numpy as np

_reader = None
_CHIFFRES_ARABES = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def _get_reader():
    global _reader
    if _reader is None:
        import easyocr  # import tardif : chargement lourd

        _reader = easyocr.Reader(["ar", "en"], gpu=False)
    return _reader


def localiser_plaque(image):
    """Cherche un rectangle blanc de proportions « plaque » dans l'image de la voiture.

    Retourne (zone_plaque, (x, y, w, h)) ou (None, None).
    """
    h, w = image.shape[:2]
    gris = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gris = cv2.bilateralFilter(gris, 11, 17, 17)
    bords = cv2.Canny(gris, 30, 200)
    bords = cv2.dilate(bords, np.ones((3, 3), np.uint8), iterations=1)
    contours, _ = cv2.findContours(bords, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

    meilleur, meilleur_score = None, 0.0
    for c in sorted(contours, key=cv2.contourArea, reverse=True)[:40]:
        x, y, cw, ch = cv2.boundingRect(c)
        if ch == 0:
            continue
        ratio, aire = cw / ch, cw * ch
        if not (2.0 <= ratio <= 6.5) or not (0.01 * w * h <= aire <= 0.30 * w * h):
            continue
        rectangularite = cv2.contourArea(c) / aire
        luminosite = float(np.mean(gris[y:y + ch, x:x + cw])) / 255
        score = rectangularite + luminosite
        if score > meilleur_score:
            meilleur, meilleur_score = (x, y, cw, ch), score

    if meilleur is None:  # plan B : bas-centre de la voiture
        x, y = int(0.15 * w), int(0.55 * h)
        meilleur = (x, y, int(0.70 * w), int(0.40 * h))
    x, y, cw, ch = meilleur
    return image[y:y + ch, x:x + cw].copy(), meilleur


def ameliorer(plaque):
    """Agrandissement, niveaux de gris, réduction du bruit, contraste (CLAHE)."""
    facteur = max(1.0, 500 / plaque.shape[1])
    plaque = cv2.resize(plaque, None, fx=facteur, fy=facteur, interpolation=cv2.INTER_CUBIC)
    gris = cv2.cvtColor(plaque, cv2.COLOR_BGR2GRAY)
    gris = cv2.bilateralFilter(gris, 9, 75, 75)
    gris = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gris)
    return gris


def normaliser(texte):
    """Extrait « 123 TUN 4567 » du texte brut de l'OCR (chaîne vide si échec)."""
    nombres = re.findall(r"\d+", texte.translate(_CHIFFRES_ARABES))
    if len(nombres) >= 2:
        return f"{nombres[0][:3]} TUN {nombres[-1][-4:]}"
    return ""


def lire_plaque(image_amelioree):
    """OCR de la zone améliorée. Retourne (numéro normalisé, texte brut)."""
    morceaux = _get_reader().readtext(image_amelioree, detail=0, paragraph=False)
    brut = " ".join(morceaux)
    return normaliser(brut), brut
