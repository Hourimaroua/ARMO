"""
tests/test_ecdsa_securite.py : propriétés de sécurité d'ECDSA demandées par l'énoncé
(nonce RFC 6979, attaque par réutilisation de nonce, malléabilité (r, s) et contre-mesure low-s,
clés publiques et signatures invalides)
Lancer :  python -m unittest tests.test_ecdsa_securite -v
"""
import unittest

from ecdsa.api import generer_cles, signer, verifier
from ecdsa.curve import SECP256K1
from ecdsa.keys import generate_keypair, public_key_from_bytes, public_key_to_bytes
from ecdsa.signature import hash_to_int, sign
from ecdsa.verification import verify
from ecdsa.modular import mod_inv

N = SECP256K1.n


class TestNonce(unittest.TestCase):
    """Avec RFC 6979, le nonce dépend de (clé privée, message) : pas de défaut d'aléa possible."""

    def test_meme_message_meme_signature(self):
        d, _ = generate_keypair()
        self.assertEqual(sign(d, b"msg"), sign(d, b"msg"))

    def test_messages_differents_nonces_differents(self):
        d, _ = generate_keypair()
        r1, _ = sign(d, b"message 1")
        r2, _ = sign(d, b"message 2")
        self.assertNotEqual(r1, r2)    # r = x(k*G) : r différent <=> nonce différent


class TestAttaqueNonceReutilise(unittest.TestCase):
    """Si le MÊME nonce k signe deux messages, la clé privée se déduit :
        s1 - s2 = k^-1 (e1 - e2)  =>  k = (e1 - e2) / (s1 - s2)  puis  d = (s1*k - e1) / r."""

    def test_recuperation_de_la_cle_privee(self):
        d, Q = generate_keypair()
        k = 0x1234567890ABCDEF1234567890ABCDEF1234567890ABCDEF1234567890ABCDEF   # nonce fautif réutilisé
        m1, m2 = b"Alice -> Bob : 10", b"Alice -> Carl : 20"
        r1, s1 = sign(d, m1, k=k, low_s=False)
        r2, s2 = sign(d, m2, k=k, low_s=False)
        self.assertEqual(r1, r2)                          # signe visible : même r
        e1, e2 = hash_to_int(m1, SECP256K1), hash_to_int(m2, SECP256K1)
        k_trouve = (e1 - e2) * mod_inv(s1 - s2, N) % N
        d_trouve = (s1 * k_trouve - e1) * mod_inv(r1, N) % N
        self.assertEqual(k_trouve, k)
        self.assertEqual(d_trouve, d)

    def test_rfc6979_empeche_la_reutilisation(self):
        d, _ = generate_keypair()
        r1, _ = sign(d, b"m1", low_s=False)
        r2, _ = sign(d, b"m2", low_s=False)
        self.assertNotEqual(r1, r2)


class TestMalleabilite(unittest.TestCase):
    def test_signatures_produites_en_low_s(self):
        d, _ = generate_keypair()
        for i in range(15):
            _, s = sign(d, f"tx{i}".encode())
            self.assertLessEqual(s, N // 2)

    def test_r_et_n_moins_s_restent_valides_sans_low_s(self):
        """(r, s) et (r, n - s) vérifient la même équation : malléabilité de ECDSA."""
        d, Q = generate_keypair()
        r, s = sign(d, b"message")
        self.assertTrue(verify(Q, b"message", (r, s)))
        self.assertTrue(verify(Q, b"message", (r, N - s)))

    def test_low_s_strict_rejette_la_variante_malleable(self):
        d, Q = generate_keypair()
        r, s = sign(d, b"message")
        self.assertTrue(verify(Q, b"message", (r, s), strict_low_s=True))
        self.assertFalse(verify(Q, b"message", (r, N - s), strict_low_s=True))


class TestEntreesInvalides(unittest.TestCase):
    def test_r_ou_s_hors_plage_rejetes(self):
        d, Q = generate_keypair()
        for sig in [(0, 1), (1, 0), (N, 1), (1, N), (N + 5, 7)]:
            self.assertFalse(verify(Q, b"m", sig))

    def test_cle_publique_hors_courbe_rejetee(self):
        _, Q = generate_keypair()
        faux = (Q[0], (Q[1] + 1) % SECP256K1.p)
        self.assertFalse(verify(faux, b"m", (1, 1)))

    def test_cle_publique_infini_rejetee(self):
        self.assertFalse(verify(None, b"m", (1, 1)))

    def test_mauvaises_longueurs_et_formats(self):
        priv, pub = generer_cles()
        sig = signer(b"m", priv)
        self.assertFalse(verifier(b"m", sig[:-1], pub))
        self.assertFalse(verifier(b"m", sig, pub[:-1]))
        self.assertFalse(verifier(b"m", sig, b"\x04" + pub[1:]))         # préfixe invalide

    def test_x_sans_point_sur_la_courbe_rejete(self):
        priv, _ = generer_cles()
        sig = signer(b"m", priv)
        for x in range(1, 50):                                           # trouve un x sans y
            try:
                public_key_from_bytes(b"\x02" + x.to_bytes(32, "big"))
            except ValueError:
                self.assertFalse(verifier(b"m", sig, b"\x02" + x.to_bytes(32, "big")))
                return
        self.fail("aucun x invalide trouvé")

    def test_cle_privee_invalide(self):
        for d in (0, N, N + 1):
            with self.assertRaises(ValueError):
                sign(d, b"m")


if __name__ == "__main__":
    unittest.main()