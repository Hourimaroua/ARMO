"""
main.py : point d'entrée de la démonstration
    python main.py demo         -> génération de clés, signature et vérification EdDSA (Ed25519)
    python main.py demo-ecdsa   -> génération de clés, signature et vérification ECDSA (secp256k1)
    python main.py bench        -> comparaison des temps et des tailles
    python main.py tests        -> lance tous les tests unitaires
À compléter par le groupe : ajouter ici les démos blockchain et attaques.
"""
import sys
import unittest


def demo_eddsa():
    from eddsa.keys import generer_cles
    from eddsa.signature import signer, verifier

    priv, pub = generer_cles()
    message = b"Alice envoie 5 coins a Bob"
    signature = signer(message, priv)

    print("Clé privée       :", priv.hex())
    print("Clé publique     :", pub.hex())
    print("Message          :", message.decode())
    print("Signature        :", signature.hex())
    print("Vérification     :", verifier(message, signature, pub))
    print("Message modifié  :", verifier(b"Alice envoie 500 coins a Bob", signature, pub))


def demo_ecdsa():
    from ecdsa.api import generer_cles, signer, verifier

    priv, pub = generer_cles()
    message = b"Alice envoie 5 coins a Bob"
    signature = signer(message, priv)

    print("Clé privée       :", priv.hex())
    print("Clé publique     :", pub.hex(), "(compressée, 33 octets)")
    print("Message          :", message.decode())
    print("Signature (r||s) :", signature.hex())
    print("Vérification     :", verifier(message, signature, pub))
    print("Message modifié  :", verifier(b"Alice envoie 500 coins a Bob", signature, pub))


def lancer_tests():
    suite = unittest.defaultTestLoader.discover("tests", top_level_dir=".")
    unittest.TextTestRunner(verbosity=1).run(suite)


def main():
    commande = sys.argv[1] if len(sys.argv) > 1 else "demo"
    if commande == "demo":
        demo_eddsa()
    elif commande == "demo-ecdsa":
        demo_ecdsa()
    elif commande == "bench":
        from benchmarks.comparison import main as bench
        bench()
    elif commande == "tests":
        lancer_tests()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()