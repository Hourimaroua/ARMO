"""
tests/test_ecdsa.py : tests ECDSA (secp256k1) - courbe, vecteurs RFC 6979, signature/vérification
Lancer depuis la racine du projet :  python -m unittest tests.test_ecdsa -v
"""
import unittest

from ecdsa.api import cle_publique, generer_cles, signer, verifier
from ecdsa.curve import NIST_P256, SECP256K1
from ecdsa.keys import (get_public_key, public_key_from_bytes, public_key_to_bytes,
                        validate_public_key)
from ecdsa.signature import rfc6979_nonce, sign
from ecdsa.verification import verify

G, N = SECP256K1.G, SECP256K1.n


class TestCourbe(unittest.TestCase):
    def test_point_de_base_sur_la_courbe(self):
        for courbe in (SECP256K1, NIST_P256):
            self.assertTrue(courbe.is_on_curve(courbe.G))

    def test_ordre_du_point_de_base(self):
        for courbe in (SECP256K1, NIST_P256):
            self.assertIsNone(courbe.scalar_mult(courbe.n, courbe.G))             # n*G = O
            self.assertEqual(courbe.scalar_mult(courbe.n + 1, courbe.G), courbe.G)

    def test_neutre_et_opposé(self):
        self.assertEqual(SECP256K1.point_add(G, None), G)
        self.assertIsNone(SECP256K1.point_add(G, SECP256K1.point_neg(G)))

    def test_doubler_egal_addition(self):
        self.assertEqual(SECP256K1.scalar_mult(2, G), SECP256K1.point_add(G, G))

    def test_associativite_et_commutativite(self):
        P3 = SECP256K1.scalar_mult(3, G)
        P2 = SECP256K1.scalar_mult(2, G)
        self.assertEqual(SECP256K1.point_add(P2, G), P3)
        self.assertEqual(SECP256K1.point_add(G, P2), P3)

    def test_resultat_reste_sur_la_courbe(self):
        self.assertTrue(SECP256K1.is_on_curve(SECP256K1.scalar_mult(987654321, G)))

    def test_cle_publique_connue_2G(self):
        x, _ = get_public_key(2)
        self.assertEqual(x, 0xC6047F9441ED7D6D3045406E95C07CD85C778E4B8CEF3CA7ABAC09B95C709EE5)

    def test_encodage_decodage(self):
        pt = SECP256K1.scalar_mult(12345, G)
        self.assertEqual(public_key_from_bytes(public_key_to_bytes(pt)), pt)


# RFC 6979, annexe A.2.5 : ECDSA P-256 avec SHA-256 (la RFC ne fournit pas de vecteur secp256k1)
X_P256 = 0xC9AFA9D845BA75166B5C215767B1D6934E50C3DB36E89B127B8A622B120F6721
VECTEURS_RFC6979 = [
    ("sample", b"sample",
     0xA6E3C57DD01ABE90086538398355DD4C3B17AA873382B0F24D6129493D8AAD60,
     0xEFD48B2AACB6A8FD1140DD9CD45E81D69D2C877B56AAF991C34D0EA84EAF3716,
     0xF7CB1C942D657C41D436C7A1B6E29F65F3E900DBB9AFF4064DC4AB2F843ACDA8),
    ("test", b"test",
     0xD16B6AE827F17175E040871A1C7EC3500192C4C92677336EC2537ACAEE0008E0,
     0xF1ABB023518351CD71D881567B1EA663ED3EFCF6C5132B354F28D3B0B7D38367,
     0x019F4113742A2B14BD25926B49C649155F267E60D3814B4C0CC84250E46F0083),
]


class TestRFC6979(unittest.TestCase):
    def test_vecteurs(self):
        Q = get_public_key(X_P256, NIST_P256)
        for nom, msg, k, r, s in VECTEURS_RFC6979:
            with self.subTest(nom):
                self.assertEqual(rfc6979_nonce(X_P256, msg, NIST_P256), k)
                self.assertEqual(sign(X_P256, msg, curve=NIST_P256, low_s=False), (r, s))
                self.assertTrue(verify(Q, msg, (r, s), curve=NIST_P256))


class TestSignatureVerification(unittest.TestCase):
    def test_aller_retour(self):
        priv, pub = generer_cles()
        sig = signer(b"transaction de test", priv)
        self.assertTrue(verifier(b"transaction de test", sig, pub))

    def test_tailles(self):
        priv, pub = generer_cles()
        self.assertEqual((len(priv), len(pub), len(signer(b"m", priv))), (32, 33, 64))

    def test_cle_publique_derivee(self):
        priv, pub = generer_cles()
        self.assertEqual(cle_publique(priv), pub)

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

    def test_cle_publique_valide(self):
        _, pub = generer_cles()
        self.assertTrue(validate_public_key(public_key_from_bytes(pub)))


if __name__ == "__main__":
    unittest.main()