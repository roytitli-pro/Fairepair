"""Modèle : gestion des comptes (inscription, connexion, mot secret, profil, rôle réparateur)."""
from datetime import datetime, timedelta

from core import db
from core.helpers import hash_password, verify_password
import config

MAX_TENTATIVES = 5
DUREE_BLOCAGE_MINUTES = 15
MAX_TENTATIVES_SECRET = 3
DUREE_BLOCAGE_MOT_SECRET_MIN = 15


def trouver(user_id):
    return db.one("SELECT * FROM utilisateur WHERE id = %s", (user_id,))


def trouver_par_email(email):
    return db.one(
        """SELECT id, prenom, nom, email, mot_de_passe, mot_secret, statut_compte,
                  tentatives_connexion, blocage_jusqua
           FROM utilisateur WHERE email = %s""",
        (email,),
    )


def email_existe(email):
    return bool(db.one("SELECT id FROM utilisateur WHERE email = %s", (email,)))


def creer_client(prenom, nom, email, mot_de_passe):
    """Crée un compte client en traçant l'acceptation des CGU (RGPD)."""
    hache = hash_password(mot_de_passe)
    with db.transaction() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO utilisateur (prenom, nom, email, mot_de_passe, cgu_acceptee_at, cgu_version)
                   VALUES (%s, %s, %s, %s, NOW(), %s)""",
                (prenom, nom, email, hache, config.CGU_VERSION),
            )
            user_id = cur.lastrowid
            cur.execute("INSERT INTO client (id_utilisateur) VALUES (%s)", (user_id,))
    return int(user_id)


def verifier_connexion(email, mot_de_passe):
    """Retourne {'ok': bool, 'message': str|None, 'user': dict|None}."""
    user = trouver_par_email(email)
    blocage = user["blocage_jusqua"] if user else None

    if blocage is not None:
        if isinstance(blocage, str):
            deblocage = datetime.strptime(blocage, "%Y-%m-%d %H:%M:%S")
        else:
            deblocage = blocage
        if datetime.now() < deblocage:
            return {
                "ok": False,
                "message": "Trop de tentatives échouées. Réessayez après " + deblocage.strftime("%H:%M") + ".",
                "user": None,
            }
        db.execute(
            "UPDATE utilisateur SET tentatives_connexion = 0, blocage_jusqua = NULL WHERE id = %s",
            (user["id"],),
        )

    if not user or not verify_password(mot_de_passe, user["mot_de_passe"]):
        if user:
            tentatives = int(user["tentatives_connexion"] or 0) + 1
            if tentatives >= MAX_TENTATIVES:
                db.execute(
                    """UPDATE utilisateur
                       SET tentatives_connexion = 0,
                           blocage_jusqua = DATE_ADD(NOW(), INTERVAL %s MINUTE)
                       WHERE id = %s""",
                    (DUREE_BLOCAGE_MINUTES, user["id"]),
                )
                return {
                    "ok": False,
                    "message": f"Trop de tentatives échouées : compte bloqué pendant {DUREE_BLOCAGE_MINUTES} minutes.",
                    "user": None,
                }
            db.execute(
                "UPDATE utilisateur SET tentatives_connexion = %s WHERE id = %s",
                (tentatives, user["id"]),
            )
        return {"ok": False, "message": "Email ou mot de passe incorrect.", "user": None}

    db.execute(
        "UPDATE utilisateur SET tentatives_connexion = 0, blocage_jusqua = NULL WHERE id = %s",
        (user["id"],),
    )
    if user.get("statut_compte") == "suspendu":
        return {
            "ok": False,
            "message": "Votre compte est suspendu. Contactez l'équipe de modération.",
            "user": None,
        }
    return {"ok": True, "message": None, "user": user}


def definir_mot_secret(user_id, mot_secret):
    db.execute(
        "UPDATE utilisateur SET mot_secret = %s WHERE id = %s",
        (hash_password(mot_secret), user_id),
    )


def blocage_secret_restant(user_id):
    """Heure de déblocage 'HH:MM' si bloqué, sinon None."""
    blocage = db.scalar("SELECT blocage_secret_jusqua FROM utilisateur WHERE id = %s", (user_id,))
    if blocage is None:
        return None
    if isinstance(blocage, str):
        deblocage = datetime.strptime(blocage, "%Y-%m-%d %H:%M:%S")
    else:
        deblocage = blocage
    return deblocage.strftime("%H:%M") if datetime.now() < deblocage else None


def _enregistrer_echec_mot_secret(user_id):
    db.execute(
        "UPDATE utilisateur SET tentatives_secret = tentatives_secret + 1 WHERE id = %s",
        (user_id,),
    )
    db.execute(
        """UPDATE utilisateur
           SET blocage_secret_jusqua = DATE_ADD(NOW(), INTERVAL %s MINUTE)
           WHERE id = %s AND tentatives_secret >= %s""",
        (DUREE_BLOCAGE_MOT_SECRET_MIN, user_id, MAX_TENTATIVES_SECRET),
    )


def _reinitialiser_echecs_secret(user_id):
    db.execute(
        "UPDATE utilisateur SET tentatives_secret = 0, blocage_secret_jusqua = NULL WHERE id = %s",
        (user_id,),
    )


def verifier_ancien_mot_secret(user_id, ancien):
    """Message d'erreur ou None si l'ancien mot secret est correct."""
    reste = blocage_secret_restant(user_id)
    if reste is not None:
        return f"Trop de tentatives échouées sur le mot secret. Réessayez après {reste}."
    ligne = db.one("SELECT mot_secret FROM utilisateur WHERE id = %s", (user_id,))
    if not ligne or ligne["mot_secret"] is None:
        return "Aucun mot secret n'est défini pour votre compte."
    if not verify_password(ancien, ligne["mot_secret"]):
        _enregistrer_echec_mot_secret(user_id)
        return "L'ancien mot secret est incorrect."
    _reinitialiser_echecs_secret(user_id)
    return None


def reinitialiser_par_mot_secret(email, mot_secret, nouveau_mot_de_passe):
    """'ok' | 'bloque' | 'echec' (message identique en cas d'échec : anti-énumération)."""
    user = trouver_par_email(email)
    if not user:
        return "echec"
    if user.get("statut_compte") == "suspendu":
        return "suspendu"
    user_id = int(user["id"])
    if blocage_secret_restant(user_id) is not None:
        return "bloque"
    if user["mot_secret"] is None or not verify_password(mot_secret, user["mot_secret"]):
        _enregistrer_echec_mot_secret(user_id)
        return "echec"
    db.execute(
        """UPDATE utilisateur
           SET mot_de_passe = %s, tentatives_connexion = 0, blocage_jusqua = NULL
           WHERE id = %s""",
        (hash_password(nouveau_mot_de_passe), user_id),
    )
    _reinitialiser_echecs_secret(user_id)
    return "ok"


def maj_profil(user_id, data):
    def nul_si_vide(k):
        return data.get(k) or None

    db.execute(
        """UPDATE utilisateur
           SET prenom = %s, nom = %s, adresse = %s, code_postal = %s, ville = %s, telephone = %s
           WHERE id = %s""",
        (
            data.get("prenom", ""), data.get("nom", ""),
            nul_si_vide("adresse"), nul_si_vide("code_postal"),
            nul_si_vide("ville"), nul_si_vide("telephone"),
            user_id,
        ),
    )


def infos_reparateur(user_id):
    return db.one("SELECT * FROM reparateur WHERE id_utilisateur = %s", (user_id,))


def devenir_reparateur(user_id, entreprise, siret, description, latitude=None, longitude=None):
    db.execute(
        """INSERT INTO reparateur (id_utilisateur, nom_entreprise, siret, description_pro, latitude, longitude)
           VALUES (%s, %s, %s, %s, %s, %s)
           ON DUPLICATE KEY UPDATE
               nom_entreprise  = VALUES(nom_entreprise),
               siret           = VALUES(siret),
               description_pro = VALUES(description_pro),
               latitude        = VALUES(latitude),
               longitude       = VALUES(longitude)""",
        (user_id, entreprise, siret, description, latitude, longitude),
    )


def maj_infos_reparateur(user_id, entreprise, siret, description, latitude=None, longitude=None):
    db.execute(
        """UPDATE reparateur
           SET nom_entreprise = %s, siret = %s, description_pro = %s,
               latitude = %s, longitude = %s
           WHERE id_utilisateur = %s""",
        (entreprise, siret, description, latitude, longitude, user_id),
    )


# ============================================================
#  Modération des comptes (cahier des charges 2.3)
# ============================================================
def roles_de(user_id):
    return [
        r for r in ("client", "reparateur", "moderateur")
        if db.one(f"SELECT 1 AS ok FROM {r} WHERE id_utilisateur = %s", (user_id,))
    ]


def tous_pour_moderation(role="", recherche=""):
    """Liste des comptes avec leurs rôles ; filtrable par rôle et par nom/email."""
    sql = """SELECT u.id, u.prenom, u.nom, u.email, u.telephone, u.ville,
                    u.date_creation, u.statut_compte,
                    (SELECT COUNT(*) FROM client c WHERE c.id_utilisateur = u.id) AS est_client,
                    (SELECT COUNT(*) FROM reparateur r WHERE r.id_utilisateur = u.id) AS est_reparateur,
                    (SELECT COUNT(*) FROM moderateur m WHERE m.id_utilisateur = u.id) AS est_moderateur,
                    (SELECT COUNT(*) FROM reservation res WHERE res.client_id = u.id) AS nb_reservations,
                    (SELECT COUNT(*) FROM service s WHERE s.reparateur_id = u.id) AS nb_services
             FROM utilisateur u
             WHERE 1 = 1"""
    params = []
    if role in ("client", "reparateur", "moderateur"):
        sql += f" AND EXISTS (SELECT 1 FROM {role} r WHERE r.id_utilisateur = u.id)"
    if recherche:
        sql += " AND (u.nom LIKE %s OR u.prenom LIKE %s OR u.email LIKE %s)"
        like = "%" + recherche + "%"
        params.extend([like, like, like])
    sql += " ORDER BY u.date_creation DESC, u.id DESC"
    return db.query(sql, params)


def suspendre(user_id):
    return db.execute(
        "UPDATE utilisateur SET statut_compte = 'suspendu' WHERE id = %s",
        (user_id,),
    )


def reactiver(user_id):
    return db.execute(
        "UPDATE utilisateur SET statut_compte = 'actif', tentatives_connexion = 0, blocage_jusqua = NULL "
        "WHERE id = %s",
        (user_id,),
    )


def supprimer(user_id):
    """Suppression en cascade (réservations, services, avis, signalements…)."""
    db.execute("DELETE FROM auth_remember WHERE user_id = %s", (user_id,))
    return db.execute("DELETE FROM utilisateur WHERE id = %s", (user_id,))
