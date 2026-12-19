"""Vérification de signature ECDSA."""
import hashlib

from ecdsa.curve import SECP256K1
from ecdsa.keys import validate_public_key
from ecdsa.signature import hash_to_int
from ecdsa.modular import mod_inv


def verify(Q, msg: bytes, signature, curve=SECP256K1,
           hash_func=hashlib.sha256, strict_low_s: bool = False) -> bool:
    """Retourne True si (r, s) est une signature valide de msg pour la clé publique Q.

    strict_low_s : rejette aussi les signatures avec s > n/2 (règle anti-malléabilité de Bitcoin).
    """
    n = curve.n
    try:
        r, s = signature
    except (TypeError, ValueError):
        return False
    if not (1 <= r < n and 1 <= s < n):
        return False
    if strict_low_s and s > n // 2:
        return False
    if not validate_public_key(Q, curve):
        return False
    e = hash_to_int(msg, curve, hash_func)
    w = mod_inv(s, n)
    u1, u2 = (e * w) % n, (r * w) % n
    X = curve.point_add(curve.scalar_mult(u1, curve.G), curve.scalar_mult(u2, Q))   # X = u1*G + u2*Q
    if X is None:
        return False
    return X[0] % n == r