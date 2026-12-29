"""Espace réparateur : rendez-vous, services, gains, profil public."""
import os

from flask import request

from core import auth, helpers as h
from models import avis, devis, reparateur, reservation, service
from controllers import base as c

_UPLOADS_ABSOLUS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "static"))


def _supprimer_fichier(chemin_relatif):
    if not chemin_relatif:
        return
    chemin = os.path.abspath(os.path.join(_UPLOADS_ABSOLUS, chemin_relatif))
    if chemin.startswith(_UPLOADS_ABSOLUS + os.sep) and os.path.isfile(chemin):
        try:
            os.remove(chemin)
        except OSError:
            pass


def _valider_service(errors):
    titre = c.post("titre").strip()
    description = c.post("description").strip()
    tarif = c.post("tarif").strip().replace(",", ".")
    try:
        rayon = int(c.post("rayon"))
    except ValueError:
        rayon = 0

    if titre == "" or description == "":
        errors.append("Le titre et la description sont obligatoires.")
    try:
        tarif_val = float(tarif)
    except ValueError:
        tarif_val = None
    if tarif_val is None or tarif_val <= 0:
        errors.append("Le tarif doit être un montant positif (ex. : 25.50).")
    if rayon <= 0:
        errors.append("Le rayon d'action doit être un nombre de kilomètres positif.")
    return titre, description, tarif_val, rayon


def profil_public():
    rep_id = c.get_int("id")
    rep = reparateur.profil_public(rep_id)
    if not rep:
        h.set_flash("error", "Ce réparateur n'existe pas.")
        return c.redirect("accueil")
    return c.render(
        "reparateur/profil_public",
        {
            "reparateur": rep,
            "services": service.pour_reparateur(rep_id),
            "avis": avis.publics_pour_reparateur(rep_id),
        },
        "Profil de " + rep["prenom"] + " " + rep["nom"],
    )


def accueil():
    redir = auth.require_reparateur()
    if redir:
        return redir

    rep_id = auth.id()
    if c.is_post():
        action = c.post("action")
        try:
            res_id = int(c.post("reservation_id"))
        except ValueError:
            res_id = 0
        if res_id > 0 and action in ("confirmer", "annuler", "refuser", "terminer"):
            if action == "confirmer":
                d = devis.pour_reservation(res_id)
                if d is None:
                    c.flash("error", "Établissez d'abord un devis : le client doit l'accepter avant l'intervention.")
                    return c.redirect("reparateurAccueil")
                if d["statut"] == "en_attente":
                    c.flash("error", "Devis en attente : le client doit l'accepter avant que le rendez-vous soit confirmé.")
                    return c.redirect("reparateurAccueil")
                if d["statut"] == "refuse":
                    c.flash("error", "Le client a refusé le devis : la réservation ne peut pas être confirmée.")
                    return c.redirect("reparateurAccueil")

            statuts = {
                "confirmer": "confirmee",
                "annuler": "annulee",
                "refuser": "annulee",
                "terminer": "terminee",
            }
            messages = {
                "confirmer": "Réservation confirmée. Elle apparaît dans vos RDVs à venir.",
                "annuler": "Réservation annulée.",
                "refuser": "Demande refusée : la réservation a été annulée.",
                "terminer": "Intervention marquée comme terminée. Elle compte dans vos gains.",
            }
            if reservation.changer_statut(res_id, rep_id, statuts[action]):
                c.flash("success", messages[action])
            else:
                c.flash("error", "Impossible de modifier cette réservation.")
            return c.redirect("reparateurAccueil")

    devis_par_reservation = {
        int(d["reservation_id"]): d for d in devis.mes_devis(rep_id)
    }
    return c.render(
        "reparateur/accueil",
        {
            "enAttente": reservation.en_attente(rep_id),
            "aVenir": reservation.a_venir(rep_id),
            "historique": reservation.historique(rep_id),
            "devisParReservation": devis_par_reservation,
        },
        "Espace réparateur",
        "sidebar",
    )


def ajouter_service():
    redir = auth.require_reparateur()
    if redir:
        return redir

    errors = []
    if c.is_post():
        titre, description, tarif, rayon = _valider_service(errors)
        image = None
        if not errors:
            image = h.gerer_upload("image", errors)
        if not errors:
            service.creer(auth.id(), titre, description, tarif, rayon, image)
            c.flash("success", "Votre service « " + titre + " » a bien été publié.")
            return c.redirect("mesServices")

    return c.render("reparateur/ajouter_service", {"errors": errors}, "Ajouter un service", "sidebar")


def mes_services():
    redir = auth.require_reparateur()
    if redir:
        return redir

    rep_id = auth.id()
    if c.is_post() and c.post("action") == "supprimer":
        try:
            service_id = int(c.post("service_id"))
        except ValueError:
            service_id = 0
        supprime = service.supprimer(service_id, rep_id)
        if supprime:
            _supprimer_fichier(supprime.get("image"))
            c.flash("success", "Le service a été supprimé.")
        else:
            c.flash("error", "Impossible de supprimer ce service.")
        return c.redirect("mesServices")

    return c.render(
        "reparateur/mes_services",
        {"services": service.mes_services(rep_id)},
        "Mes services",
        "sidebar",
    )


def editer_service():
    redir = auth.require_reparateur()
    if redir:
        return redir

    rep_id = auth.id()
    service_id = c.get_int("id")
    srv = service.appartenant_a(service_id, rep_id)
    if not srv:
        h.set_flash("error", "Ce service n'existe pas ou ne vous appartient pas.")
        return c.redirect("mesServices")

    errors = []
    if c.is_post():
        titre, description, tarif, rayon = _valider_service(errors)
        nouvelle_image = None
        remplace_image = False
        if not errors and request.files.get("image") and request.files["image"].filename:
            nouvelle_image = h.gerer_upload("image", errors)
            remplace_image = True
        if not errors:
            service.modifier(service_id, rep_id, titre, description, tarif, rayon, nouvelle_image)
            if remplace_image and srv.get("image"):
                _supprimer_fichier(srv["image"])
            c.flash("success", "Le service a été mis à jour.")
            return c.redirect("mesServices")

    return c.render(
        "reparateur/editer_service",
        {"service": srv, "errors": errors},
        "Modifier un service",
        "sidebar",
    )


def mes_gains():
    redir = auth.require_reparateur()
    if redir:
        return redir

    rep_id = auth.id()
    return c.render(
        "reparateur/mes_gains",
        {
            "statsTerminees": reservation.stats_terminees(rep_id),
            "statsPaiements": reservation.stats_paiements(rep_id),
            "nbAttente": reservation.nb_en_attente(rep_id),
            "lignes": reservation.detail_gains(rep_id),
        },
        "Mes gains",
        "sidebar",
    )
