# ============================================================
#  FAIR'REPAIR — Configuration (remplace config/config.php)
# ============================================================
# Host en 127.0.0.1 (TCP) : fonctionne avec XAMPP comme avec
# le MariaDB système.
DB_HOST = "127.0.0.1"
DB_NAME = "fairepair"
DB_USER = "monuser"
DB_PASS = "monmotdepasse"
DB_PORT = 3306

# ---- Paiement Stripe (MODE TEST uniquement) ----
# Renseignez votre clé SECRÈTE sk_test_… pour activer le vrai tunnel
# Stripe Checkout (carte fictive 4242 4242 4242 4242).
# Clé VIDE = paiement simulé (carte / espèces / virement).
STRIPE_SECRET_KEY = ""

# Version des CGU en vigueur (tracée en base au moment de l'acceptation)
CGU_VERSION = "1.0"
CGU_DATE = "23/09/2026"

# Cookie « se souvenir de moi »
COOKIE_MEMORISE = "fairrepair_memoire"
