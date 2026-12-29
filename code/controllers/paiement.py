"""Paiements : mode simulé par défaut, tunnel Stripe si clé configurée."""
from flask import request

from core import auth, helpers as h, stripe_gateway
from models import paiement, reservation
from controllers import base as c


def index():
    redir = auth.require_login()
    if redir:
        return redir

    reservation_id = c.param_int("reservation_id")
    res = reservation.pouvoir_payer(reservation_id, auth.id())
    if not res:
        h.set_flash("error", "Réservation introuvable.")
        return c.redirect("mesReservations")
    if paiement.existe_pour_reservation(reservation_id):
        h.set_flash("error", "Cette réservation a déjà été payée.")
        return c.redirect("mesReservations")
    if "annule" in request.args:
        c.flash("info", "Paiement annulé. Vous pouvez réessayer quand vous voulez.")

    stripe_dispo = stripe_gateway.configuree()
    errors = []

    if c.is_post():
        if stripe_dispo and c.post("stripe") == "1":
            session_id = "{CHECKOUT_SESSION_ID}"
            url_succes = h.absolute_url(
                h.url("paiementValidation", {"reservation_id": reservation_id, "session_id": session_id})
            )
            url_annulation = h.absolute_url(
                h.url("paiement", {"reservation_id": reservation_id, "annule": "1"})
            )
            url_stripe = stripe_gateway.creer_session_checkout(
                res["titre"], float(res["tarif"]), url_succes, url_annulation
            )
            if url_stripe:
                return h.redirect(url_stripe)
            errors.append("Impossible de contacter Stripe pour le moment. Vérifiez la configuration de la clé API.")
        elif not stripe_dispo:
            moyen = c.post("moyen_paiement")
            if moyen not in ("carte", "especes", "virement"):
                errors.append("Merci de choisir un moyen de paiement valide.")
            else:
                paiement.creer(float(res["tarif"]), moyen, reservation_id)
                c.flash("success", "Paiement enregistré avec succès.")
                return c.redirect("mesReservations")
        else:
            errors.append("Merci de valider le paiement via le bouton « Payer par carte ».")

    return c.render(
        "paiement/index",
        {
            "reservation": res,
            "reservationId": reservation_id,
            "stripeDispo": stripe_dispo,
            "errors": errors,
        },
        "Paiement",
        "sidebar",
    )


def validation():
    redir = auth.require_login()
    if redir:
        return redir

    reservation_id = c.get_int("reservation_id")
    session_id = request.args.get("session_id", "").strip()
    res = reservation.pouvoir_payer(reservation_id, auth.id())
    if not res:
        c.flash("error", "Réservation introuvable.")
        return c.redirect("mesReservations")
    if paiement.existe_pour_reservation(reservation_id):
        c.flash("success", "Cette réservation est déjà payée.")
        return c.redirect("mesReservations")
    if session_id == "" or not stripe_gateway.configuree():
        c.flash("error", "Retour de paiement invalide.")
        return c.redirect("mesReservations")

    if stripe_gateway.session_payee(session_id):
        paiement.creer(float(res["tarif"]), "carte", reservation_id)
        c.flash("success", "Paiement reçu avec succès ! Merci.")
    else:
        c.flash("error", "Le paiement n'a pas abouti. Vous pouvez réessayer.")
    return c.redirect("mesReservations")
