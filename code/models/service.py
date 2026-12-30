"""Modèle : services proposés par les réparateurs."""
from core import db


def tous_avec_reparateur():
    return db.query(
        """SELECT s.id, s.titre, s.description, s.tarif, s.rayon, s.image,
                  r.id_utilisateur AS reparateur_id,
                  u.prenom AS rep_prenom, u.nom AS rep_nom, u.ville
           FROM service s
           INNER JOIN reparateur r ON r.id_utilisateur = s.reparateur_id
           INNER JOIN utilisateur u ON u.id = r.id_utilisateur
           ORDER BY s.date_creation DESC"""
    )


def pour_reparateur(reparateur_id):
    return db.query(
        """SELECT s.id, s.titre, s.description, s.tarif, s.rayon, s.image
           FROM service s
           WHERE s.reparateur_id = %s
           ORDER BY s.date_creation DESC""",
        (reparateur_id,),
    )


def trouver(service_id):
    return db.one("SELECT * FROM service WHERE id = %s", (service_id,))


def trouver_avec_reparateur(service_id):
    return db.one(
        """SELECT s.*, u.prenom AS rep_prenom, u.nom AS rep_nom, u.ville
           FROM service s
           INNER JOIN reparateur r ON r.id_utilisateur = s.reparateur_id
           INNER JOIN utilisateur u ON u.id = r.id_utilisateur
           WHERE s.id = %s""",
        (service_id,),
    )


def stats_avis(service_id):
    return db.one(
        """SELECT AVG(a.note) AS moyenne, COUNT(a.id) AS total
           FROM avis a
           INNER JOIN reservation r ON r.id = a.reservation_id
           WHERE r.service_id = %s AND a.statut = 'valide'""",
        (service_id,),
    )


def creer(reparateur_id, titre, description, tarif, rayon, image):
    db.execute(
        """INSERT INTO service (titre, description, tarif, rayon, image, reparateur_id)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (titre, description, tarif, rayon, image, reparateur_id),
    )


def appartenant_a(service_id, reparateur_id):
    return db.one(
        "SELECT * FROM service WHERE id = %s AND reparateur_id = %s",
        (service_id, reparateur_id),
    )


def modifier(service_id, reparateur_id, titre, description, tarif, rayon, nouvelle_image):
    db.execute(
        """UPDATE service
           SET titre = %s, description = %s, tarif = %s, rayon = %s, image = COALESCE(%s, image)
           WHERE id = %s AND reparateur_id = %s""",
        (titre, description, tarif, rayon, nouvelle_image, service_id, reparateur_id),
    )


def supprimer(service_id, reparateur_id):
    service = appartenant_a(service_id, reparateur_id)
    if not service:
        return None
    db.execute(
        "DELETE FROM service WHERE id = %s AND reparateur_id = %s",
        (service_id, reparateur_id),
    )
    return service


def mes_services(reparateur_id):
    return db.query(
        """SELECT s.id, s.titre, s.description, s.tarif, s.rayon, s.image, s.date_creation,
                  (SELECT COUNT(*) FROM reservation r WHERE r.service_id = s.id) AS nb_reservations
           FROM service s
           WHERE s.reparateur_id = %s
           ORDER BY s.date_creation DESC""",
        (reparateur_id,),
    )


def tous_pour_moderation():
    """Supervision des services publiés (cahier des charges 2.3)."""
    return db.query(
        """SELECT s.id, s.titre, s.description, s.tarif, s.rayon, s.image, s.date_creation,
                  u.prenom AS rep_prenom, u.nom AS rep_nom, u.email AS rep_email,
                  (SELECT COUNT(*) FROM reservation r WHERE r.service_id = s.id) AS nb_reservations
           FROM service s
           INNER JOIN reparateur rep ON rep.id_utilisateur = s.reparateur_id
           INNER JOIN utilisateur u ON u.id = rep.id_utilisateur
           ORDER BY s.date_creation DESC"""
    )


def supprimer_par_moderateur(service_id):
    """Supprime un service abusif et renvoie la ligne (pour nettoyer son image)."""
    srv = db.one("SELECT * FROM service WHERE id = %s", (service_id,))
    if not srv:
        return None
    db.execute("DELETE FROM service WHERE id = %s", (service_id,))
    return srv
