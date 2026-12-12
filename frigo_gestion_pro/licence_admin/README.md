# Licences clients (usage vendeur uniquement)

Ce dossier sert à créer **une licence par machine client**. Il n'est jamais livré avec
l'application : ni le dossier `dist`, ni le ZIP envoyé aux clients ne doivent le contenir.

## Lancer le tableau de bord

Sur votre ordinateur, dans le dossier `frigo_gestion_pro`, avec le même environnement Python
que pour l'application :

    python licence_admin/licence_dashboard.py

## Émettre une licence

1. **Clé privée** : cliquez sur « Choisir le fichier de clé… ». Le message doit être vert
   (« compatible avec l'application »). Sinon, la licence serait refusée par le client.
2. **Nouvelle licence** : demandez au client l'identifiant machine affiché sur son écran
   d'activation (`FGP-XXXX-XXXX-XXXX-XXXX`), puis remplissez le formulaire.
3. Cliquez sur « Générer la licence ». Copiez la clé (ou enregistrez-la dans un fichier) et
   envoyez-la au client. Il la colle dans l'écran d'activation de l'application.
4. La licence est ajoutée au tableau et à `%USERPROFILE%\FrigoVendor\licences_emises.json`.
   Le tableau permet de rechercher, de copier une clé et d'exporter en CSV.

Pour vérifier une licence reçue ou renvoyée par un client, utilisez « Vérifier une licence… » :
le résultat est celui que donnerait l'application sur cette machine.

## Règles de sécurité

- La clé privée ne doit jamais se trouver dans le projet, dans un ZIP, dans un dépôt Git
  ni chez un tiers. Le tableau de bord ne l'enregistre que son emplacement, pas son contenu.
- Gardez une copie de secours de la clé privée hors de cet ordinateur (clé USB chiffrée,
  par exemple).
- Une licence ne peut pas être révoquée à distance : elle reste valable jusqu'à sa date
  d'expiration. Choisissez donc la date avec soin.
- Si la clé est perdue, les licences déjà émises continuent de fonctionner, mais vous ne
  pourrez plus en émettre avec la même clé. Une nouvelle clé (« Créer une nouvelle clé… »)
  impose de recompiler l'application et réémettre les licences.

## Tests

    python -m pytest tests/test_licence_admin.py
