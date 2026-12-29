"""Modèle : devis (estimations proposées par le réparateur, acceptées/refusées par le client)."""
from core import db


def creer(reservation_id, description, main_oeuvre, cout_pieces, delai_jours, remarque):
    db.execute(
        """INSERT INTO devis
              (reservation_id, description_intervention, main_oeuvre, cout_pieces, delai_jours, remarque)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (reservation_id, description, main_oeuvre, cout_pieces, delai_jours, remarque),
    )


def pour_reservation(reservation_id):
    return db.one(
        """SELECT d.*, (d.main_oeuvre + d.cout_pieces) AS total
           FROM devis d
           WHERE d.reservation_id = %s""",
        (reservation_id,),
    )


def mes_devis(reparateur_id):
    return db.query(
        """SELECT d.id, d.reservation_id, d.statut, d.description_intervention,
                  d.main_oeuvre, d.cout_pieces, (d.main_oeuvre + d.cout_pieces) AS total,
                  d.delai_jours, d.remarque, d.date_creation,
                  r.adresse_intervention, r.date_intervention, r.statut AS reservation_statut,
                  s.titre AS service_titre, s.tarif,
                  u.prenom AS client_prenom, u.nom AS client_nom, u.telephone AS client_tel
           FROM devis d
           INNER JOIN reservation r ON r.id = d.reservation_id
           INNER JOIN service s ON s.id = r.service_id AND s.reparateur_id = %s
           INNER JOIN utilisateur u ON u.id = r.client_id
           ORDER BY d.date_creation DESC""",
        (reparateur_id,),
    )


def liste_pour_client(client_id):
    return db.query(
        """SELECT d.id, d.reservation_id, d.statut, d.description_intervention,
                  d.main_oeuvre, d.cout_pieces, (d.main_oeuvre + d.cout_pieces) AS total,
                  d.delai_jours, d.remarque, d.date_creation,
                  r.date_intervention, r.adresse_intervention, r.statut AS reservation_statut,
                  s.titre AS service_titre,
                  u.prenom AS reparateur_prenom, u.nom AS reparateur_nom,
                  rep.nom_entreprise
           FROM devis d
           INNER JOIN reservation r ON r.id = d.reservation_id AND r.client_id = %s
           INNER JOIN service s ON s.id = r.service_id
           INNER JOIN reparateur rep ON rep.id_utilisateur = s.reparateur_id
           INNER JOIN utilisateur u ON u.id = rep.id_utilisateur
           ORDER BY d.date_creation DESC""",
        (client_id,),
    )


def trouver(devis_id):
    return db.one(
        """SELECT d.*, (d.main_oeuvre + d.cout_pieces) AS total
           FROM devis d
           WHERE d.id = %s""",
        (devis_id,),
    )


def accepte_pour_reservation(reservation_id):
    return db.scalar("SELECT statut FROM devis WHERE reservation_id = %s", (reservation_id,)) == "accepte"


def existe_pour_reservation(reservation_id):
    return bool(db.one("SELECT id FROM devis WHERE reservation_id = %s", (reservation_id,)))


def _repondre(devis_id, statut):
    with db.get().cursor() as cur:
        cur.execute(
            "UPDATE devis SET statut = %s WHERE id = %s AND statut = 'en_attente'",
            (statut, devis_id),
        )
        return cur.rowcount > 0


def accepter(devis_id):
    return _repondre(devis_id, "accepte")


def refuser(devis_id):
    return _repondre(devis_id, "refuse")
