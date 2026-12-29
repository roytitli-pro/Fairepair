"""« Se souvenir de moi » : jetons de reconnexion (empreinte SHA-256 en base)."""
import hashlib
import secrets

from core import db

DUREE_JOURS = 30


def creer(user_id):
    token = secrets.token_hex(32)
    db.execute(
        """INSERT INTO auth_remember (user_id, token_hash, expires_at)
           VALUES (%s, %s, DATE_ADD(NOW(), INTERVAL %s DAY))""",
        (user_id, hashlib.sha256(token.encode("utf-8")).hexdigest(), DUREE_JOURS),
    )
    return token


def utilisateur_id_de(token):
    ligne = db.one(
        """SELECT user_id FROM auth_remember
           WHERE token_hash = %s AND expires_at > NOW()""",
        (hashlib.sha256(token.encode("utf-8")).hexdigest(),),
    )
    return int(ligne["user_id"]) if ligne else None


def supprimer(token):
    db.execute(
        "DELETE FROM auth_remember WHERE token_hash = %s",
        (hashlib.sha256(token.encode("utf-8")).hexdigest(),),
    )


def supprimer_tout(user_id):
    db.execute("DELETE FROM auth_remember WHERE user_id = %s", (user_id,))
