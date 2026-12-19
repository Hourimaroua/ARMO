"""
blockchain/ : implémentation minimale d'une blockchain multi-schémas (ECDSA / EdDSA).

Modules :
  - signing.py     : adaptateur vers les schémas de signature (EdDSA existant, ECDSA temporaire)
  - transaction.py : structure Transaction, hachage canonique, coinbase
  - merkle.py      : calcul de la racine de Merkle (SHA-256)
  - block.py       : structure Block et hachage canonique de l'en-tête
  - pow.py         : preuve de travail simple (zéros hexadécimaux en tête)
  - wallet.py      : conteneur de portefeuille (clés privées stockées pour la démo uniquement)
  - blockchain.py  : classe Blockchain (soldes, nonces, mempool, minage, validation complète)
"""
from .block import Block
from .blockchain import Blockchain, BlockchainError
from .merkle import calculer_racine_merkle
from .pow import DIFFICULTE_DEFAUT, DIFFICULTE_MAX, DIFFICULTE_MIN, mine, verifier_pow
from .signing import SCHEMAS_SUPPORTES, get_scheme
from .transaction import COINBASE_REWARD, COINBASE_SENDER, Transaction
from .wallet import Wallet

__all__ = [
    "Block",
    "Blockchain",
    "BlockchainError",
    "COINBASE_REWARD",
    "COINBASE_SENDER",
    "DIFFICULTE_DEFAUT",
    "DIFFICULTE_MAX",
    "DIFFICULTE_MIN",
    "SCHEMAS_SUPPORTES",
    "Transaction",
    "Wallet",
    "calculer_racine_merkle",
    "get_scheme",
    "mine",
    "verifier_pow",
]
