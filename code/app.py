"""Fair'repair — application Flask (remplace l'ancienne application PHP).

Conserve les URLs d'origine (`index.php?route=…`), la base MySQL existante,
les gabarits et les assets CSS/images.
"""
import os

from flask import Flask, g, request

from core import auth, helpers as h
from controllers import (
    auth as ctrl_auth,
    avis as ctrl_avis,
    base as ctrl_base,
    devis as ctrl_devis,
    home as ctrl_home,
    moderateur as ctrl_moderateur,
    paiement as ctrl_paiement,
    page as ctrl_page,
    profil as ctrl_profil,
    reparateur as ctrl_reparateur,
    reservation as ctrl_reservation,
    service as ctrl_service,
    signalement as ctrl_signalement,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    static_folder=os.path.join(BASE_DIR, "static"),
    static_url_path="/assets",
)
app.secret_key = "fairrepair-session-cle-locale-2026"

# Table des routes (32 routes d'origine + 5 pour compléter le cahier des charges)
ROUTES = {
    "accueil": (ctrl_home, "index"),
    "": (ctrl_home, "index"),
    "cgu": (ctrl_page, "cgu"),
    "service": (ctrl_service, "show"),
    "carte": (ctrl_home, "carte"),
    "reparateurProfil": (ctrl_reparateur, "profil_public"),
    "dashboard": (ctrl_home, "dashboard"),
    "basculerProfil": (ctrl_home, "basculer_profil"),
    "connexion": (ctrl_auth, "connexion"),
    "inscription": (ctrl_auth, "inscription"),
    "deconnexion": (ctrl_auth, "deconnexion"),
    "motDePasseOublie": (ctrl_auth, "mot_de_passe_oublie"),
    "creerMotSecret": (ctrl_auth, "creer_mot_secret"),
    "profil": (ctrl_profil, "index"),
    "reservationNouvelle": (ctrl_reservation, "nouvelle"),
    "mesReservations": (ctrl_reservation, "mes_reservations"),
    "reservationModifier": (ctrl_reservation, "modifier"),
    "reservationAnnuler": (ctrl_reservation, "annuler"),
    "paiement": (ctrl_paiement, "index"),
    "paiementValidation": (ctrl_paiement, "validation"),
    "avis": (ctrl_avis, "index"),
    "signalement": (ctrl_signalement, "index"),
    "devis": (ctrl_devis, "nouveau"),
    "devisRepondre": (ctrl_devis, "repondre"),
    "reparateurAccueil": (ctrl_reparateur, "accueil"),
    "ajouterService": (ctrl_reparateur, "ajouter_service"),
    "mesServices": (ctrl_reparateur, "mes_services"),
    "editerService": (ctrl_reparateur, "editer_service"),
    "mesGains": (ctrl_reparateur, "mes_gains"),
    "mesAvis": (ctrl_reparateur, "mes_avis"),
    "moderateurAccueil": (ctrl_moderateur, "accueil"),
    "moderateurUtilisateurs": (ctrl_moderateur, "utilisateurs"),
    "moderateurUtilisateurAction": (ctrl_moderateur, "utilisateur_action"),
    "moderateurServices": (ctrl_moderateur, "services"),
    "signalements": (ctrl_moderateur, "signalements"),
    "signalementDetail": (ctrl_moderateur, "signalement_detail"),
    "avisModeration": (ctrl_moderateur, "avis_moderation"),
}

app.jinja_env.globals.update(ctrl_base.template_helpers())
app.jinja_env.filters.update(ctrl_base.filtres())


@app.before_request
def _avant_requete():
    auth.restore()
    route = request.args.get("route", "accueil")
    if route != "deconnexion" and auth.compte_suspendu():
        auth.logout()
        h.set_flash("error", "Votre compte est suspendu. Contactez l'équipe de modération.")
    g.current_route = route


@app.after_request
def _apres_requete(response):
    return h.apply_cookies(response)


def dispatch():
    route = g.get("current_route", "accueil")
    entree = ROUTES.get(route)
    if entree is None:
        return "<h1>404 — Page introuvable</h1><p><a href=\"" + h.url("accueil") + "\">Retour à l'accueil</a></p>", 404
    module, action = entree
    return getattr(module, action)()


app.add_url_rule("/", "index", dispatch, methods=["GET", "POST"])
app.add_url_rule("/index.php", "index_php", dispatch, methods=["GET", "POST"])


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
