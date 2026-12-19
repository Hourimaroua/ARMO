"""
blockchain/merkle.py : calcul de la racine de Merkle (SHA-256).

Règles :
  - feuilles = tx_id (chaîne hex) de chaque transaction
  - si un niveau a un nombre impair de nœuds, on duplique le dernier
  - on hache chaque paire (gauche + droite) en UTF-8 avec SHA-256
  - une liste vide retourne SHA-256(b"")
"""
import hashlib
from typing import Iterable


def _hacher_paire(gauche: str, droite: str) -> str:
    return hashlib.sha256((gauche + droite).encode("utf-8")).hexdigest()


def calculer_racine_merkle(tx_ids: Iterable[str]) -> str:
    """Calcule la racine de Merkle à partir d'une liste d'identifiants de transactions."""
    niveau = list(tx_ids)
    if not niveau:
        return hashlib.sha256(b"").hexdigest()

    while len(niveau) > 1:
        if len(niveau) % 2 == 1:
            niveau.append(niveau[-1])
        niveau = [
            _hacher_paire(niveau[i], niveau[i + 1])
            for i in range(0, len(niveau), 2)
        ]

    return niveau[0]
