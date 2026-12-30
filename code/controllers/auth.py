"""Authentification : connexion, inscription, déconnexion, mot secret."""
import re

from flask import request

from core import auth, helpers as h
from models import auth_remember, utilisateur
from controllers import base as c


def connexion():
    if auth.check():
        return c.redirect("accueil")

    errors = []
    if c.is_post():
        email = c.post("email").strip()
        mot_de_passe = c.post("mot_de_passe")
        se_souvenir = "se_souvenir" in request.form

        if email == "" or mot_de_passe == "":
            errors.append("Merci de renseigner votre email et votre mot de passe.")
        else:
            resultat = utilisateur.verifier_connexion(email, mot_de_passe)
            if not resultat["ok"]:
                errors.append(resultat["message"])
            else:
                uid = int(resultat["user"]["id"])
                auth.login(uid, resultat["user"]["prenom"])
                auth.set_role_actif(str(auth.role_par_defaut()))
                if se_souvenir:
                    h.definir_cookie_memorise(auth_remember.creer(uid))
                else:
                    auth_remember.supprimer_tout(uid)
                    h.supprimer_cookie_memorise()
                return c.redirect("dashboard")

    return c.render("auth/connexion", {"errors": errors}, "Connexion")


def inscription():
    if auth.check():
        return c.redirect("accueil")

    errors = []
    if c.is_post():
        prenom = c.post("prenom").strip()
        nom = c.post("nom").strip()
        email = c.post("email").strip()
        mot_de_passe = c.post("mot_de_passe")
        confirmation = c.post("confirmation")
        cgu_acceptee = "cgu" in request.form

        if prenom == "" or nom == "" or email == "" or mot_de_passe == "":
            errors.append("Merci de renseigner tous les champs.")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            errors.append("L'adresse email n'est pas valide.")
        errors.extend(h.valider_mot_de_passe(mot_de_passe))
        if mot_de_passe != confirmation:
            errors.append("Les deux mots de passe ne correspondent pas.")
        if not cgu_acceptee:
            errors.append("Vous devez accepter les conditions générales d'utilisation pour créer un compte.")
        if not errors and utilisateur.email_existe(email):
            errors.append("Un compte existe déjà avec cet email.")

        if not errors:
            try:
                uid = utilisateur.creer_client(prenom, nom, email, mot_de_passe)
            except Exception:
                errors.append("Une erreur est survenue lors de la création du compte.")
            else:
                auth.login(uid, prenom)
                c.flash("success", "Compte créé avec succès. Définissez maintenant votre mot secret pour sécuriser votre compte.")
                return c.redirect("creerMotSecret")

    return c.render("auth/inscription", {"errors": errors}, "Créer un compte")


def deconnexion():
    auth.logout()
    return c.redirect("accueil")


def mot_de_passe_oublie():
    if auth.check():
        return c.redirect("accueil")

    errors = []
    succes = False
    if c.is_post():
        email = c.post("email").strip()
        mot_secret = c.post("mot_secret")
        mot_de_passe = c.post("mot_de_passe")
        confirmation = c.post("confirmation")

        if email == "" or mot_secret == "" or mot_de_passe == "":
            errors.append("Merci de remplir tous les champs.")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            errors.append("L'adresse email n'est pas valide.")
        if len(mot_de_passe) > 72:
            errors.append("Le mot de passe ne doit pas dépasser 72 caractères.")
        errors.extend(h.valider_mot_de_passe(mot_de_passe))
        if mot_de_passe != confirmation:
            errors.append("Les deux mots de passe ne correspondent pas.")

        if not errors:
            resultat = utilisateur.reinitialiser_par_mot_secret(email, mot_secret, mot_de_passe)
            if resultat == "ok":
                succes = True
            elif resultat == "bloque":
                errors.append("Trop de tentatives échouées sur le mot secret. Compte temporairement bloqué, réessayez dans 15 minutes.")
            elif resultat == "suspendu":
                errors.append("Votre compte est suspendu. Contactez l'équipe de modération.")
            else:
                errors.append("Email ou mot secret incorrect. Le mot secret se définit dans votre profil.")

    return c.render("auth/mot_de_passe_oublie", {"errors": errors, "succes": succes}, "Mot de passe oublié")


def creer_mot_secret():
    redir = auth.require_login()
    if redir:
        return redir

    errors = []
    if c.is_post():
        mot_secret = c.post("mot_secret")
        mot_secret_conf = c.post("mot_secret_confirmation")
        if len(mot_secret) < 4:
            errors.append("Le mot secret doit contenir au moins 4 caractères.")
        if mot_secret != mot_secret_conf:
            errors.append("Les deux mots secrets ne correspondent pas.")
        if not errors:
            utilisateur.definir_mot_secret(auth.id(), mot_secret)
            c.flash("success", "Mot secret enregistré. Vous pouvez maintenant utiliser votre compte.")
            return c.redirect("accueil")

    return c.render("auth/creer_mot_secret", {"errors": errors}, "Définir mon mot secret")
