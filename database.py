"""Gestion de la base de données SQLite : pointages d'entrée et de sortie."""
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).with_name("parking.db")
FORMAT_DATE = "%Y-%m-%d %H:%M:%S"


def formater_duree(secondes: int) -> str:
    h, reste = divmod(int(secondes), 3600)
    m, s = divmod(reste, 60)
    return f"{h} h {m:02d} min {s:02d} s"


class Database:
    def __init__(self, chemin=DB_PATH):
        self.conn = sqlite3.connect(chemin)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS passages (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   plaque TEXT NOT NULL,
                   entree TEXT NOT NULL,
                   sortie TEXT,
                   duree_secondes INTEGER
               )"""
        )
        self.conn.commit()

    def _entree_ouverte(self, plaque):
        """Dernier pointage d'entrée sans sortie pour cette plaque."""
        return self.conn.execute(
            "SELECT * FROM passages WHERE plaque = ? AND sortie IS NULL "
            "ORDER BY id DESC LIMIT 1",
            (plaque,),
        ).fetchone()

    def enregistrer_entree(self, plaque):
        """Retourne (succès, message)."""
        if self._entree_ouverte(plaque):
            return False, f"{plaque} est déjà enregistré dans le parking."
        maintenant = datetime.now().strftime(FORMAT_DATE)
        self.conn.execute(
            "INSERT INTO passages (plaque, entree) VALUES (?, ?)", (plaque, maintenant)
        )
        self.conn.commit()
        return True, f"Entrée enregistrée pour {plaque} à {maintenant}."

    def enregistrer_sortie(self, plaque):
        """Retourne (succès, message)."""
        ligne = self._entree_ouverte(plaque)
        if not ligne:
            return False, f"Aucune entrée trouvée pour {plaque}."
        maintenant = datetime.now()
        entree = datetime.strptime(ligne["entree"], FORMAT_DATE)
        duree = int((maintenant - entree).total_seconds())
        self.conn.execute(
            "UPDATE passages SET sortie = ?, duree_secondes = ? WHERE id = ?",
            (maintenant.strftime(FORMAT_DATE), duree, ligne["id"]),
        )
        self.conn.commit()
        return True, f"Sortie enregistrée pour {plaque}. Durée : {formater_duree(duree)}."

    def historique(self, limite=300):
        return self.conn.execute(
            "SELECT * FROM passages ORDER BY id DESC LIMIT ?", (limite,)
        ).fetchall()
