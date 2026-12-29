"""Espace modération : statistiques, signalements, modération des avis."""
from core import auth, db, helpers as h
from models import avis, signalement
from controllers import base as c

STATUTS_VALIDES = ["ouvert", "en_cours", "resolu", "rejete"]


def accueil():
    redir = auth.require_moderateur()
    if redir:
        return redir

    return c.render(
        "moderateur/accueil",
        {
            "nbUtilisateurs": db.scalar("SELECT COUNT(*) FROM utilisateur"),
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
        if nouveau_statut not in STATUTS_VALIDES:
            errors.append("Statut invalide.")
        else:
            signalement.changer_statut(signalement_id, nouveau_statut, auth.id())
            c.flash("success", "Signalement mis à jour (statut : " + nouveau_statut + ").")
            return c.redirect("signalements")

    return c.render(
        "moderateur/signalement_detail",
        {"signalement": sg, "statutsValides": STATUTS_VALIDES, "errors": errors},
        "Signalement #" + str(sg["id"]),
        "sidebar",
    )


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
