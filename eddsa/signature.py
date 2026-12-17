"""
eddsa/signature.py : signature et vérification Ed25519 (RFC 8032, sections 5.1.6 et 5.1.7)

signer(message, cle_privee)              -> signature (64 octets : R || S)
verifier(message, signature, cle_pub)    -> True / False
Tous les arguments sont des octets (bytes).
"""
import hashlib

from eddsa.curve import B, L, addition, multiplication, encoder, decoder, est_ordre_faible
from eddsa.keys import deriver_secret, cle_publique


def _sha512_entier(donnees):
    """SHA-512 des données, lu comme un entier little-endian."""
    return int.from_bytes(hashlib.sha512(donnees).digest(), "little")


def signer(message, cle_privee):
    a, prefix = deriver_secret(cle_privee)
    A = cle_publique(cle_privee)

    r = _sha512_entier(prefix + message) % L                  # nonce déterministe
    R = encoder(multiplication(r, B))                         # R = r * B
    k = _sha512_entier(R + A + message) % L                   # défi
    S = (r + k * a) % L

    return R + S.to_bytes(32, "little")


def verifier(message, signature, cle_pub):
    if len(signature) != 64 or len(cle_pub) != 32:
        return False

    R_octets = signature[:32]
    S = int.from_bytes(signature[32:], "little")
    if S >= L:
        return False

    R = decoder(R_octets)
    A = decoder(cle_pub)
    if R is None or A is None:
        return False
    if est_ordre_faible(A):           # refuse les clés publiques de petit ordre (plus strict que le RFC)
        return False

    k = _sha512_entier(R_octets + cle_pub + message) % L

    # On vérifie 8*S*B == 8*(R + k*A)
    gauche = multiplication(8 * S, B)
    droite = multiplication(8, addition(R, multiplication(k, A)))
    return gauche == droite
