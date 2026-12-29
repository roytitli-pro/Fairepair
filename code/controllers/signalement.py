"""Signalements de problèmes envoyés par les clients."""
from core import auth, helpers as h
from models import reservation, signalement
from controllers import base as c


def index():
    redir = auth.require_login()
    if redir:
        return redir

    reservation_id = c.param_int("reservation_id")
    res = reservation.pouvoir_signalement(reservation_id, auth.id())
    if not res:
        h.set_flash("error", "Réservation introuvable.")
        return c.redirect("mesReservations")

    errors = []
    if c.is_post():
        motif = c.post("motif").strip()
        description = c.post("description").strip()
        if motif == "" or description == "":
            errors.append("Merci de renseigner le motif et une description.")
        else:
            signalement.creer(reservation_id, auth.id(), motif, description)
            c.flash("success", "Votre signalement a bien été transmis à un modérateur.")
            return c.redirect("mesReservations")

    return c.render(
        "signalement/index",
        {"reservation": res, "reservationId": reservation_id, "errors": errors},
        "Signaler un problème",
        "sidebar",
    )
