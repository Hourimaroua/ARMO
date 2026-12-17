"""
eddsa/keys.py : génération des clés Ed25519 (RFC 8032, section 5.1.5)

clé privée  = graine (seed) de 32 octets
clé publique = a * B, encodée sur 32 octets
"""
import os
import hashlib

from eddsa.curve import B, multiplication, encoder


def generer_cle_privee():
    """32 octets aléatoires."""
    return os.urandom(32)


def deriver_secret(seed):
    """seed -> (a, prefix).
    h = SHA-512(seed) ; a = première moitié (avec clamping) ; prefix = deuxième moitié."""
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8       # bits 0, 1, 2 à 0 (multiple de 8) et bits 254, 255 à 0
    a |= 1 << 254             # bit 254 à 1
    return a, h[32:]


def cle_publique(seed):
    """Clé publique (32 octets) à partir de la graine."""
    a, _ = deriver_secret(seed)
    return encoder(multiplication(a, B))


def generer_cles():
    """Retourne (cle_privee, cle_publique)."""
    seed = generer_cle_privee()
    return seed, cle_publique(seed)
