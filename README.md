# Garage Manager DZ

Logiciel de gestion de magasin de pièces auto en Algérie : inventaire, caisse (POS), achats, clients, fournisseurs, alertes de stock, code-barres, statistiques en DZD, marketplace B2B et recherche de pièces par image (IA).

## Stack

- **Frontend** : React 19 + TypeScript + Vite + Tailwind CSS 4 (AR / FR)
- **Serveur** : Express (dev : middleware Vite ; prod : fichiers statiques + API IA)
- **Backend** : Firebase Cloud Functions (`functions/index.js`), Firestore, Storage, Auth
- **IA** : Gemini (analyse photo de pièce) via `/api/ai/analyze-part-image`

## Structure

```
src/
├── components/     # Auth, Sales (POS), Inventory, Finance, People, Reports, Marketplace, Mechanics, Admin
├── context/        # Contexte de langue (AR / FR)
├── data/           # Données statiques (wilayas, données de démo)
├── lib/            # Client Firebase, PDF, code-barres, helpers de stockage
├── App.tsx         # Coquille principale
└── main.tsx        # Point d'entrée

server.ts           # Express : Vite (dev) + statiques (prod) + analyse IA
functions/index.js  # Cloud Functions (ventes, achats, stock, marketplace, abonnements)
firestore.rules     # Règles Firestore (écritures financières uniquement via Cloud Functions)
storage.rules       # Règles Storage
```

## Démarrage

```bash
npm install

# Clé Gemini pour la recherche de pièces par image (voir .env.example)
echo 'GEMINI_API_KEY=votre-clé' > .env.local

npm run dev        # Express + Vite sur le port 3000
npm run lint       # Vérification TypeScript
npm run build      # Build client + serveur (dist/)
npm start          # Serveur de production
```

Déploiement Firebase :

```bash
firebase deploy --only firestore:rules,storage,functions
```

## Sécurité

- Les privilèges Super Admin exigent une session Firebase vérifiée (e-mail vérifié ou UID désigné). Ils ne sont jamais restaurés depuis `localStorage`.
- Les abonnements (dates d'essai, statut, rôle) sont décidés par le backend (`createStoreAccount`, `onUserSignup`) ; le client ne peut pas les écrire.
- Les reçus BaridiMob sont acceptés uniquement en image ou PDF (5 Mo max).
- L'endpoint `/api/ai/analyze-part-image` est limité à 30 requêtes par IP / 15 min et valide le type et la taille de l'image.
