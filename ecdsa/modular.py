"""ecdsa/modular.py : adaptateur vers l'arithmétique modulaire PARTAGÉE du projet
(modular_arithmetic/arithmetic.py, commune à ECDSA et EdDSA).

Les autres fichiers d'ECDSA importent mod_inv et mod_sqrt_p3mod4 d'ici : si le module partagé
change de nom ou de fonctions, il n'y a que ce fichier à adapter.
"""
import importlib

try:
    from modular_arithmetic import arithmetic as _arithmetic
except ModuleNotFoundError:      # dossier nommé « Modular_Arithmetic » (casse différente sous Windows)
    _arithmetic = importlib.import_module("Modular_Arithmetic.arithmetic")


def mod_inv(a: int, m: int) -> int:
    """Inverse de a modulo m (Euclide étendu du module partagé). ValueError si non inversible."""
    return _arithmetic.inverse_modulaire(a, m)


def mod_sqrt_p3mod4(a: int, p: int) -> int:
    """Racine carrée modulo p premier avec p ≡ 3 (mod 4) (cas de secp256k1 et P-256)."""
    r = _arithmetic.exponentiation_modulaire(a, (p + 1) // 4, p)
    if (r * r) % p != a % p:
        raise ValueError("a n'est pas un résidu quadratique modulo p")
    return r