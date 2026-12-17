"""
eddsa/curve.py : la courbe d'Edwards d'Ed25519 (RFC 8032, section 5.1)

Équation : -x^2 + y^2 = 1 + d*x^2*y^2   (modulo p)
Un point est un couple (x, y). Le point neutre est (0, 1).
Toute l'arithmétique modulaire passe par modular_arithmetic/arithmetic.py.
"""
from modular_arithmetic.arithmetic import inverse_modulaire, exponentiation_modulaire

# ---------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------
P = 2**255 - 19                                          # nombre premier du corps
L = 2**252 + 27742317777372353535851937790883648493      # ordre du point de base
COFACTEUR = 8
NEUTRE = (0, 1)

D = (-121665 * inverse_modulaire(121666, P)) % P         # d = -121665 / 121666
RACINE_MOINS_1 = exponentiation_modulaire(2, (P - 1) // 4, P)   # racine carrée de -1


# ---------------------------------------------------------------
# Opérations sur les points
# ---------------------------------------------------------------
def est_sur_la_courbe(pt):
    """Vérifie que -x^2 + y^2 = 1 + d*x^2*y^2 (modulo P)."""
    x, y = pt
    return (-x * x + y * y - 1 - D * x * x * y * y) % P == 0


def addition(p1, p2):
    """Addition de deux points (formule unifiée et complète des courbes d'Edwards :
    aucun cas particulier, elle sert aussi à doubler un point).

        x3 = (x1*y2 + x2*y1) / (1 + d*x1*x2*y1*y2)
        y3 = (y1*y2 + x1*x2) / (1 - d*x1*x2*y1*y2)

    Astuce : une seule inversion pour les deux dénominateurs
    (1/a = b/(a*b) et 1/b = a/(a*b))."""
    x1, y1 = p1
    x2, y2 = p2
    t = D * x1 * x2 * y1 * y2 % P
    den_x = (1 + t) % P
    den_y = (1 - t) % P
    inv_produit = inverse_modulaire(den_x * den_y, P)
    x3 = (x1 * y2 + x2 * y1) * den_y % P * inv_produit % P
    y3 = (y1 * y2 + x1 * x2) * den_x % P * inv_produit % P
    return (x3, y3)


def multiplication(k, pt):
    """k * pt avec double-and-add (bits de k, du plus fort au plus faible)."""
    resultat = NEUTRE
    for bit in bin(k)[2:]:
        resultat = addition(resultat, resultat)      # doubler
        if bit == "1":
            resultat = addition(resultat, pt)        # ajouter
    return resultat


def est_ordre_faible(pt):
    """Vrai si le point est dans le sous-groupe de petit ordre (ordre divisant 8)."""
    return multiplication(COFACTEUR, pt) == NEUTRE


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
    x2 = u * inverse_modulaire(v, P) % P
    if x2 == 0:
        return None if signe == 1 else 0
    x = exponentiation_modulaire(x2, (P + 3) // 8, P)   # candidat (P = 5 mod 8)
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
BY = 4 * inverse_modulaire(5, P) % P
BX = recuperer_x(BY, 0)
B = (BX, BY)
