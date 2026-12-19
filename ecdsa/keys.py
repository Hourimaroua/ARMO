"""Génération de clés ECDSA et (dé)sérialisation de la clé publique."""
import secrets

from ecdsa.curve import SECP256K1
from ecdsa.modular import mod_sqrt_p3mod4


def generate_private_key(curve=SECP256K1) -> int:
    """Clé privée d uniformément tirée dans [1, n-1] (CSPRNG du système)."""
    return secrets.randbelow(curve.n - 1) + 1


def get_public_key(d: int, curve=SECP256K1):
    """Clé publique Q = d*G."""
    if not 1 <= d < curve.n:
        raise ValueError("clé privée hors de [1, n-1]")
    return curve.scalar_mult(d, curve.G)


def generate_keypair(curve=SECP256K1):
    d = generate_private_key(curve)
    return d, get_public_key(d, curve)


def validate_public_key(Q, curve=SECP256K1) -> bool:
    """Q valide : pas l'infini, sur la courbe, et n*Q = infini (appartient au sous-groupe d'ordre n)."""
    if Q is None or not curve.is_on_curve(Q):
        return False
    return curve.scalar_mult(curve.n, Q) is None


def public_key_to_bytes(Q) -> bytes:
    """Format compressé SEC1 (33 octets) : 0x02/0x03 selon la parité de y, puis x."""
    x, y = Q
    return bytes([2 + (y & 1)]) + x.to_bytes(32, "big")


def public_key_from_bytes(data: bytes, curve=SECP256K1):
    """Inverse de public_key_to_bytes (décompression de y)."""
    if len(data) != 33 or data[0] not in (2, 3):
        raise ValueError("format de clé publique compressée invalide")
    x = int.from_bytes(data[1:], "big")
    y = mod_sqrt_p3mod4(x**3 + curve.a * x + curve.b, curve.p)
    if (y & 1) != (data[0] & 1):
        y = curve.p - y
    return (x, y)