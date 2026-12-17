# Blockchain-ARMO

Projet du module ARMO (M1 SSI) : une blockchain minimale dont les transactions sont signées
avec **ECDSA (secp256k1)** ou **EdDSA (Ed25519)**, avec analyse de sécurité et comparaison.

## Structure

```
Blockchain-ARMO/
├── modular_arithmetic/arithmetic.py   Euclide étendu, inverse et exponentiation modulaires
├── ecdsa/                             ECDSA secp256k1 (curve, keys, signature, verification)
├── eddsa/                             EdDSA Ed25519 (curve, keys, signature)
├── blockchain/                        transaction, block, merkle, blockchain, pow
├── security/attacks.py                attaques (nonce ECDSA, malléabilité low-s, rejeu)
├── benchmarks/comparison.py           temps, tailles, débit de vérification
├── tests/                             tests unitaires (vecteurs RFC 6979 et RFC 8032)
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
python main.py bench                # comparaison des performances
python manage.py runserver          # interface web : http://127.0.0.1:8000/eddsa/
python manage.py test eddsa_app     # tests de la page web
python -m unittest discover -s tests -t .    # tous les tests (depuis la racine du projet)
```

## Interface commune des schémas de signature (tout en octets)

```python
generer_cles()                         -> (cle_privee, cle_publique)
signer(message, cle_privee)            -> signature
verifier(message, signature, cle_pub)  -> True / False
```

EdDSA : clés de 32 octets, signature de 64 octets (R || S).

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
