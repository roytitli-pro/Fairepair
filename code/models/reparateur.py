"""Modèle : réparateurs (profil public, carte géographique)."""
from core import db


def profil_public(reparateur_id):
    return db.one(
        """SELECT u.id AS user_id, u.prenom, u.nom, u.ville,
                  r.nom_entreprise, r.siret, r.description_pro,
                  r.latitude, r.longitude
           FROM reparateur r
           INNER JOIN utilisateur u ON u.id = r.id_utilisateur
           WHERE r.id_utilisateur = %s""",
        (reparateur_id,),
    )


def avec_coordonnees():
    return db.query(
        """SELECT r.id_utilisateur, u.prenom, u.nom, u.ville,
                  r.nom_entreprise, r.description_pro, r.latitude, r.longitude
           FROM reparateur r
           INNER JOIN utilisateur u ON u.id = r.id_utilisateur
           WHERE r.latitude IS NOT NULL AND r.longitude IS NOT NULL
           ORDER BY u.nom, u.prenom"""
    )
