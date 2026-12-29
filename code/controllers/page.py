"""Pages statiques (CGU)."""
from controllers import base as c


def cgu():
    return c.render("cgu/index", {}, "Conditions générales d'utilisation")
