"""
modular_arithmetic/arithmetic.py : arithmétique modulaire de base (écrite sans pow(x, -1, m))

Fonctions partagées par ECDSA et EdDSA :
  - pgcd_etendu(a, b)                       -> (g, u, v) avec a*u + b*v = g = pgcd(a, b)
  - inverse_modulaire(a, m)                 -> a^(-1) mod m  (Euclide étendu)
  - exponentiation_modulaire(b, e, m)       -> b^e mod m     (square-and-multiply)
"""


def pgcd_etendu(a, b):
    """Algorithme d'Euclide étendu (version itérative).
    Retourne (g, u, v) tels que a*u + b*v = g = pgcd(a, b)."""
    r0, r1 = a, b
    u0, u1 = 1, 0
    v0, v1 = 0, 1
    while r1 != 0:
        q = r0 // r1
        r0, r1 = r1, r0 - q * r1
        u0, u1 = u1, u0 - q * u1
        v0, v1 = v1, v0 - q * v1
    return r0, u0, v0


def inverse_modulaire(a, m):
    """Inverse de a modulo m. Lève ValueError si pgcd(a, m) != 1."""
    a %= m
    g, u, _ = pgcd_etendu(a, m)
    if g != 1:
        raise ValueError("pas d'inverse modulaire : pgcd(a, m) != 1")
    return u % m


def exponentiation_modulaire(base, exposant, m):
    """base^exposant mod m par square-and-multiply (exposant >= 0)."""
    if exposant < 0:
        raise ValueError("exposant négatif non géré (utiliser inverse_modulaire)")
    resultat = 1 % m
    base %= m
    while exposant > 0:
        if exposant & 1:
            resultat = resultat * base % m   # multiply
        base = base * base % m               # square
        exposant >>= 1
    return resultat
