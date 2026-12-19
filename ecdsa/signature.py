"""Signature ECDSA (FIPS 186-4 / SEC1) avec nonce déterministe RFC 6979."""
import hashlib
import hmac

from ecdsa.curve import SECP256K1
from ecdsa.modular import mod_inv


def hash_to_int(msg: bytes, curve, hash_func=hashlib.sha256) -> int:
    """e = bits les plus à gauche du haché, tronqués à la taille de n (bits2int de la RFC 6979)."""
    digest = hash_func(msg).digest()
    e = int.from_bytes(digest, "big")
    excess = len(digest) * 8 - curve.n.bit_length()
    return e >> excess if excess > 0 else e


def rfc6979_nonce(d: int, msg: bytes, curve=SECP256K1, hash_func=hashlib.sha256) -> int:
    """Nonce k déterministe (HMAC-DRBG, RFC 6979 §3.2) : dépend de (d, message), jamais réutilisé
    pour deux messages différents et indépendant de la qualité de l'aléa."""
    qlen = (curve.n.bit_length() + 7) // 8
    h1 = hash_func(msg).digest()
    hlen = len(h1)
    x = d.to_bytes(qlen, "big")
    h = (hash_to_int(msg, curve, hash_func) % curve.n).to_bytes(qlen, "big")   # bits2octets
    V = b"\x01" * hlen
    K = b"\x00" * hlen
    K = hmac.new(K, V + b"\x00" + x + h, hash_func).digest()
    V = hmac.new(K, V, hash_func).digest()
    K = hmac.new(K, V + b"\x01" + x + h, hash_func).digest()
    V = hmac.new(K, V, hash_func).digest()
    while True:
        T = b""
        while len(T) < qlen:
            V = hmac.new(K, V, hash_func).digest()
            T += V
        k = int.from_bytes(T[:qlen], "big") >> (qlen * 8 - curve.n.bit_length())
        if 1 <= k < curve.n:
            return k
        K = hmac.new(K, V + b"\x00", hash_func).digest()
        V = hmac.new(K, V, hash_func).digest()


def sign(d: int, msg: bytes, k: int = None, curve=SECP256K1,
         hash_func=hashlib.sha256, low_s: bool = True):
    """Signe msg avec la clé privée d. Retourne (r, s).

    k      : nonce imposé (pour la démonstration de l'attaque sur le nonce) ;
             par défaut il est calculé selon la RFC 6979.
    low_s  : normalise s dans [1, n/2] (contre-mesure à la malléabilité).
    """
    n = curve.n
    if not 1 <= d < n:
        raise ValueError("clé privée hors de [1, n-1]")
    e = hash_to_int(msg, curve, hash_func)
    if k is None:
        k = rfc6979_nonce(d, msg, curve, hash_func)
    if not 1 <= k < n:
        raise ValueError("nonce hors de [1, n-1]")
    R = curve.scalar_mult(k, curve.G)                 # R = k*G
    r = R[0] % n                                      # r = x(R) mod n
    if r == 0:
        raise ValueError("r = 0 : choisir un autre nonce")
    s = (mod_inv(k, n) * (e + r * d)) % n             # s = k^-1 (e + r d) mod n
    if s == 0:
        raise ValueError("s = 0 : choisir un autre nonce")
    if low_s and s > n // 2:
        s = n - s
    return r, s