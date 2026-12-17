"""
benchmarks/comparison.py : évaluation expérimentale (énoncé, étape e)
Mesure pour chaque schéma : temps de génération de clés, de signature et de vérification,
tailles des clés et des signatures, et débit de vérification (signatures/s).

Schémas comparés :
  - EdDSA (notre code from scratch)
  - EdDSA (bibliothèque de référence 'cryptography'), si installée
  - ECDSA (code de la personne 1), si ses fonctions sont trouvées (voir charger_ecdsa)

Lancer depuis la racine :  python -m benchmarks.comparison
"""
import os
import time

MESSAGE = b"Alice envoie 5 coins a Bob | nonce=42"


def mesurer(nom, generer_cles, signer, verifier, n=10):
    """Retourne un dict de mesures. Les 3 fonctions travaillent sur des octets."""
    t0 = time.perf_counter()
    for _ in range(n):
        priv, pub = generer_cles()
    t_gen = (time.perf_counter() - t0) / n

    t0 = time.perf_counter()
    for _ in range(n):
        sig = signer(MESSAGE, priv)
    t_sign = (time.perf_counter() - t0) / n

    t0 = time.perf_counter()
    for _ in range(n):
        ok = verifier(MESSAGE, sig, pub)
    t_ver = (time.perf_counter() - t0) / n

    assert ok, f"{nom} : la vérification a échoué"
    return {"nom": nom, "gen_ms": t_gen * 1000, "sign_ms": t_sign * 1000,
            "ver_ms": t_ver * 1000, "taille_cle_pub": len(pub),
            "taille_cle_priv": len(priv), "taille_sig": len(sig),
            "debit_ver": 1 / t_ver if t_ver > 0 else float("inf")}


def charger_eddsa():
    from eddsa.keys import generer_cles
    from eddsa.signature import signer, verifier
    return generer_cles, signer, verifier


def charger_bibliotheque():
    """Ed25519 de la bibliothèque 'cryptography' (référence)."""
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
        from cryptography.hazmat.primitives import serialization as s
        from cryptography.exceptions import InvalidSignature
    except ImportError:
        return None

    def generer_cles():
        seed = os.urandom(32)
        pub = Ed25519PrivateKey.from_private_bytes(seed).public_key().public_bytes(
            s.Encoding.Raw, s.PublicFormat.Raw)
        return seed, pub

    def signer(message, seed):
        return Ed25519PrivateKey.from_private_bytes(seed).sign(message)

    def verifier(message, signature, pub):
        try:
            Ed25519PublicKey.from_public_bytes(pub).verify(signature, message)
            return True
        except InvalidSignature:
            return False

    return generer_cles, signer, verifier


def charger_ecdsa():
    """À ADAPTER avec la personne 1 : les noms des fonctions de son dossier ecdsa/.
    Interface convenue : generer_cles() -> (priv, pub) ; signer(msg, priv) ; verifier(msg, sig, pub)."""
    try:
        from ecdsa.keys import generer_cles
        from ecdsa.signature import signer
        from ecdsa.verification import verifier
        return generer_cles, signer, verifier
    except (ImportError, AttributeError):
        return None


def afficher(resultats):
    print(f"{'Schéma':<28}{'keygen':>10}{'sign':>10}{'verify':>10}{'pub':>6}{'priv':>6}{'sig':>6}{'verif/s':>10}")
    print(f"{'':<28}{'(ms)':>10}{'(ms)':>10}{'(ms)':>10}{'(o)':>6}{'(o)':>6}{'(o)':>6}")
    for r in resultats:
        print(f"{r['nom']:<28}{r['gen_ms']:>10.2f}{r['sign_ms']:>10.2f}{r['ver_ms']:>10.2f}"
              f"{r['taille_cle_pub']:>6}{r['taille_cle_priv']:>6}{r['taille_sig']:>6}{r['debit_ver']:>10.1f}")


def main(n=10):
    resultats = [mesurer("EdDSA (from scratch)", *charger_eddsa(), n=n)]

    bib = charger_bibliotheque()
    if bib:
        resultats.append(mesurer("EdDSA (bibliothèque)", *bib, n=n))
    else:
        print("(bibliothèque de référence absente : pip install cryptography)")

    ecdsa = charger_ecdsa()
    if ecdsa:
        resultats.append(mesurer("ECDSA (from scratch)", *ecdsa, n=n))
    else:
        print("(ECDSA non branché : voir charger_ecdsa() avec la personne 1)")

    afficher(resultats)
    print("\nDébit de validation d'un bloc ~ verif/s : un bloc de N transactions "
          "demande N vérifications de signature.")
    return resultats


if __name__ == "__main__":
    main()
