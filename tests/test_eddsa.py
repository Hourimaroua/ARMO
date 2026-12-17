"""
tests/test_eddsa.py : tests EdDSA (Ed25519) - courbe, vecteurs RFC 8032, signature/vérification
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

    def test_doubler_egal_addition(self):
        self.assertEqual(multiplication(2, B), addition(B, B))

    def test_resultat_reste_sur_la_courbe(self):
        self.assertTrue(est_sur_la_courbe(multiplication(987654321, B)))

    def test_encodage_decodage(self):
        pt = multiplication(12345, B)
        self.assertEqual(decoder(encoder(pt)), pt)


# RFC 8032, section 7.1 : (clé privée, clé publique, message, signature), tout en hexadécimal
VECTEURS_RFC8032 = [
    ("TEST 1 (message vide)",
     "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
     "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
     "",
     "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555f"
     "b8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"),
    ("TEST 2 (1 octet)",
     "4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
     "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c",
     "72",
     "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da"
     "085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"),
    ("TEST 3 (2 octets)",
     "c5aa8df43f9f837bedb7442f31dcb7b166d38535076f094b85ce3a2e0b4458f7",
     "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025",
     "af82",
     "6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac"
     "18ff9b538d16f290ae67f760984dc6594a7c15e9716ed28dc027beceea1ec40a"),
]


class TestRFC8032(unittest.TestCase):
    def test_vecteurs(self):
        for nom, sk, pk, msg, sig in VECTEURS_RFC8032:
            with self.subTest(nom):
                sk, pk, msg, sig = (bytes.fromhex(v) for v in (sk, pk, msg, sig))
                self.assertEqual(cle_publique(sk), pk)
                self.assertEqual(signer(msg, sk), sig)
                self.assertTrue(verifier(msg, sig, pk))


class TestSignatureVerification(unittest.TestCase):
    def test_aller_retour(self):
        priv, pub = generer_cles()
        sig = signer(b"transaction de test", priv)
        self.assertTrue(verifier(b"transaction de test", sig, pub))

    def test_tailles(self):
        priv, pub = generer_cles()
        self.assertEqual((len(priv), len(pub), len(signer(b"m", priv))), (32, 32, 64))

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
