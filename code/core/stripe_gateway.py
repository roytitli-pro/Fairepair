"""Passerelle Stripe — MODE TEST uniquement, sans SDK (requêtes HTTPS urllib)."""
import json
import urllib.parse
import urllib.request

import config


def configuree():
    return bool(config.STRIPE_SECRET_KEY)


def creer_session_checkout(nom_produit, montant, url_succes, url_annulation):
    reponse = requete("POST", "/checkout/sessions", {
        "mode": "payment",
        "success_url": url_succes,
        "cancel_url": url_annulation,
        "line_items[0][quantity]": "1",
        "line_items[0][price_data][currency]": "eur",
        "line_items[0][price_data][unit_amount]": str(round(montant * 100)),
        "line_items[0][price_data][product_data][name]": nom_produit,
    })
    if reponse is None:
        return None
    try:
        return json.loads(reponse).get("url")
    except (ValueError, AttributeError):
        return None


def session_payee(session_id):
    reponse = requete("GET", "/checkout/sessions/" + urllib.parse.quote(session_id, safe=""), {})
    if reponse is None:
        return False
    try:
        return json.loads(reponse).get("payment_status") == "paid"
    except (ValueError, AttributeError):
        return False


def requete(methode, chemin, params):
    url = "https://api.stripe.com/v1" + chemin
    data = urllib.parse.urlencode(params).encode("utf-8") if methode == "POST" else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Authorization": "Bearer " + config.STRIPE_SECRET_KEY},
        method=methode,
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8")
    except Exception:
        return None
