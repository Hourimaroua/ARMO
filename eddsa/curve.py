"""
eddsa/curve.py : la courbe d'Edwards d'Ed25519 (RFC 8032, section 5.1)

Équation : -x^2 + y^2 = 1 + d*x^2*y^2   (modulo p)
Un point est un couple (x, y). Le point neutre est (0, 1).
"""

# ---------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------
P = 2**255 - 19                                          # nombre premier du corps
L = 2**252 + 27742317777372353535851937790883648493      # ordre du point de base
NEUTRE = (0, 1)


def inv(x):
    """Inverse modulaire de x modulo P (petit théorème de Fermat : x^(P-2)).
    Tu peux la remplacer par ta fonction d'Euclide étendu de
    modular_arithmetic/arithmetic.py, le résultat est le même."""
    return pow(x % P, P - 2, P)


D = (-121665 * inv(121666)) % P                          # d = -121665/121666
RACINE_MOINS_1 = pow(2, (P - 1) // 4, P)                 # racine carrée de -1 modulo P


# ---------------------------------------------------------------
# Opérations sur les points
# ---------------------------------------------------------------
def est_sur_la_courbe(pt):
    """Vérifie que -x^2 + y^2 = 1 + d*x^2*y^2 (modulo P)."""
    x, y = pt
    return (-x * x + y * y - 1 - D * x * x * y * y) % P == 0


def addition(p1, p2):
    """Addition de deux points. Sert aussi à doubler (addition(P, P))."""
    x1, y1 = p1
    x2, y2 = p2
    t = D * x1 * x2 * y1 * y2 % P
    x3 = (x1 * y2 + x2 * y1) * inv(1 + t) % P
    y3 = (y1 * y2 + x1 * x2) * inv(1 - t) % P
    return (x3, y3)


def multiplication(k, pt):
    """k * pt avec l'algorithme double-and-add (bits de k, du plus fort au plus faible)."""
    resultat = NEUTRE
    for bit in bin(k)[2:]:
        resultat = addition(resultat, resultat)      # doubler
        if bit == "1":
            resultat = addition(resultat, pt)        # ajouter
    return resultat


# ---------------------------------------------------------------
# Encodage / décodage d'un point sur 32 octets
# ---------------------------------------------------------------
def recuperer_x(y, signe):
    """Retrouve x à partir de y : x^2 = (y^2 - 1) / (d*y^2 + 1).
    'signe' est la parité voulue pour x (0 ou 1). Retourne None si impossible."""
    if y >= P:
        return None
    u = (y * y - 1) % P
    v = (D * y * y + 1) % P
    x2 = u * inv(v) % P
    if x2 == 0:
        return None if signe == 1 else 0
    x = pow(x2, (P + 3) // 8, P)                     # candidat de racine carrée (P = 5 mod 8)
    if (x * x - x2) % P != 0:
        x = x * RACINE_MOINS_1 % P
    if (x * x - x2) % P != 0:
        return None                                  # x2 n'est pas un carré : y invalide
    if (x & 1) != signe:
        x = P - x
    return x


def encoder(pt):
    """Point -> 32 octets : y en little-endian, bit de poids fort = parité de x."""
    x, y = pt
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def decoder(octets):
    """32 octets -> point (x, y), ou None si l'encodage est invalide."""
    if len(octets) != 32:
        return None
    n = int.from_bytes(octets, "little")
    signe = n >> 255
    y = n & ((1 << 255) - 1)
    x = recuperer_x(y, signe)
    if x is None:
        return None
    return (x, y)


# ---------------------------------------------------------------
# Point de base B : y = 4/5, x pair
# ---------------------------------------------------------------
BY = 4 * inv(5) % P
BX = recuperer_x(BY, 0)
B = (BX, BY)
