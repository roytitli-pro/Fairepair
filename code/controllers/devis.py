"""Devis : établissement par le réparateur, réponse par le client."""
from core import auth, helpers as h
from models import devis, reservation
from controllers import base as c


def nouveau():
    redir = auth.require_reparateur()
    if redir:
        return redir

    reservation_id = c.param_int("reservation_id")
    rep = reservation.appartenant_a(reservation_id, auth.id())
    if not rep:
        h.set_flash("error", "Cette réservation n'existe pas ou ne vous appartient pas.")
        return c.redirect("reparateurAccueil")
    if devis.existe_pour_reservation(reservation_id):
        h.set_flash("error", "Un devis a déjà été envoyé pour cette réservation.")
        return c.redirect("reparateurAccueil")

    errors = []
    if c.is_post():
        description = c.post("description_intervention").strip()
        main_oeuvre = c.post("main_oeuvre").strip().replace(",", ".")
        cout_pieces = c.post("cout_pieces").strip().replace(",", ".")
        try:
            delai_jours = int(c.post("delai_jours"))
        except ValueError:
            delai_jours = 0
        remarque = c.post("remarque").strip() or None

        if description == "":
            errors.append("Merci de décrire l'intervention prévue.")
        try:
            mo = float(main_oeuvre)
        except ValueError:
            mo = None
        if mo is None or mo < 0:
            errors.append("La main-d'œuvre doit être un montant positif (ex. : 45.00).")
        try:
            cp = float(cout_pieces)
        except ValueError:
            cp = None
        if cp is None or cp < 0:
            errors.append("Le coût des pièces doit être un montant positif (ex. : 20.50).")
        if delai_jours < 1:
            errors.append("Le délai doit être d'au moins 1 jour.")

        if not errors:
            devis.creer(reservation_id, description, mo, cp, delai_jours, remarque)
            c.flash("success", "Devis envoyé au client. Il doit l'accepter avant l'intervention.")
            return c.redirect("reparateurAccueil")

    return c.render(
        "devis/nouveau",
        {"reservation": rep, "reservationId": reservation_id, "errors": errors},
        "Nouveau devis",
        "sidebar",
    )


def repondre():
    redir = auth.require_login()
    if redir:
        return redir

    devis_id = c.param_int("devis_id")
    decision = c.post("decision")
    reservation_id = c.param_int("reservation_id")
    client_id = auth.id()

    d = devis.trouver(devis_id)
    if not d:
        c.flash("error", "Devis introuvable.")
        return c.redirect("mesReservations")
    if not reservation.pouvoir_payer(reservation_id, client_id) or int(d["reservation_id"]) != reservation_id:
        c.flash("error", "Ce devis ne vous concerne pas.")
        return c.redirect("mesReservations")
    if decision not in ("accepter", "refuser"):
        c.flash("error", "Merci de choisir une réponse valide.")
        return c.redirect("mesReservations")

    if decision == "accepter":
        if devis.accepter(devis_id):
            c.flash("success", "Devis accepté. L'intervention peut être confirmée par le réparateur.")
        else:
            c.flash("error", "Ce devis a déjà reçu une réponse.")
    else:
        if devis.refuser(devis_id):
            reservation.annuler(reservation_id, client_id)
            c.flash("success", "Devis refusé. La réservation a été annulée.")
        else:
            c.flash("error", "Ce devis a déjà reçu une réponse.")
    return c.redirect("mesReservations")
