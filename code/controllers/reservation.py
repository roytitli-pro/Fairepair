"""Réservations : création, liste client, annulation."""
from core import auth, helpers as h
from models import devis, reservation, service
from controllers import base as c


def nouvelle():
    redir = auth.require_login()
    if redir:
        return redir

    service_id = c.param_int("service_id")
    srv = service.trouver(service_id)
    if not srv:
        h.set_flash("error", "Ce service n'existe pas.")
        return c.redirect("accueil")

    errors = []
    if c.is_post():
        adresse = c.post("adresse_intervention").strip()
        date = c.post("date_intervention").strip()
        if adresse == "" or date == "":
            errors.append("Merci de renseigner l'adresse et la date d'intervention.")
        else:
            reservation.creer(auth.id(), service_id, adresse, date)
            c.flash("success", "Votre réservation a bien été enregistrée.")
            return c.redirect("mesReservations")

    return c.render(
        "reservation/nouvelle",
        {"service": srv, "serviceId": service_id, "errors": errors},
        "Réserver - " + srv["titre"],
        "sidebar",
    )


def mes_reservations():
    redir = auth.require_login()
    if redir:
        return redir
    return c.render(
        "reservation/mes_reservations",
        {
            "reservations": reservation.mes_reservations(auth.id()),
            "devis": devis.liste_pour_client(auth.id()),
        },
        "Mes réservations",
        "sidebar",
    )


def annuler():
    redir = auth.require_login()
    if redir:
        return redir
    reservation_id = c.get_int("id")
    if reservation.annuler(reservation_id, auth.id()):
        c.flash("success", "Réservation annulée.")
    else:
        c.flash("error", "Impossible d'annuler cette réservation.")
    return c.redirect("mesReservations")
