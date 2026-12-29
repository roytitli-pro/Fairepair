"""Avis laissés par les clients sur leurs réservations terminées."""
from core import auth, helpers as h
from models import avis, reservation
from controllers import base as c


def index():
    redir = auth.require_login()
    if redir:
        return redir

    reservation_id = c.param_int("reservation_id")
    res = reservation.pouvoir_avis(reservation_id, auth.id())
    if not res:
        h.set_flash("error", "Cette réservation ne permet pas de laisser un avis.")
        return c.redirect("mesReservations")
    if avis.existe_pour_reservation(reservation_id):
        h.set_flash("error", "Vous avez déjà laissé un avis pour cette réservation.")
        return c.redirect("mesReservations")

    errors = []
    if c.is_post():
        try:
            note = int(c.post("note"))
        except ValueError:
            note = 0
        commentaire = c.post("commentaire").strip()
        if note < 1 or note > 5:
            errors.append("La note doit être comprise entre 1 et 5.")
        else:
            avis.creer(note, commentaire, reservation_id)
            c.flash("success", "Merci pour votre avis !")
            return c.redirect("mesReservations")

    return c.render(
        "avis/index",
        {"reservation": res, "reservationId": reservation_id, "errors": errors},
        "Laisser un avis",
        "sidebar",
    )
