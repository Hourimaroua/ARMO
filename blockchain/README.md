# Module `blockchain/` & Interface web `blockchain_app/`

Partie **Personne 3** du projet **Blockchain-ARMO** (M1 SSI) : une blockchain minimale acceptant des transactions signées avec **ECDSA (secp256k1)** ou **EdDSA (Ed25519)** dans le même réseau, avec protection contre le rejeu par nonce de compte, racine de Merkle, preuve de travail et validation complète.

## Architecture

```
blockchain/
├── signing.py      Adaptateur commun get_scheme("ecdsa" | "eddsa")
├── transaction.py  Transaction, signing_bytes canonique, tx_id, coinbase
├── merkle.py       Arbre de Merkle (SHA-256)
├── block.py        Block et hachage canonique de l'en-tête
├── pow.py          Preuve de travail (difficulté 1 à 5, défaut 4)
├── wallet.py       Portefeuille de démonstration (clé privée serveur pour la démo uniquement)
└── blockchain.py   Chaîne, mempool, soldes, nonces, minage et validate()

blockchain_app/
├── services.py     État unique persisté dans data/blockchain_state.json
├── views.py        Pages HTML + API JSON (protégée par CSRF)
├── urls.py         Routes sous /blockchain/
├── templates/      Gabarits Django (français, hors ligne)
└── static/         CSS et JavaScript vanilla (aucun framework, aucun CDN)
```

> **Note temporaire sur ECDSA :** tant que le package `ecdsa/` de Personne 1 n'est pas présent, `blockchain/signing.py` utilise `cryptography` (secp256k1, SHA-256, clé privée 32 octets big-endian, clé publique 65 octets non compressée, signature brute 64 octets `r || s` avec normalisation `low-s`). Dès que `ecdsa/` est ajouté au dépôt avec l'interface commune (`generer_cles`, `signer`, `verifier`), seul `signing.py` sera utilisé pour basculer automatiquement.

## Règles de hachage et de preuve de travail

- **Transaction (`signing_bytes`)** : JSON canonique UTF-8 (clés triées, sans espaces) de `amount`, `nonce`, `recipient`, `scheme`, `sender`, `timestamp`.
- **Identifiant (`tx_id`)** : `SHA-256(signing_bytes || signature_bytes)`.
- **Racine de Merkle** : SHA-256 sur les paires de `tx_id` (duplication du dernier nœud si niveau impair ; `SHA-256(b"")` pour une liste vide).
- **Hash d'en-tête** : `SHA-256` du JSON canonique de `(difficulty, index, merkle_root, nonce, previous_hash, timestamp)`.
- **Preuve de travail** : `hash` doit commencer par `difficulty` zéros hexadécimaux (plage autorisée : `1` à `5`, défaut : `4`).
- **Coinbase** : uniquement en première position d'un bloc miné (`sender = "COINBASE"`, récompense fixe `50`, sans signature).
- **Validation (`validate()`)** : retourne `{valid, blocks_checked, signatures_checked, elapsed_ms, error}` avec les codes `BAD_PREV_HASH`, `BAD_HASH`, `BAD_POW`, `BAD_MERKLE`, `BAD_SIGNATURE`, `BAD_NONCE`, `INSUFFICIENT_BALANCE`, `BAD_COINBASE`, `UNKNOWN_SCHEME`. Les statistiques (`signatures_checked`, `elapsed_ms`) sont exposées directement pour les benchmarks.

## API JSON (préfixe `/blockchain/`)

| Méthode | Route | Description |
|---|---|---|
| `GET` | `/api/state` | Hauteur, difficulté, taille du mempool, validité, total des transactions |
| `GET` / `POST` | `/api/wallets` | Lister (sans clé privée) / créer un portefeuille `{name, scheme}` |
| `POST` | `/api/transactions` | Signer et soumettre `{from_wallet, to, amount}` |
| `GET` | `/api/mempool` | Transactions en attente |
| `POST` | `/api/mine` | Miner un bloc `{miner_wallet, difficulty}` |
| `GET` | `/api/blocks` | Liste des blocs |
| `GET` | `/api/blocks/<index>` | Détail d'un bloc et diagnostic de ses vérifications |
| `POST` | `/api/validate` | Validation complète de la chaîne |
| `POST` | `/api/verify-transaction` | Vérifie la signature d'une transaction `{block_index, tx_index}` |
| `POST` | `/api/demo/tamper` | Altère le montant d'une transaction stockée |
| `POST` | `/api/demo/replay` | Rejoue une transaction déjà minée (démontre le rejet) |
| `POST` | `/api/demo/reset` | Réinitialise la chaîne et les portefeuilles |
| `POST` | `/api/demo/load` | Charge des données de démo (Alice ECDSA, Bob EdDSA, 2 blocs) |

En cas d'erreur, l'API renvoie `{ok: false, error: {code, message}}`.

## Lancer et tester

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
.\.venv\Scripts\python.exe manage.py test eddsa_app blockchain_app
.\.venv\Scripts\python.exe manage.py runserver
```

Ouvrir ensuite : `http://127.0.0.1:8000/blockchain/`
