"""Fiche publique d'un service."""
from core import helpers as h
from models import avis, service
from controllers import base as c


def show():
    service_id = c.get_int("id")
    srv = service.trouver_avec_reparateur(service_id)
    if not srv:
        h.set_flash("error", "Ce service n'existe pas.")
        return c.redirect("accueil")
    return c.render(
        "service/show",
        {
            "service": srv,
            "avisStats": service.stats_avis(service_id),
            "avis": avis.publics_pour_service(service_id),
        },
        srv["titre"],
    )
