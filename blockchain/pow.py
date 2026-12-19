"""
blockchain/pow.py : preuve de travail simple (Proof of Work).

La difficulté correspond au nombre de chiffres hexadécimaux « 0 » requis
en tête du hash du bloc (plage autorisée : 1 à 5, défaut : 4).
"""
import time

from .block import Block

DIFFICULTE_DEFAUT = 4
DIFFICULTE_MIN = 1
DIFFICULTE_MAX = 5


def valider_difficulte(difficulty: int) -> int:
    """Vérifie que la difficulté est un entier entre DIFFICULTE_MIN et DIFFICULTE_MAX."""
    if not isinstance(difficulty, int) or isinstance(difficulty, bool):
        raise ValueError("La difficulté doit être un entier.")
    if difficulty < DIFFICULTE_MIN or difficulty > DIFFICULTE_MAX:
        raise ValueError(
            f"La difficulté doit être comprise entre {DIFFICULTE_MIN} et {DIFFICULTE_MAX}."
        )
    return difficulty


def verifier_pow(block_hash: str, difficulty: int) -> bool:
    """Vérifie que le hash commence bien par `difficulty` zéros hexadécimaux."""
    if not isinstance(block_hash, str) or difficulty < DIFFICULTE_MIN:
        return False
    return block_hash.startswith("0" * difficulty)


def mine(block: Block) -> tuple[int, float]:
    """Incrémente block.nonce jusqu'à ce que le hash satisfasse block.difficulty.

    Met à jour block.hash et retourne (nombre_tentatives, duree_secondes).
    """
    valider_difficulte(block.difficulty)
    cible = "0" * block.difficulty
    block.nonce = 0
    tentatives = 0
    t0 = time.perf_counter()

    while True:
        tentatives += 1
        candidat = block.compute_hash()
        if candidat.startswith(cible):
            block.hash = candidat
            duree = time.perf_counter() - t0
            return tentatives, duree
        block.nonce += 1
