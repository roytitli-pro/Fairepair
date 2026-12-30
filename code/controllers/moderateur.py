"""Espace modération : statistiques, comptes, services, signalements, avis."""
from core import auth, db, helpers as h
from models import avis, service, signalement, utilisateur
from controllers import base as c

STATUTS_VALIDES = ["ouvert", "en_cours", "resolu", "rejete"]
ROLES_VALIDES = ["", "client", "reparateur", "moderateur"]


def accueil():
    redir = auth.require_moderateur()
    if redir:
        return redir

    return c.render(
        "moderateur/accueil",
        {
            "nbUtilisateurs": db.scalar("SELECT COUNT(*) FROM utilisateur"),
            "nbSuspendus": db.scalar("SELECT COUNT(*) FROM utilisateur WHERE statut_compte = 'suspendu'"),
            "nbClients": db.scalar("SELECT COUNT(*) FROM client"),
            "nbReparateurs": db.scalar("SELECT COUNT(*) FROM reparateur"),
            "nbServices": db.scalar("SELECT COUNT(*) FROM service"),
            "nbReservations": db.scalar("SELECT COUNT(*) FROM reservation"),
            "nbSignalementsOuverts": db.scalar("SELECT COUNT(*) FROM signalement WHERE statut IN ('ouvert', 'en_cours')"),
            "nbAvisAModerer": db.scalar("SELECT COUNT(*) FROM avis WHERE moderateur_id IS NULL"),
            "derniersSignalements": signalement.dernier_apercu(),
        },
        "Tableau de bord modérateur",
        "sidebar",
    )


# ============================================================
#  Gestion des comptes utilisateurs (2.3)
# ============================================================
def utilisateurs():
    redir = auth.require_moderateur()
    if redir:
        return redir

    role = c.post("role") if c.is_post() else c.get("role", "")
    if role not in ROLES_VALIDES:
        role = ""
    recherche = (c.post("recherche") if c.is_post() else c.get("q", "")).strip()

    return c.render(
        "moderateur/utilisateurs",
        {
            "utilisateurs": utilisateur.tous_pour_moderation(role, recherche),
            "roleFiltre": role,
            "recherche": recherche,
        },
        "Gestion des comptes",
        "sidebar",
    )


def utilisateur_action():
    redir = auth.require_moderateur()
    if redir:
        return redir

    action = c.post("action")
    try:
        cible_id = int(c.post("utilisateur_id"))
    except ValueError:
        cible_id = 0

    cible = utilisateur.trouver(cible_id)
    if not cible:
        c.flash("error", "Compte introuvable.")
        return c.redirect("moderateurUtilisateurs")

    if cible_id == auth.id():
        c.flash("error", "Vous ne pouvez pas agir sur votre propre compte.")
        return c.redirect("moderateurUtilisateurs")

    roles = utilisateur.roles_de(cible_id)
    if "moderateur" in roles:
        c.flash("error", "Les comptes modérateurs ne peuvent pas être suspendus ou supprimés.")
        return c.redirect("moderateurUtilisateurs")

    if action == "suspendre":
        utilisateur.suspendre(cible_id)
        c.flash("success", "Le compte de " + cible["prenom"] + " " + cible["nom"] + " a été suspendu.")
    elif action == "reactiver":
        utilisateur.reactiver(cible_id)
        c.flash("success", "Le compte de " + cible["prenom"] + " " + cible["nom"] + " a été réactivé.")
    elif action == "supprimer":
        utilisateur.supprimer(cible_id)
        c.flash("success", "Le compte a été supprimé.")
    else:
        c.flash("error", "Action inconnue.")
    return c.redirect("moderateurUtilisateurs")


# ============================================================
#  Supervision des services (2.3)
# ============================================================
def services():
    redir = auth.require_moderateur()
    if redir:
        return redir

    if c.is_post() and c.post("action") == "supprimer":
        try:
            service_id = int(c.post("service_id"))
        except ValueError:
            service_id = 0
        supprime = service.supprimer_par_moderateur(service_id)
        if supprime:
            h.supprimer_fichier_upload(supprime.get("image"))
            c.flash("success", "Le service « " + supprime["titre"] + " » a été retiré.")
        else:
            c.flash("error", "Service introuvable.")
        return c.redirect("moderateurServices")

    return c.render(
        "moderateur/services",
        {"services": service.tous_pour_moderation()},
        "Supervision des services",
        "sidebar",
    )


# ============================================================
#  Traitement des signalements (2.3)
# ============================================================
def signalements():
    redir = auth.require_moderateur()
    if redir:
        return redir
    return c.render(
        "moderateur/signalements",
        {"signalements": signalement.tous_avec_infos()},
        "Signalements",
        "sidebar",
    )


def signalement_detail():
    redir = auth.require_moderateur()
    if redir:
        return redir

    signalement_id = c.param_int("id")
    sg = signalement.trouver_detail(signalement_id)
    if not sg:
        h.set_flash("error", "Signalement introuvable.")
        return c.redirect("signalements")

    errors = []
    if c.is_post():
        nouveau_statut = c.post("statut")
        reponse = c.post("reponse").strip()
        if nouveau_statut not in STATUTS_VALIDES:
            errors.append("Statut invalide.")
        else:
            signalement.changer_statut(signalement_id, nouveau_statut, auth.id(), reponse)
            c.flash("success", "Signalement mis à jour (statut : " + nouveau_statut + ").")
            return c.redirect("signalements")

    return c.render(
        "moderateur/signalement_detail",
        {"signalement": sg, "statutsValides": STATUTS_VALIDES, "errors": errors},
        "Signalement #" + str(sg["id"]),
        "sidebar",
    )


# ============================================================
#  Modération des avis (2.3)
# ============================================================
def avis_moderation():
    redir = auth.require_moderateur()
    if redir:
        return redir

    if c.is_post():
        action = c.post("action")
        try:
            avis_id = int(c.post("avis_id"))
        except ValueError:
            avis_id = 0
        if action == "valider":
            c.flash("success", "Avis validé." if avis.valider(avis_id, auth.id())
                    else "Impossible de valider cet avis (déjà modéré ou introuvable).")
        elif action == "masquer":
            c.flash("success", "Avis masqué." if avis.masquer(avis_id, auth.id())
                    else "Impossible de masquer cet avis.")
        elif action == "supprimer":
            avis.supprimer(avis_id)
            c.flash("success", "Avis supprimé.")
        return c.redirect("avisModeration")

    return c.render(
        "moderateur/avis_moderation",
        {"avisAModerer": avis.en_attente(), "avisModeres": avis.moderes()},
        "Modération des avis",
        "sidebar",
    )
