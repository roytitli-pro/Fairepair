"""Modèle : signalements de problèmes envoyés par les clients."""
from core import db

_ORDRE = "ORDER BY FIELD(sg.statut, 'ouvert', 'en_cours', 'resolu', 'rejete'), sg.date_signalement DESC"


def creer(reservation_id, client_id, motif, description):
    db.execute(
        """INSERT INTO signalement (motif, description, statut, reservation_id, client_id)
           VALUES (%s, %s, 'ouvert', %s, %s)""",
        (motif, description, reservation_id, client_id),
    )


def tous_avec_infos():
    return db.query(
        f"""SELECT sg.id, sg.motif, sg.description, sg.statut, sg.date_signalement,
                   sg.reponse, sg.date_reponse,
                   u.prenom AS cli_prenom, u.nom AS cli_nom, u.email AS cli_email,
                   s.titre AS service_titre,
                   ur.prenom AS rep_prenom, ur.nom AS rep_nom
            FROM signalement sg
            INNER JOIN reservation r ON r.id = sg.reservation_id
            INNER JOIN service s ON s.id = r.service_id
            INNER JOIN utilisateur u ON u.id = sg.client_id
            INNER JOIN reparateur rep ON rep.id_utilisateur = s.reparateur_id
            INNER JOIN utilisateur ur ON ur.id = rep.id_utilisateur
            {_ORDRE}"""
    )


def dernier_apercu():
    return db.query(
        f"""SELECT sg.id, sg.motif, sg.statut, sg.date_signalement,
                   u.prenom AS cli_prenom, u.nom AS cli_nom,
                   s.titre AS service_titre
            FROM signalement sg
            INNER JOIN reservation r ON r.id = sg.reservation_id
            INNER JOIN service s ON s.id = r.service_id
            INNER JOIN utilisateur u ON u.id = sg.client_id
            {_ORDRE}
            LIMIT 5"""
    )


def trouver_detail(signalement_id):
    return db.one(
        """SELECT sg.*,
                  u.prenom AS cli_prenom, u.nom AS cli_nom, u.email AS cli_email, u.telephone AS cli_tel,
                  s.titre AS service_titre, s.tarif,
                  r.adresse_intervention, r.date_intervention, r.statut AS reservation_statut,
                  ur.prenom AS rep_prenom, ur.nom AS rep_nom
           FROM signalement sg
           INNER JOIN reservation r ON r.id = sg.reservation_id
           INNER JOIN service s ON s.id = r.service_id
           INNER JOIN utilisateur u ON u.id = sg.client_id
           INNER JOIN reparateur rep ON rep.id_utilisateur = s.reparateur_id
           INNER JOIN utilisateur ur ON ur.id = rep.id_utilisateur
           WHERE sg.id = %s""",
        (signalement_id,),
    )


def changer_statut(signalement_id, statut, moderateur_id, reponse=None):
    """Change le statut et enregistre la réponse du modérateur si fournie."""
    reponse = (reponse or "").strip()
    if reponse:
        db.execute(
            """UPDATE signalement
               SET statut = %s, moderateur_id = %s,
                   reponse = %s, date_reponse = NOW()
               WHERE id = %s""",
            (statut, moderateur_id, reponse, signalement_id),
        )
    else:
        db.execute(
            "UPDATE signalement SET statut = %s, moderateur_id = %s WHERE id = %s",
            (statut, moderateur_id, signalement_id),
        )
