"""Fonctionnalité 1 : détection de la voiture (YOLOv8, classes COCO)."""
import cv2

CLASSES_VEHICULES = {2: "voiture", 7: "camion"}  # ids COCO


class DetecteurVoiture:
    def __init__(self, modele="yolov8n.pt", confiance=0.4):
        from ultralytics import YOLO  # import tardif : chargement lourd

        self.modele = YOLO(modele)  # téléchargé automatiquement au 1er lancement
        self.confiance = confiance

    def detecter(self, image):
        """Retourne la liste des boîtes (x1, y1, x2, y2, confiance), la plus grande d'abord."""
        resultats = self.modele(image, verbose=False, conf=self.confiance)[0]
        boites = []
        for b in resultats.boxes:
            if int(b.cls[0]) in CLASSES_VEHICULES:
                x1, y1, x2, y2 = map(int, b.xyxy[0].tolist())
                boites.append((x1, y1, x2, y2, float(b.conf[0])))
        boites.sort(key=lambda t: (t[2] - t[0]) * (t[3] - t[1]), reverse=True)
        return boites


def dessiner_voiture(image, boite):
    x1, y1, x2, y2, conf = boite
    cv2.rectangle(image, (x1, y1), (x2, y2), (0, 200, 0), 3)
    cv2.putText(image, f"Voiture {conf:.0%}", (x1, max(y1 - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 200, 0), 2)
    return image
