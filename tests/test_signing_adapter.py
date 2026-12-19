"""
tests/test_signing_adapter.py : tests de l'adaptateur blockchain/signing.py.

Les mêmes tests sont exécutés pour chaque schéma supporté (ECDSA et EdDSA)
afin de garantir qu'ils continueront de passer inchangés lorsque le package
ecdsa/ de Personne 1 remplacera l'implémentation temporaire.
"""
import unittest

from blockchain.signing import SCHEMAS_SUPPORTES, get_scheme


class TestSigningAdapter(unittest.TestCase):
    def test_schema_inconnu_leve_erreur(self):
        with self.assertRaises(ValueError):
            get_scheme("rsa")
        with self.assertRaises(ValueError):
            get_scheme("")

    def test_aller_retour_et_rejets_pour_chaque_schema(self):
        message = b"Alice envoie 10 coins a Bob"
        for nom in SCHEMAS_SUPPORTES:
            with self.subTest(scheme=nom):
                adaptateur = get_scheme(nom)
                priv, pub = adaptateur.generer_cles()
                self.assertIsInstance(priv, bytes)
                self.assertIsInstance(pub, bytes)

                sig = adaptateur.signer(message, priv)
                self.assertIsInstance(sig, bytes)
                self.assertTrue(adaptateur.verifier(message, sig, pub))

                # Message modifié -> refusé
                self.assertFalse(adaptateur.verifier(b"Alice envoie 100 coins a Bob", sig, pub))

                # Mauvaise clé publique -> refusé
                _, autre_pub = adaptateur.generer_cles()
                self.assertFalse(adaptateur.verifier(message, sig, autre_pub))

                # Signature altérée -> refusé
                sig_corrompue = bytearray(sig)
                sig_corrompue[0] ^= 0xFF
                self.assertFalse(adaptateur.verifier(message, bytes(sig_corrompue), pub))

                # Mauvaise longueur -> refusé
                self.assertFalse(adaptateur.verifier(message, sig[:-1], pub))
                self.assertFalse(adaptateur.verifier(message, sig, pub[:-1]))


if __name__ == "__main__":
    unittest.main()
