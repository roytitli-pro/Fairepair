"""Modèle : paiements (simulés) des réservations."""
from core import db


def existe_pour_reservation(reservation_id):
    return bool(db.one("SELECT id FROM paiement WHERE reservation_id = %s", (reservation_id,)))


def creer(montant, moyen, reservation_id):
    db.execute(
        """INSERT INTO paiement (montant, moyen_paiement, statut, reservation_id)
           VALUES (%s, %s, 'valide', %s)""",
        (montant, moyen, reservation_id),
    )
