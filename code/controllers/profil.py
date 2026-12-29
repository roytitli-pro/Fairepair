"""Mon profil : coordonnées, entreprise réparateur, mot secret."""
import re

from flask import session

from core import auth
from models import utilisateur
from controllers import base as c


def index():
    redir = auth.require_login()
    if redir:
        return redir

    uid = auth.id()
    user = utilisateur.trouver(uid)
    rep = utilisateur.infos_reparateur(uid) or {}
    errors = []

    if c.is_post():
        action = c.post("action")

        if action == "profil":
            prenom = c.post("prenom").strip()
            nom = c.post("nom").strip()
            if prenom == "" or nom == "":
                errors.append("Le prénom et le nom sont obligatoires.")
            if not errors:
                utilisateur.maj_profil(uid, {
                    "prenom": prenom,
                    "nom": nom,
                    "adresse": c.post("adresse").strip(),
                    "code_postal": c.post("code_postal").strip(),
                    "ville": c.post("ville").strip(),
                    "telephone": c.post("telephone").strip(),
                })
                session["prenom"] = prenom
                c.flash("success", "Profil mis à jour.")
                return c.redirect("profil")

        elif action in ("devenir_reparateur", "infos_reparateur"):
            entreprise = c.post("nom_entreprise").strip()
            siret = c.post("siret").strip()
            description = c.post("description_pro").strip()
            latitude = c.post("latitude").strip().replace(",", ".")
            longitude = c.post("longitude").strip().replace(",", ".")

            if entreprise == "":
                errors.append("Le nom de l'entreprise est obligatoire.")
            if not re.fullmatch(r"\d{14}", siret):
                errors.append("Le SIRET doit contenir exactement 14 chiffres.")
            lat_val = None
            if latitude != "":
                try:
                    lat_val = float(latitude)
                except ValueError:
                    lat_val = None
                if lat_val is None or lat_val < -90 or lat_val > 90:
                    errors.append("La latitude doit être un nombre entre -90 et 90 (ex. 48.8566).")
            lng_val = None
            if longitude != "":
                try:
                    lng_val = float(longitude)
                except ValueError:
                    lng_val = None
                if lng_val is None or lng_val < -180 or lng_val > 180:
                    errors.append("La longitude doit être un nombre entre -180 et 180 (ex. 2.3522).")

            if not errors:
                if action == "devenir_reparateur":
                    utilisateur.devenir_reparateur(uid, entreprise, siret, description, lat_val, lng_val)
                    auth.set_role_actif("reparateur")
                    c.flash("success", "Félicitations, vous êtes maintenant réparateur !")
                else:
                    utilisateur.maj_infos_reparateur(uid, entreprise, siret, description, lat_val, lng_val)
                    c.flash("success", "Informations de l'entreprise mises à jour.")
                return c.redirect("profil")

        elif action == "mot_secret":
            ancien = c.post("mot_secret_actuel")
            mot_secret = c.post("mot_secret")
            confirmation = c.post("mot_secret_confirmation")
            err = utilisateur.verifier_ancien_mot_secret(uid, ancien)
            if err:
                errors.append(err)
            if len(mot_secret) < 4:
                errors.append("Le nouveau mot secret doit contenir au moins 4 caractères.")
            if mot_secret != confirmation:
                errors.append("Les deux nouveaux mots secrets ne correspondent pas.")
            if not errors:
                utilisateur.definir_mot_secret(uid, mot_secret)
                c.flash("success", "Mot secret modifié avec succès.")
                return c.redirect("profil")

    return c.render("profil/index", {"user": user, "rep": rep, "errors": errors}, "Mon profil", "sidebar")
