"""Données de garantie et calcul du statut (utilisé par l'agent garantie)."""
import json
import re
from datetime import date, datetime

from sav import config as C


def _charger() -> dict:
    with open(C.WARRANTY_FILE, encoding="utf-8") as f:
        return json.load(f)


def _ajouter_mois(d: date, mois: int) -> date:
    m = d.month - 1 + mois
    annee, mois_final = d.year + m // 12, m % 12 + 1
    jour = min(d.day, [31, 29 if annee % 4 == 0 and (annee % 100 or annee % 400 == 0) else 28,
                       31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mois_final - 1])
    return date(annee, mois_final, jour)


def verifier(numero_serie: str, aujourdhui: date | None = None) -> dict:
    """Retourne le statut de garantie d'un numéro de série (dictionnaire)."""
    aujourdhui = aujourdhui or date.today()
    sn = numero_serie.strip().upper()
    if not re.fullmatch(r"SN-\d+", sn):
        return {"numero_serie": numero_serie, "trouve": False, "message": "Format de numéro de série invalide (attendu : SN-1234)."}
    fiche = _charger().get(sn)
    if not fiche:
        return {"numero_serie": sn, "trouve": False, "message": "Numéro de série inconnu dans la base."}
    achat = datetime.strptime(fiche["date_achat"], "%Y-%m-%d").date()
    fin = _ajouter_mois(achat, fiche["duree_garantie_mois"])
    jours = (fin - aujourdhui).days
    return {"numero_serie": sn, "trouve": True, "produit": fiche["produit"], "client": fiche["client"],
            "date_achat": achat.isoformat(), "duree_mois": fiche["duree_garantie_mois"],
            "date_fin": fin.isoformat(), "sous_garantie": jours >= 0, "jours_restants": jours}


def resume(r: dict) -> str:
    """Texte lisible renvoyé à l'agent (le statut doit être recopié tel quel)."""
    if not r["trouve"]:
        return f"{r['numero_serie']} : {r['message']}"
    statut = (f"SOUS GARANTIE (fin le {r['date_fin']}, {r['jours_restants']} jours restants)" if r["sous_garantie"]
              else f"HORS GARANTIE (expirée le {r['date_fin']}, depuis {-r['jours_restants']} jours)")
    return (f"{r['numero_serie']} | produit : {r['produit']} | client : {r['client']} | "
            f"achat : {r['date_achat']} | durée : {r['duree_mois']} mois | STATUT : {statut}")


if __name__ == "__main__":
    import sys
    for sn in sys.argv[1:] or ["SN-1001", "SN-1002", "SN-9999"]:
        print(resume(verifier(sn)))
