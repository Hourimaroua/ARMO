"""
tests/test_eddsa.py : tests EdDSA (Ed25519)
Lancer depuis la racine du projet :  python -m unittest tests.test_eddsa -v
"""
import unittest

from eddsa.curve import B, L, NEUTRE, addition, multiplication, est_sur_la_courbe, encoder, decoder
from eddsa.keys import cle_publique, generer_cles
from eddsa.signature import signer, verifier


class TestCourbe(unittest.TestCase):
    def test_point_de_base_sur_la_courbe(self):
        self.assertTrue(est_sur_la_courbe(B))

    def test_neutre(self):
        self.assertEqual(addition(B, NEUTRE), B)

    def test_ordre_du_point_de_base(self):
        self.assertEqual(multiplication(L, B), NEUTRE)

    def test_encodage_decodage(self):
        pt = multiplication(12345, B)
        self.assertEqual(decoder(encoder(pt)), pt)


class TestRFC8032(unittest.TestCase):
    """RFC 8032, section 7.1, TEST 1 (message vide)."""
    SECRET = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    PUBLIC = bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
    SIGNATURE = bytes.fromhex(
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555f"
        "b8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
    )

    def test_cle_publique(self):
        self.assertEqual(cle_publique(self.SECRET), self.PUBLIC)

    def test_signature(self):
        self.assertEqual(signer(b"", self.SECRET), self.SIGNATURE)

    def test_verification(self):
        self.assertTrue(verifier(b"", self.SIGNATURE, self.PUBLIC))


class TestSignatureVerification(unittest.TestCase):
    def test_aller_retour(self):
        priv, pub = generer_cles()
        sig = signer(b"transaction de test", priv)
        self.assertTrue(verifier(b"transaction de test", sig, pub))

    def test_message_modifie_rejete(self):
        priv, pub = generer_cles()
        sig = signer(b"A envoie 5 a B", priv)
        self.assertFalse(verifier(b"A envoie 50 a B", sig, pub))

    def test_mauvaise_cle_rejetee(self):
        priv, _ = generer_cles()
        _, autre_pub = generer_cles()
        sig = signer(b"message", priv)
        self.assertFalse(verifier(b"message", sig, autre_pub))

    def test_signature_corrompue_rejetee(self):
        priv, pub = generer_cles()
        sig = bytearray(signer(b"message", priv))
        sig[10] ^= 1
        self.assertFalse(verifier(b"message", bytes(sig), pub))


if __name__ == "__main__":
    unittest.main()
