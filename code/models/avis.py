"""Modèle : avis laissés par les clients sur leurs réservations terminées."""
from core import db


def existe_pour_reservation(reservation_id):
    return bool(db.one("SELECT id FROM avis WHERE reservation_id = %s", (reservation_id,)))


def creer(note, commentaire, reservation_id):
    db.execute(
        "INSERT INTO avis (note, commentaire, reservation_id) VALUES (%s, %s, %s)",
        (note, commentaire, reservation_id),
    )


def en_attente():
    return db.query(
        """SELECT a.id, a.note, a.commentaire, a.date_avis,
                  u.prenom AS cli_prenom, u.nom AS cli_nom,
                  s.titre AS service_titre
           FROM avis a
           INNER JOIN reservation r ON r.id = a.reservation_id
           INNER JOIN service s ON s.id = r.service_id
           INNER JOIN utilisateur u ON u.id = r.client_id
           WHERE a.moderateur_id IS NULL
           ORDER BY a.date_avis ASC"""
    )


def moderes():
    return db.query(
        """SELECT a.id, a.note, a.commentaire, a.date_avis, a.statut,
                  u.prenom AS cli_prenom, u.nom AS cli_nom,
                  s.titre AS service_titre,
                  um.prenom AS mod_prenom, um.nom AS mod_nom
           FROM avis a
           INNER JOIN reservation r ON r.id = a.reservation_id
           INNER JOIN service s ON s.id = r.service_id
           INNER JOIN utilisateur um ON um.id = a.moderateur_id
           WHERE a.moderateur_id IS NOT NULL
           ORDER BY a.date_avis DESC"""
    )


def publics_pour_service(service_id):
    return db.query(
        """SELECT a.note, a.commentaire, a.date_avis,
                  u.prenom AS cli_prenom
           FROM avis a
           INNER JOIN reservation r ON r.id = a.reservation_id AND r.service_id = %s
           INNER JOIN utilisateur u ON u.id = r.client_id
           WHERE a.statut = 'valide'
           ORDER BY a.date_avis DESC""",
        (service_id,),
    )


def publics_pour_reparateur(reparateur_id):
    return db.query(
        """SELECT a.note, a.commentaire, a.date_avis,
                  u.prenom AS cli_prenom, s.titre AS service_titre
           FROM avis a
           INNER JOIN reservation r ON r.id = a.reservation_id
           INNER JOIN service s ON s.id = r.service_id AND s.reparateur_id = %s
           INNER JOIN utilisateur u ON u.id = r.client_id
           WHERE a.statut = 'valide'
           ORDER BY a.date_avis DESC""",
        (reparateur_id,),
    )


def pour_reparateur(reparateur_id):
    """Tous les avis reçus sur les services du réparateur, avec leur statut de modération."""
    return db.query(
        """SELECT a.id, a.note, a.commentaire, a.date_avis, a.statut,
                  s.titre AS service_titre,
                  u.prenom AS cli_prenom, u.nom AS cli_nom
           FROM avis a
           INNER JOIN reservation r ON r.id = a.reservation_id
           INNER JOIN service s ON s.id = r.service_id AND s.reparateur_id = %s
           INNER JOIN utilisateur u ON u.id = r.client_id
           ORDER BY a.date_avis DESC""",
        (reparateur_id,),
    )


def valider(avis_id, moderateur_id):
    """Valide (ou réhabilite) un avis : il devient public."""
    with db.get().cursor() as cur:
        cur.execute(
            "UPDATE avis SET moderateur_id = %s, statut = 'valide' "
            "WHERE id = %s AND (moderateur_id IS NULL OR statut <> 'valide')",
            (moderateur_id, avis_id),
        )
        return cur.rowcount > 0


def masquer(avis_id, moderateur_id):
    """Masque un avis abusif sans le supprimer : il n'est plus public."""
    with db.get().cursor() as cur:
        cur.execute(
            "UPDATE avis SET moderateur_id = %s, statut = 'masque' "
            "WHERE id = %s AND statut <> 'masque'",
            (moderateur_id, avis_id),
        )
        return cur.rowcount > 0


def supprimer(avis_id):
    db.execute("DELETE FROM avis WHERE id = %s", (avis_id,))
