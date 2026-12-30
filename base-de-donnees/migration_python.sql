-- =========================================================
-- Migration de la base existante vers la version Python/Flask
-- complète (cahier des charges 2.1 + 2.3).
-- À exécuter UNE SEULE FOIS sur la base fairepair déjà peuplée.
-- Pour une installation neuve, importer directement fairepair_bdd.sql.
-- =========================================================

USE fairepair;

-- 2.3 : suspension / réactivation des comptes client et réparateur
ALTER TABLE utilisateur
    ADD COLUMN statut_compte ENUM('actif','suspendu') NOT NULL DEFAULT 'actif' AFTER cgu_version;

-- 2.3 : réponse du modérateur à un signalement
ALTER TABLE signalement
    ADD COLUMN reponse TEXT NULL AFTER moderateur_id,
    ADD COLUMN date_reponse DATETIME NULL AFTER reponse;

-- 2.3 : modération des avis (valider / masquer / supprimer)
ALTER TABLE avis
    ADD COLUMN statut ENUM('en_attente','valide','masque') NOT NULL DEFAULT 'en_attente' AFTER moderateur_id;

-- Les avis déjà modérés avant la migration étaient validés
UPDATE avis SET statut = 'valide' WHERE moderateur_id IS NOT NULL AND statut = 'en_attente';
