"""Fonctionnalité 3 + interface graphique Tkinter."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import cv2
from PIL import Image, ImageTk

import plaque as module_plaque
from database import Database, formater_duree
from detecteur import DetecteurVoiture, dessiner_voiture

LARGEUR, HAUTEUR = 640, 480


class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Parking intelligent - Pointage par plaque tunisienne")
        self.db = Database()
        self.detecteur = None
        self.cap = None
        self.gele = False
        self.photo = self.photo_plaque = None

        self.mode = tk.StringVar(value="entree")
        self.auto = tk.BooleanVar(value=False)
        self.numero = tk.StringVar()
        self.statut = tk.StringVar(value="Prêt. Ouvrez la caméra ou chargez une image.")

        self._construire()
        self._rafraichir_tableau()
        self.protocol("WM_DELETE_WINDOW", self._quitter)

    # ---------- construction de l'interface ----------
    def _construire(self):
        haut = ttk.Frame(self, padding=8)
        haut.pack(fill="both", expand=True)

        self.video = ttk.Label(haut, background="black")
        self.video.grid(row=0, column=0, rowspan=2, padx=(0, 10))
        self._afficher(Image.new("RGB", (LARGEUR, HAUTEUR), "black"))

        panneau = ttk.Frame(haut)
        panneau.grid(row=0, column=1, sticky="n")

        ttk.Button(panneau, text="Ouvrir la caméra", command=self.ouvrir_camera).pack(fill="x", pady=2)
        ttk.Button(panneau, text="Charger une image…", command=self.charger_image).pack(fill="x", pady=2)
        ttk.Button(panneau, text="Capturer et analyser", command=self.capturer).pack(fill="x", pady=2)
        ttk.Button(panneau, text="Reprendre le direct", command=self.reprendre).pack(fill="x", pady=2)

        cadre_mode = ttk.LabelFrame(panneau, text="Point de passage", padding=6)
        cadre_mode.pack(fill="x", pady=8)
        ttk.Radiobutton(cadre_mode, text="Entrée", variable=self.mode, value="entree").pack(anchor="w")
        ttk.Radiobutton(cadre_mode, text="Sortie", variable=self.mode, value="sortie").pack(anchor="w")

        cadre_plaque = ttk.LabelFrame(panneau, text="Plaque détectée", padding=6)
        cadre_plaque.pack(fill="x")
        self.vignette = ttk.Label(cadre_plaque)
        self.vignette.pack()
        ttk.Entry(cadre_plaque, textvariable=self.numero, font=("Arial", 16), justify="center",
                  width=14).pack(pady=4)
        ttk.Label(cadre_plaque, text="(modifiable en cas d'erreur de l'OCR)",
                  font=("Arial", 8)).pack()

        ttk.Checkbutton(panneau, text="Pointage automatique après lecture",
                        variable=self.auto).pack(anchor="w", pady=6)
        ttk.Button(panneau, text="Valider le pointage", command=self.valider).pack(fill="x")

        ttk.Label(self, textvariable=self.statut, relief="sunken", anchor="w",
                  padding=4).pack(fill="x", side="bottom")

        colonnes = ("plaque", "entree", "sortie", "duree")
        titres = ("Plaque", "Entrée", "Sortie", "Durée")
        self.tableau = ttk.Treeview(self, columns=colonnes, show="headings", height=8)
        for col, titre in zip(colonnes, titres):
            self.tableau.heading(col, text=titre)
            self.tableau.column(col, width=160, anchor="center")
        self.tableau.pack(fill="x", padx=8, pady=(0, 8), side="bottom")

    # ---------- caméra ----------
    def ouvrir_camera(self):
        if self.cap is not None:
            return
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            self.cap = None
            messagebox.showerror("Caméra", "Impossible d'ouvrir la caméra.")
            return
        self.gele = False
        self.statut.set("Caméra ouverte.")
        self._boucle()

    def _boucle(self):
        if self.cap is None:
            return
        ok, frame = self.cap.read()
        if ok:
            self.frame = frame
            if not self.gele:
                self._afficher(self._vers_pil(frame))
        self.after(30, self._boucle)

    def reprendre(self):
        self.gele = False

    def capturer(self):
        if self.cap is None or getattr(self, "frame", None) is None:
            messagebox.showinfo("Capture", "Ouvrez d'abord la caméra (ou chargez une image).")
            return
        self.analyser(self.frame.copy())

    def charger_image(self):
        chemin = filedialog.askopenfilename(filetypes=[("Images", "*.jpg *.jpeg *.png *.bmp")])
        if chemin:
            image = cv2.imread(chemin)
            if image is None:
                messagebox.showerror("Image", "Fichier illisible.")
                return
            self.analyser(image)

    # ---------- analyse : détection voiture + lecture plaque ----------
    def analyser(self, image):
        self.statut.set("Analyse en cours… (le premier lancement charge les modèles)")
        self.update_idletasks()
        try:
            if self.detecteur is None:
                self.detecteur = DetecteurVoiture()
            boites = self.detecteur.detecter(image)
            if not boites:
                self.gele = True
                self._afficher(self._vers_pil(image))
                self.numero.set("")
                self.statut.set("Aucune voiture détectée.")
                return

            boite = boites[0]
            x1, y1, x2, y2, _ = boite
            voiture = image[max(y1, 0):y2, max(x1, 0):x2]
            zone, (px, py, pw, ph) = module_plaque.localiser_plaque(voiture)
            amelioree = module_plaque.ameliorer(zone)
            numero, brut = module_plaque.lire_plaque(amelioree)

            dessiner_voiture(image, boite)
            cv2.rectangle(image, (x1 + px, y1 + py), (x1 + px + pw, y1 + py + ph), (0, 0, 255), 2)
            self.gele = True
            self._afficher(self._vers_pil(image))
            self._afficher_vignette(amelioree)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Erreur d'analyse", str(e))
            self.statut.set("Erreur pendant l'analyse.")
            return

        self.numero.set(numero)
        if not numero:
            self.statut.set(f"Plaque illisible (OCR : « {brut} »). Corrigez le numéro à la main.")
        else:
            self.statut.set(f"Plaque détectée : {numero}")
            if self.auto.get():
                self.valider()

    # ---------- pointage ----------
    def valider(self):
        plaque = " ".join(self.numero.get().split()).upper()
        if not plaque:
            messagebox.showwarning("Pointage", "Aucun numéro de plaque.")
            return
        if self.mode.get() == "entree":
            ok, msg = self.db.enregistrer_entree(plaque)
        else:
            ok, msg = self.db.enregistrer_sortie(plaque)
        self.statut.set(msg)
        (messagebox.showinfo if ok else messagebox.showwarning)("Pointage", msg)
        self._rafraichir_tableau()

    def _rafraichir_tableau(self):
        self.tableau.delete(*self.tableau.get_children())
        for l in self.db.historique():
            duree = formater_duree(l["duree_secondes"]) if l["duree_secondes"] is not None else "—"
            self.tableau.insert("", "end", values=(l["plaque"], l["entree"], l["sortie"] or "— (présent)", duree))

    # ---------- utilitaires d'affichage ----------
    @staticmethod
    def _vers_pil(bgr):
        return Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))

    def _afficher(self, pil):
        pil.thumbnail((LARGEUR, HAUTEUR))
        self.photo = ImageTk.PhotoImage(pil)
        self.video.configure(image=self.photo)

    def _afficher_vignette(self, gris):
        pil = Image.fromarray(gris)
        pil.thumbnail((260, 80))
        self.photo_plaque = ImageTk.PhotoImage(pil)
        self.vignette.configure(image=self.photo_plaque)

    def _quitter(self):
        if self.cap is not None:
            self.cap.release()
        self.db.conn.close()
        self.destroy()
