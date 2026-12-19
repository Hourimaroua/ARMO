"""Courbes elliptiques de Weierstrass y^2 = x^3 + a*x + b sur Fp (coordonnées affines).

Le point à l'infini (élément neutre) est représenté par None.
Deux courbes sont fournies :
  - SECP256K1 : celle de Bitcoin / Ethereum (utilisée par la blockchain)
  - NIST_P256 : sert uniquement à valider l'implémentation avec les vecteurs officiels de la RFC 6979
"""
from ecdsa.modular import mod_inv


class Curve:
    def __init__(self, name, p, a, b, gx, gy, n, h=1):
        self.name, self.p, self.a, self.b = name, p, a, b
        self.G = (gx, gy)
        self.n = n          # ordre du point de base G
        self.h = h          # cofacteur

    def is_on_curve(self, pt) -> bool:
        if pt is None:
            return True
        x, y = pt
        if not (0 <= x < self.p and 0 <= y < self.p):
            return False
        return (y * y - (x * x * x + self.a * x + self.b)) % self.p == 0

    def point_neg(self, pt):
        if pt is None:
            return None
        x, y = pt
        return (x, (-y) % self.p)

    def point_add(self, p1, p2):
        """Loi de groupe : gère l'infini, P + (-P) = infini et le doublement P + P."""
        if p1 is None:
            return p2
        if p2 is None:
            return p1
        x1, y1 = p1
        x2, y2 = p2
        p = self.p
        if x1 == x2:
            if (y1 + y2) % p == 0:          # P + (-P) = O  (couvre aussi y = 0)
                return None
            lam = (3 * x1 * x1 + self.a) * mod_inv(2 * y1, p) % p   # tangente (doublement)
        else:
            lam = (y2 - y1) * mod_inv(x2 - x1, p) % p               # sécante
        x3 = (lam * lam - x1 - x2) % p
        y3 = (lam * (x1 - x3) - y1) % p
        return (x3, y3)

    def scalar_mult(self, k: int, pt):
        """Multiplication scalaire k*P par double-and-add (parcours des bits de k, poids faible d'abord)."""
        if k < 0:
            return self.scalar_mult(-k, self.point_neg(pt))
        result, addend = None, pt
        while k:
            if k & 1:
                result = self.point_add(result, addend)
            addend = self.point_add(addend, addend)
            k >>= 1
        return result


SECP256K1 = Curve(
    "secp256k1",
    p=2**256 - 2**32 - 977,
    a=0,
    b=7,
    gx=0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
    gy=0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8,
    n=0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141,
)

NIST_P256 = Curve(
    "P-256",
    p=0xFFFFFFFF00000001000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFF,
    a=0xFFFFFFFF00000001000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFC,
    b=0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B,
    gx=0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
    gy=0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5,
    n=0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551,
)