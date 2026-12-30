"""Vérification bout en bout de Fair'repair (Python/Flask) sur la base MySQL réelle.

Lance :
    python tests/verifier.py

Tous les comptes créés se terminent par @test.fr et sont supprimés à la fin
(ainsi qu'au démarrage) pour laisser la base propre.
"""
import os
import pathlib
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))

from app import ROUTES, app  # noqa: E402
from core import db, helpers as h  # noqa: E402

OK = 0
ECHECS = []


def txt(reponse):
    return reponse.data.decode("utf-8", "replace")


def verifier(condition, message):
    global OK
    if condition:
        OK += 1
    else:
        ECHECS.append(message)
        print("  ✗ " + message)


def get(client, route, **params):
    return client.get("/index.php?" + h.url(route, params).split("?", 1)[1], follow_redirects=False)


def post(client, route, data=None, **params):
    url = "/index.php?" + h.url(route, params).split("?", 1)[1]
    return client.post(url, data=data or {}, follow_redirects=False)


def nettoyer():
    db.execute("DELETE FROM utilisateur WHERE email LIKE %s", ("%@test.fr",))


def connexion(client, email, mdp, se_souvenir=False):
    data = {"email": email, "mot_de_passe": mdp}
    if se_souvenir:
        data["se_souvenir"] = "1"
    return post(client, "connexion", data)


def main():
    print("=== 1. Compilation des gabarits et des routes ===")
    dossier = ROOT / "code" / "templates"
    gabarits = sorted(dossier.rglob("*.html"))
    for f in gabarits:
        app.jinja_env.get_template(str(f.relative_to(dossier)).replace("\\", "/"))
    verifier(len(gabarits) == 32, f"32 gabarits attendus, {len(gabarits)} trouvés")
    verifier(len(ROUTES) == 37, f"37 clés de routes attendues, {len(ROUTES)} trouvées")
    for cle, (module, action) in ROUTES.items():
        verifier(hasattr(module, action), f"action manquante pour la route '{cle}'")

    nettoyer()
    c = app.test_client()
    c_mod = app.test_client()
    c_rep = app.test_client()
    c_cli = app.test_client()

    print("=== 2. Pages publiques ===")
    r = get(c, "accueil")
    verifier(r.status_code == 200 and "Fair'repair" in txt(r), "accueil 200")
    verifier(get(c, "").status_code == 200, "route vide = accueil")
    verifier(c.get("/index.php").status_code == 200, "/index.php")
    verifier(get(c, "cgu").status_code == 200, "CGU 200")
    verifier(get(c, "carte").status_code == 200, "carte 200")
    verifier(get(c, "routeInexistante").status_code == 404, "404 sur route inconnue")
    verifier(c.get("/assets/css/style.css").status_code == 200, "CSS servi sur /assets")

    print("=== 3. Inscription, CGU, mot secret, connexion ===")
    r = post(c, "inscription", {
        "prenom": "Client", "nom": "Test", "email": "client@test.fr",
        "mot_de_passe": "Motdepasse1!", "confirmation": "Motdepasse1!",
    })
    verifier(r.status_code == 200 and "conditions g" in txt(r).lower(), "inscription sans CGU refusée")
    r = post(c, "inscription", {
        "prenom": "Client", "nom": "Test", "email": "client@test.fr",
        "mot_de_passe": "Motdepasse1!", "confirmation": "Motdepasse1!",
        "cgu": "1",
    })
    verifier(r.status_code == 302 and "creerMotSecret" in r.headers["Location"], "inscription → creerMotSecret")
    cli_id = db.scalar("SELECT id FROM utilisateur WHERE email = %s", ("client@test.fr",))
    verifier(cli_id is not None, "compte enregistré en base")
    verifier(db.scalar("SELECT cgu_version FROM utilisateur WHERE id = %s", (cli_id,)) == "1.0", "trace CGU en base")
    verifier("creerMotSecret" in get(c, "mesReservations").headers.get("Location", ""), "garde mot secret active")
    r = post(c, "creerMotSecret", {"mot_secret": "velo", "mot_secret_confirmation": "velo"})
    verifier(r.status_code == 302, "création du mot secret")
    verifier(get(c, "mesReservations").status_code == 200, "accès débloqué après mot secret")
    verifier(post(c, "deconnexion").status_code == 302, "déconnexion avant test de connexion")

    r = connexion(c, "client@test.fr", "MauvaisMdp1!")
    verifier(r.status_code == 200 and "incorrect" in txt(r).lower(), "mauvais mot de passe refusé")

    # « se souvenir de moi » + restauration depuis le cookie
    r = connexion(c, "client@test.fr", "Motdepasse1!", se_souvenir=True)
    verifier(r.status_code == 302 and "dashboard" in r.headers["Location"], "connexion réussie")
    jeton = c.get_cookie("fairrepair_memoire").value
    verifier(len(jeton) == 64, "cookie 'se souvenir de moi' posé")
    c2 = app.test_client()
    c2.set_cookie("fairrepair_memoire", jeton)
    verifier(get(c2, "mesReservations").status_code == 200, "restauration session par cookie")
    verifier(c2.get_cookie("fairrepair_memoire").value != jeton, "rotation du jeton")
    verifier(post(c, "deconnexion").status_code == 302, "déconnexion")

    r = post(c, "motDePasseOublie", {
        "email": "client@test.fr", "mot_secret": "faux",
        "mot_de_passe": "NouveauMdp1!", "confirmation": "NouveauMdp1!",
    })
    verifier(r.status_code == 200 and "incorrect" in txt(r).lower(), "mauvais mot secret refusé")
    r = post(c, "motDePasseOublie", {
        "email": "client@test.fr", "mot_secret": "velo",
        "mot_de_passe": "NouveauMdp1!", "confirmation": "NouveauMdp1!",
    })
    verifier(r.status_code == 200 and "modifi" in txt(r).lower(), "réinitialisation par mot secret")
    verifier(connexion(c, "client@test.fr", "NouveauMdp1!").status_code == 302, "nouveau mot de passe actif")

    print("=== 4. Profil, passage réparateur, services ===")
    r = post(c, "profil", {
        "action": "profil", "prenom": "Client", "nom": "Test",
        "adresse": "10 rue du Test", "code_postal": "75001", "ville": "Paris", "telephone": "0102030405",
    })
    verifier(r.status_code == 302, "mise à jour du profil")
    verifier(db.scalar("SELECT ville FROM utilisateur WHERE id = %s", (cli_id,)) == "Paris", "profil en base")

    r = post(c, "profil", {
        "action": "devenir_reparateur", "nom_entreprise": "Atelier Test",
        "siret": "12345678900012", "description_pro": "Réparation de vélos",
        "latitude": "48.8566", "longitude": "2.3522",
    })
    verifier(r.status_code == 302, "client devient réparateur")
    verifier(post(c, "basculerProfil", role="client").status_code == 302, "bascule vers profil client")

    r = post(c, "ajouterService", {
        "titre": "Service Test", "description": "Réparation complète",
        "tarif": "35.00", "rayon": "15",
    })
    verifier(r.status_code == 302, "ajout d'un service")
    srv_id = db.scalar("SELECT id FROM service WHERE titre = %s AND reparateur_id = %s", ("Service Test", cli_id))
    verifier(srv_id is not None, "service enregistré en base")
    verifier(get(c, "service", id=srv_id).status_code == 200, "fiche service 200")
    verifier(get(c, "reparateurProfil", id=cli_id).status_code == 200, "profil public réparateur 200")
    r = post(c, "editerService", {
        "titre": "Service Test Modifié", "description": "Réparation complète + révision",
        "tarif": "40.00", "rayon": "20",
    }, id=srv_id)
    verifier(r.status_code == 302, "modification d'un service")
    verifier(db.scalar("SELECT tarif FROM service WHERE id = %s", (srv_id,)) == 40.0, "service modifié en base")

    print("=== 5. Réservation + modification (2.1) + devis + paiement ===")
    r = post(c, "reservationNouvelle", {
        "service_id": srv_id, "adresse_intervention": "1 rue Initiale",
        "date_intervention": "2027-01-15T10:00",
    })
    verifier(r.status_code == 302 and "mesReservations" in r.headers["Location"], "création réservation")
    res_id = db.scalar("SELECT id FROM reservation WHERE client_id = %s ORDER BY id DESC LIMIT 1", (cli_id,))
    verifier(res_id is not None, "réservation en base")

    r = get(c, "reservationModifier", id=res_id)
    verifier(r.status_code == 200 and "1 rue Initiale" in txt(r), "page modification réservation")
    r = post(c, "reservationModifier", {
        "adresse_intervention": "2 rue Modifiée", "date_intervention": "2027-01-16T14:30",
    }, id=res_id)
    verifier(r.status_code == 302, "modification réservation")
    verifier(db.scalar("SELECT adresse_intervention FROM reservation WHERE id = %s", (res_id,)) == "2 rue Modifiée",
             "adresse modifiée en base")

    # Contrôle d'accès : un autre client ne peut pas modifier cette réservation
    c_other = app.test_client()
    post(c_other, "inscription", {
        "prenom": "Autre", "nom": "Test", "email": "autre@test.fr",
        "mot_de_passe": "Motdepasse1!", "confirmation": "Motdepasse1!", "cgu": "1",
    })
    post(c_other, "creerMotSecret", {"mot_secret": "velo", "mot_secret_confirmation": "velo"})
    r = post(c_other, "reservationModifier", {
        "adresse_intervention": "Piratage", "date_intervention": "2027-01-16T14:30",
    }, id=res_id)
    verifier(r.status_code == 302 and "mesReservations" in r.headers["Location"], "modification par un autre client refusée")
    verifier(db.scalar("SELECT adresse_intervention FROM reservation WHERE id = %s", (res_id,)) == "2 rue Modifiée",
             "réservation inchangée après tentative tierce")

    # Devis
    verifier(get(c, "devis", reservation_id=res_id).status_code == 200, "formulaire devis 200")
    r = post(c, "devis", {
        "description_intervention": "Remplacement du pneu et révision",
        "main_oeuvre": "30.00", "cout_pieces": "10.00", "delai_jours": "2",
    }, reservation_id=res_id)
    verifier(r.status_code == 302, "création devis")
    devis_id = db.scalar("SELECT id FROM devis WHERE reservation_id = %s", (res_id,))
    verifier(devis_id is not None, "devis en base")
    verifier(post(c, "reparateurAccueil", {"action": "confirmer", "reservation_id": res_id}).status_code == 302
             and db.scalar("SELECT statut FROM reservation WHERE id = %s", (res_id,)) == "en_attente",
             "confirmation bloquée tant que le devis attend une réponse")
    verifier(post(c, "devisRepondre", {"devis_id": devis_id, "reservation_id": res_id, "decision": "accepter"}).status_code == 302,
             "acceptation devis")
    verifier(post(c, "reparateurAccueil", {"action": "confirmer", "reservation_id": res_id}).status_code == 302
             and db.scalar("SELECT statut FROM reservation WHERE id = %s", (res_id,)) == "confirmee",
             "confirmation après acceptation du devis")

    verifier(post(c, "paiement", {"moyen_paiement": "carte"}, reservation_id=res_id).status_code == 302, "paiement simulé")
    verifier(db.scalar("SELECT statut FROM paiement WHERE reservation_id = %s", (res_id,)) == "valide", "paiement validé en base")
    verifier(post(c, "paiement", {"moyen_paiement": "carte"}, reservation_id=res_id).status_code == 302, "double paiement bloqué")
    verifier(get(c, "mesGains").status_code == 200, "gains réparateur 200")

    print("=== 6. Avis réparateur + signalement ===")
    verifier(get(c, "mesAvis").status_code == 200, "mesAvis 200")
    verifier(post(c, "signalement", {
        "motif": "Litige", "description": "Problème de réparation",
    }, reservation_id=res_id).status_code == 302, "création signalement")
    sg_id = db.scalar("SELECT id FROM signalement WHERE reservation_id = %s ORDER BY id DESC LIMIT 1", (res_id,))
    verifier(sg_id is not None, "signalement en base")

    print("=== 7. Espace modérateur : comptes, services, signalements, avis ===")
    # Création d'un compte modérateur de test (rôle attribué en base pour le test)
    post(c_mod, "inscription", {
        "prenom": "Modo", "nom": "Test", "email": "modo@test.fr",
        "mot_de_passe": "Motdepasse1!", "confirmation": "Motdepasse1!", "cgu": "1",
    })
    post(c_mod, "creerMotSecret", {"mot_secret": "velo", "mot_secret_confirmation": "velo"})
    modo_id = db.scalar("SELECT id FROM utilisateur WHERE email = %s", ("modo@test.fr",))
    db.execute("INSERT INTO moderateur (id_utilisateur) VALUES (%s)", (modo_id,))
    verifier(connexion(c_mod, "modo@test.fr", "Motdepasse1!").status_code == 302, "connexion modérateur")

    verifier(get(c_mod, "moderateurAccueil").status_code == 200, "dashboard modérateur 200")
    r = get(c_mod, "moderateurUtilisateurs")
    verifier(r.status_code == 200 and "client@test.fr" in txt(r), "liste des comptes 200")
    verifier("Client Test" in txt(get(c_mod, "moderateurUtilisateurs", q="Client")), "recherche comptes")
    verifier("client@test.fr" in txt(get(c_mod, "moderateurUtilisateurs", role="client")), "filtre rôle client")
    verifier(post(c_mod, "moderateurUtilisateurAction", {"utilisateur_id": modo_id, "action": "suspendre"}).status_code == 302,
             "auto-suspension refusée")
    verifier(db.scalar("SELECT statut_compte FROM utilisateur WHERE id = %s", (modo_id,)) == "actif", "compte modérateur intact")

    # Suspension du client
    verifier(post(c_mod, "moderateurUtilisateurAction", {"utilisateur_id": cli_id, "action": "suspendre"}).status_code == 302,
             "suspension d'un compte")
    verifier(db.scalar("SELECT statut_compte FROM utilisateur WHERE id = %s", (cli_id,)) == "suspendu", "statut suspendu en base")
    verifier(connexion(c_cli, "client@test.fr", "NouveauMdp1!").status_code == 200, "connexion d'un compte suspendu refusée")
    r = post(c_cli, "motDePasseOublie", {
        "email": "client@test.fr", "mot_secret": "velo",
        "mot_de_passe": "NouveauMdp1!", "confirmation": "NouveauMdp1!",
    })
    verifier("suspendu" in txt(r).lower(), "réinitialisation mot de passe bloquée si suspendu")
    # Session déjà ouverte : déconnectée à la prochaine requête
    verifier("connexion" in get(c, "mesReservations").headers.get("Location", ""), "session active déconnectée après suspension")
    # Cookie « se souvenir de moi » refusé si suspendu
    jeton_susp = db.scalar("SELECT token_hash FROM auth_remember WHERE user_id = %s LIMIT 1", (cli_id,))
    if jeton_susp:
        c3 = app.test_client()
        c3.set_cookie("fairrepair_memoire", jeton_susp)
        verifier("connexion" in get(c3, "mesReservations").headers.get("Location", ""), "restauration cookie refusée si suspendu")

    verifier(post(c_mod, "moderateurUtilisateurAction", {"utilisateur_id": cli_id, "action": "reactiver"}).status_code == 302,
             "réactivation du compte")
    verifier(db.scalar("SELECT statut_compte FROM utilisateur WHERE id = %s", (cli_id,)) == "actif", "statut actif en base")
    verifier(connexion(c_cli, "client@test.fr", "NouveauMdp1!").status_code == 302, "reconnexion après réactivation")

    # Supervision des services
    r = get(c_mod, "moderateurServices")
    verifier(r.status_code == 200 and "Service Test Modifi" in txt(r), "supervision des services 200")
    db.execute(
        "INSERT INTO service (titre, description, tarif, rayon, reparateur_id) VALUES (%s,%s,%s,%s,%s)",
        ("Service à retirer", "Test supervision", 10.0, 5, cli_id),
    )
    srv_test_id = db.scalar("SELECT id FROM service WHERE titre = %s", ("Service à retirer",))
    verifier(post(c_mod, "moderateurServices", {"action": "supprimer", "service_id": srv_test_id}).status_code == 302,
             "retrait d'un service par le modérateur")
    verifier(db.scalar("SELECT id FROM service WHERE id = %s", (srv_test_id,)) is None, "service retiré en base")

    # Réponse à un signalement
    r = get(c_mod, "signalementDetail", id=sg_id)
    verifier(r.status_code == 200 and "reponse" in txt(r), "formulaire de réponse au signalement")
    r = post(c_mod, "signalementDetail", {
        "statut": "resolu", "reponse": "Nous avons remboursé la réparation.",
    }, id=sg_id)
    verifier(r.status_code == 302, "traitement du signalement avec réponse")
    verifier(db.scalar("SELECT statut FROM signalement WHERE id = %s", (sg_id,)) == "resolu", "statut signalement en base")
    verifier(db.scalar("SELECT reponse FROM signalement WHERE id = %s", (sg_id,)) == "Nous avons remboursé la réparation.",
             "réponse du modérateur en base")
    verifier("Nous avons rembours" in txt(get(c_mod, "signalementDetail", id=sg_id)), "réponse affichée")
    verifier("Oui" in txt(get(c_mod, "signalements")), "indicateur de réponse dans la liste")

    # Terminaison de la réservation + avis client + modération (valider / masquer / réhabiliter / supprimer)
    verifier(post(c_cli, "reparateurAccueil", {"action": "terminer", "reservation_id": res_id}).status_code == 302
             and db.scalar("SELECT statut FROM reservation WHERE id = %s", (res_id,)) == "terminee",
             "réservation marquée terminée par le réparateur")
    verifier(post(c_cli, "avis", {"note": "5", "commentaire": "Très bon service"}, reservation_id=res_id).status_code == 302,
             "création d'un avis sur réservation terminée")
    verifier(post(c_cli, "avis", {"note": "4", "commentaire": "Doublon"}, reservation_id=res_id).status_code == 302,
             "second avis sur la même réservation refusé")
    verifier(db.scalar("SELECT COUNT(*) FROM avis WHERE reservation_id = %s", (res_id,)) == 1,
             "un seul avis par réservation")
    avis_id = db.scalar("SELECT id FROM avis WHERE reservation_id = %s", (res_id,))
    verifier(avis_id is not None, "avis en base")
    verifier("Très bon service" not in txt(get(c_cli, "service", id=srv_id)), "avis non publié avant validation")
    verifier("En attente de modération" in txt(get(c_cli, "mesAvis")), "avis en attente visible côté réparateur")

    r = post(c_mod, "avisModeration", {"avis_id": avis_id, "action": "masquer"})
    verifier(r.status_code == 302 and db.scalar("SELECT statut FROM avis WHERE id = %s", (avis_id,)) == "masque",
             "masquage d'un avis abusif")
    verifier("Très bon service" not in txt(get(c_cli, "service", id=srv_id)), "avis masqué non public (fiche service)")
    verifier("Très bon service" not in txt(get(c_cli, "reparateurProfil", id=cli_id)), "avis masqué non public (profil)")
    verifier("Masqué par la modération" in txt(get(c_cli, "mesAvis")), "statut masqué visible côté réparateur")

    verifier(post(c_mod, "avisModeration", {"avis_id": avis_id, "action": "valider"}).status_code == 302
             and db.scalar("SELECT statut FROM avis WHERE id = %s", (avis_id,)) == "valide", "réhabilitation d'un avis")
    verifier("Très bon service" in txt(get(c_cli, "service", id=srv_id)), "avis validé publié sur la fiche service")
    verifier("Très bon service" in txt(get(c_cli, "reparateurProfil", id=cli_id)), "avis validé publié sur le profil")
    verifier("Publié" in txt(get(c_cli, "mesAvis")), "statut publié visible côté réparateur")

    verifier(post(c_mod, "avisModeration", {"avis_id": avis_id, "action": "supprimer"}).status_code == 302
             and db.scalar("SELECT id FROM avis WHERE id = %s", (avis_id,)) is None, "suppression d'un avis")

    # Contrôle d'accès aux espaces
    verifier("accueil" in get(c_cli, "moderateurAccueil").headers.get("Location", ""), "client refusé sur espace modérateur")
    verifier("accueil" in get(c_other, "reparateurAccueil").headers.get("Location", ""), "client refusé sur espace réparateur")

    # Suppression d'un compte par le modérateur
    other_id = db.scalar("SELECT id FROM utilisateur WHERE email = %s", ("autre@test.fr",))
    verifier(post(c_mod, "moderateurUtilisateurAction", {"utilisateur_id": other_id, "action": "supprimer"}).status_code == 302,
             "suppression d'un compte")
    verifier(db.scalar("SELECT id FROM utilisateur WHERE id = %s", (other_id,)) is None, "compte supprimé en cascade")

    nettoyer()
    print(f"\n=== Résultat : {OK} contrôles réussis, {len(ECHECS)} échec(s) ===")
    for e in ECHECS:
        print("  - " + e)
    return 1 if ECHECS else 0


if __name__ == "__main__":
    sys.exit(main())
