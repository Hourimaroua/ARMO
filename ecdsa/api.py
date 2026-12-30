"""Interface « octets » d'ECDSA, convenue avec le benchmark et la blockchain.

  generer_cles()               -> (priv: 32 octets, pub: 33 octets compressée)
  cle_publique(priv)           -> pub: 33 octets
  signer(msg, priv)            -> signature: 64 octets (r || s)
  verifier(msg, sig, pub)      -> bool
"""
from ecdsa.curve import SECP256K1
from ecdsa.keys import generate_keypair, get_public_key, public_key_to_bytes, public_key_from_bytes
from ecdsa.signature import sign
from ecdsa.verification import verify


def generer_cles():
    d, Q = generate_keypair()
    return d.to_bytes(32, "big"), public_key_to_bytes(Q)


def cle_publique(priv: bytes) -> bytes:
    """Clé publique compressée (33 octets) correspondant à la clé privée (32 octets)."""
    if len(priv) != 32:
        raise ValueError("la clé privée doit faire 32 octets")
    return public_key_to_bytes(get_public_key(int.from_bytes(priv, "big")))


def signer(msg: bytes, priv: bytes) -> bytes:
    r, s = sign(int.from_bytes(priv, "big"), msg)
    return r.to_bytes(32, "big") + s.to_bytes(32, "big")


def verifier(msg: bytes, sig: bytes, pub: bytes) -> bool:
    if len(sig) != 64:
        return False
    try:
        Q = public_key_from_bytes(pub)
    except ValueError:
        return False
    r, s = int.from_bytes(sig[:32], "big"), int.from_bytes(sig[32:], "big")
    return verify(Q, msg, (r, s), SECP256K1, strict_low_s=True)