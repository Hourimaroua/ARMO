# Blockchain-ARMO

Projet du module ARMO (M1 SSI) : une blockchain minimale dont les transactions sont signées
avec **ECDSA (secp256k1)** ou **EdDSA (Ed25519)**, avec analyse de sécurité et comparaison.

## Structure

```
Blockchain-ARMO/
├── modular_arithmetic/arithmetic.py   Euclide étendu, inverse et exponentiation modulaires
├── ecdsa/                             ECDSA secp256k1 (modular, curve, keys, signature, verification, api)
├── eddsa/                             EdDSA Ed25519 (curve, keys, signature)
├── blockchain/                        transaction, block, merkle, blockchain, pow
├── security/attacks.py                attaques (nonce ECDSA, malléabilité low-s, rejeu)
├── benchmarks/comparison.py           temps, tailles, débit de vérification
├── tests/                             tests unitaires (vecteurs RFC 6979 et RFC 8032)
├── ecdsa_app/                         page web Django pour ECDSA (vues, gabarit, tests)
├── eddsa_app/                         page web Django pour EdDSA (vues, gabarit, tests)
├── config/                            réglages Django (settings.py, urls.py)
├── manage.py                          lancement du serveur Django
├── main.py                            démonstration en ligne de commande
└── requirements.txt
```

## Installation et utilisation

```
pip install -r requirements.txt
python main.py demo                 # démonstration EdDSA
python main.py demo-ecdsa           # démonstration ECDSA
python main.py bench                # comparaison des performances
python main.py tests                # tous les tests unitaires (EdDSA et ECDSA)
python manage.py runserver          # interface web : http://127.0.0.1:8000/ecdsa/ et /eddsa/
python manage.py test ecdsa_app     # tests de la page web ECDSA
python manage.py test eddsa_app     # tests de la page web EdDSA
python -m unittest discover -s tests -t .    # tous les tests (depuis la racine du projet)
```

Tests d'ECDSA seulement :

```
python -m unittest tests.test_ecdsa -v               # courbe, vecteurs RFC 6979, signature/vérification
python -m unittest tests.test_ecdsa_bibliotheque -v  # comparaison avec la bibliothèque 'cryptography'
python -m unittest tests.test_ecdsa_securite -v      # nonce, malléabilité (low-s), entrées invalides
```

## Interface commune des schémas de signature (tout en octets)

```python
generer_cles()                         -> (cle_privee, cle_publique)
signer(message, cle_privee)            -> signature
verifier(message, signature, cle_pub)  -> True / False
```

| Schéma | Clé privée | Clé publique | Signature |
|---|---|---|---|
| EdDSA (Ed25519) | 32 octets | 32 octets | 64 octets (R \|\| S) |
| ECDSA (secp256k1) | 32 octets | 33 octets (compressée) | 64 octets (r \|\| s) |

Pour ECDSA, cette interface est dans `ecdsa/api.py` (qui expose aussi `cle_publique(cle_privee)`).
Les fonctions de plus bas niveau travaillent sur des entiers et des points :
`ecdsa.signature.sign(d, msg, k=None)` et `ecdsa.verification.verify(Q, msg, (r, s))`.

## ECDSA (secp256k1) : points à retenir

- Implémenté **from scratch** : arithmétique de la courbe de Weierstrass `y² = x³ + 7` sur Fp
  (addition, doublement, multiplication scalaire *double-and-add*), génération de clés,
  signature et vérification avec SHA-256. L'arithmétique modulaire vient du module partagé
  `modular_arithmetic/` (via l'adaptateur `ecdsa/modular.py`).
- Signature : `r = x(k·G) mod n` et `s = k⁻¹ (e + r·d) mod n`. Vérification :
  `X = u₁·G + u₂·Q` avec `u₁ = e·s⁻¹` et `u₂ = r·s⁻¹`, puis `x(X) mod n = r`.
- Nonce **déterministe** selon la RFC 6979 (HMAC-DRBG) : il dépend de la clé privée et du
  message, donc il n'est jamais réutilisé pour deux messages différents. Le paramètre optionnel
  `k` de `sign` permet d'imposer un nonce, uniquement pour démontrer l'attaque.
- Contre-mesure à la malléabilité : les signatures sont produites en **low-s** (`s ≤ n/2`).
  `verify(..., strict_low_s=True)` rejette aussi les signatures `(r, n − s)`.
- La vérification valide la clé publique (sur la courbe, `n·Q = ∞`), vérifie `r, s ∈ [1, n−1]`
  et rejette les signatures et les formats mal formés.
- Clé publique sérialisée au format compressé SEC1 (33 octets : `02`/`03` puis `x`).
- Les courbes sont décrites par une classe `Curve` ; **P-256** est aussi définie, uniquement pour
  valider le code avec les vecteurs officiels de la RFC 6979 (annexe A.2.5), qui ne fournit pas
  de vecteur pour secp256k1.
- Tests (33) :
  - `test_ecdsa.py` : courbe, vecteurs RFC 6979, signature et vérification, tailles ;
  - `test_ecdsa_bibliotheque.py` : mêmes clés publiques que `cryptography`, signatures acceptées
    dans les deux sens, signature modifiée rejetée ;
  - `test_ecdsa_securite.py` : nonce déterministe, **récupération de la clé privée à partir d'un
    nonce réutilisé**, malléabilité et low-s, clés publiques et signatures invalides.
- Page web : `http://127.0.0.1:8000/ecdsa/` (générer des clés, signer, vérifier ; formats
  hexadécimaux : 64 caractères pour la clé privée, 66 pour la clé publique, 128 pour la signature).

## EdDSA (Ed25519) : points à retenir

- Implémenté **from scratch** selon RFC 8032, puis comparé à la bibliothèque `cryptography`
  (mêmes clés et mêmes signatures, octet pour octet).
- Nonce **déterministe** (dérivé de la clé et du message) : pas de défaut de nonce possible.
- La vérification utilise l'équation avec cofacteur `8·S·B = 8·R + 8·k·A`, rejette `S >= L`
  (malléabilité) et rejette les clés publiques de **petit ordre** (plus strict que le RFC).
- Tests : vecteurs RFC 8032 (TEST 1, 2, 3), tests de sécurité, comparaison avec la bibliothèque.

## Répartition du travail

| Partie | Responsable |
|---|---|
| ECDSA et security/ | personne 1 |
| EdDSA, arithmétique modulaire, benchmarks, main.py, README | personne 2 |
| blockchain/ | personne 3 |