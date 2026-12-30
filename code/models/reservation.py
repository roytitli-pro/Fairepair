"""Modèle : réservations (création, annulation, listes par rôle, gains)."""
from core import db


def creer(client_id, service_id, adresse, date):
    db.execute(
        """INSERT INTO reservation (adresse_intervention, date_intervention, statut, client_id, service_id)
           VALUES (%s, %s, 'en_attente', %s, %s)""",
        (adresse, date, client_id, service_id),
    )


def mes_reservations(client_id):
    return db.query(
        """SELECT r.id, r.adresse_intervention, r.date_intervention, r.statut,
                  s.titre, s.tarif,
                  p.id AS paiement_id, p.statut AS paiement_statut,
                  a.id AS avis_id
           FROM reservation r
           INNER JOIN service s ON s.id = r.service_id
           LEFT JOIN paiement p ON p.reservation_id = r.id
           LEFT JOIN avis a ON a.reservation_id = r.id
           WHERE r.client_id = %s
           ORDER BY r.date_intervention DESC""",
        (client_id,),
    )


def appartenant_a_client(reservation_id, client_id, statut="en_attente"):
    """Réservation modifiable par son client (cahier des charges 2.1)."""
    return db.one(
        """SELECT r.*, s.titre AS service_titre
           FROM reservation r
           INNER JOIN service s ON s.id = r.service_id
           WHERE r.id = %s AND r.client_id = %s AND r.statut = %s""",
        (reservation_id, client_id, statut),
    )


def modifier(reservation_id, client_id, adresse, date):
    with db.get().cursor() as cur:
        cur.execute(
            """UPDATE reservation
               SET adresse_intervention = %s, date_intervention = %s
               WHERE id = %s AND client_id = %s AND statut = 'en_attente'""",
            (adresse, date, reservation_id, client_id),
        )
        return cur.rowcount > 0


def annuler(reservation_id, client_id):
    with db.get().cursor() as cur:
        cur.execute(
            """UPDATE reservation SET statut = 'annulee'
               WHERE id = %s AND client_id = %s AND statut = 'en_attente'""",
            (reservation_id, client_id),
        )
        return cur.rowcount > 0


def pouvoir_payer(reservation_id, client_id):
    return db.one(
        """SELECT r.id, r.statut, s.titre, s.tarif
           FROM reservation r
           INNER JOIN service s ON s.id = r.service_id
           WHERE r.id = %s AND r.client_id = %s AND r.statut <> 'annulee'""",
        (reservation_id, client_id),
    )


def pouvoir_avis(reservation_id, client_id):
    return db.one(
        """SELECT r.id, r.statut, s.titre
           FROM reservation r
           INNER JOIN service s ON s.id = r.service_id
           WHERE r.id = %s AND r.client_id = %s AND r.statut = 'terminee'""",
        (reservation_id, client_id),
    )


def appartenant_a(reservation_id, reparateur_id):
    return db.one(
        """SELECT r.*, s.titre AS service_titre, s.tarif,
                  u.prenom AS client_prenom, u.nom AS client_nom, u.telephone AS client_tel
           FROM reservation r
           INNER JOIN service s ON s.id = r.service_id AND s.reparateur_id = %s
           INNER JOIN utilisateur u ON u.id = r.client_id
           WHERE r.id = %s""",
        (reparateur_id, reservation_id),
    )


def pouvoir_signalement(reservation_id, client_id):
    return db.one(
        """SELECT r.id, s.titre
           FROM reservation r
           INNER JOIN service s ON s.id = r.service_id
           WHERE r.id = %s AND r.client_id = %s""",
        (reservation_id, client_id),
    )


def changer_statut(reservation_id, reparateur_id, nouveau_statut):
    with db.get().cursor() as cur:
        cur.execute(
            """UPDATE reservation r
               INNER JOIN service s ON s.id = r.service_id AND s.reparateur_id = %s
               SET r.statut = %s
               WHERE r.id = %s""",
            (reparateur_id, nouveau_statut, reservation_id),
        )
        return cur.rowcount > 0


def _requete(reparateur_id, where, order="ASC"):
    return db.query(
        f"""SELECT r.id, r.adresse_intervention, r.date_intervention, r.date_creation, r.statut,
                   s.titre AS service_titre, s.tarif,
                   u.prenom AS client_prenom, u.nom AS client_nom, u.telephone AS client_tel
            FROM reservation r
            INNER JOIN service s ON s.id = r.service_id AND s.reparateur_id = %s
            INNER JOIN utilisateur u ON u.id = r.client_id
            WHERE {where}
            ORDER BY r.date_intervention {order}""",
        (reparateur_id,),
    )


def en_attente(reparateur_id):
    return _requete(reparateur_id, "r.statut = 'en_attente'")


def a_venir(reparateur_id):
    return _requete(reparateur_id, "r.statut = 'confirmee' AND r.date_intervention >= NOW()")


def historique(reparateur_id):
    return _requete(
        reparateur_id,
        "r.statut IN ('terminee', 'annulee') OR (r.statut = 'confirmee' AND r.date_intervention < NOW())",
        "DESC",
    )


def stats_terminees(reparateur_id):
    return db.one(
        """SELECT COUNT(*) AS nb_terminees, COALESCE(SUM(s.tarif), 0) AS ca
           FROM reservation r
           INNER JOIN service s ON s.id = r.service_id AND s.reparateur_id = %s
           WHERE r.statut = 'terminee'""",
        (reparateur_id,),
    )


def stats_paiements(reparateur_id):
    return db.one(
        """SELECT COUNT(*) AS nb_paiements, COALESCE(SUM(p.montant), 0) AS encaisse
           FROM paiement p
           INNER JOIN reservation r ON r.id = p.reservation_id
           INNER JOIN service s ON s.id = r.service_id AND s.reparateur_id = %s
           WHERE p.statut = 'valide'""",
        (reparateur_id,),
    )


def nb_en_attente(reparateur_id):
    return int(db.scalar(
        """SELECT COUNT(*) AS nb FROM reservation r
           INNER JOIN service s ON s.id = r.service_id AND s.reparateur_id = %s
           WHERE r.statut = 'en_attente'""",
        (reparateur_id,),
    ))


def detail_gains(reparateur_id):
    return db.query(
        """SELECT r.id, r.date_intervention, r.statut, r.adresse_intervention,
                  s.titre AS service_titre, s.tarif,
                  u.prenom AS client_prenom, u.nom AS client_nom,
                  p.statut AS paiement_statut, p.montant AS paiement_montant,
                  p.moyen_paiement AS paiement_moyen
           FROM reservation r
           INNER JOIN service s ON s.id = r.service_id AND s.reparateur_id = %s
           INNER JOIN utilisateur u ON u.id = r.client_id
           LEFT JOIN paiement p ON p.reservation_id = r.id
           WHERE r.statut IN ('terminee', 'confirmee')
           ORDER BY r.date_intervention DESC
           LIMIT 100""",
        (reparateur_id,),
    )
