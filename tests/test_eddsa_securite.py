"""
tests/test_eddsa_securite.py : propriétés de sécurité d'EdDSA demandées par l'énoncé
(nonce déterministe, malléabilité, cofacteur et sous-groupes de petit ordre, encodages invalides)
Lancer :  python -m unittest tests.test_eddsa_securite -v
"""
import unittest

from eddsa.curve import B, L, P, NEUTRE, addition, multiplication, encoder, decoder, est_ordre_faible
from eddsa.keys import generer_cles
from eddsa.signature import signer, verifier


class TestNonceDeterministe(unittest.TestCase):
    """Pas de nombre aléatoire à la signature : pas de défaut de nonce possible
    (contrairement à ECDSA, où un nonce réutilisé ou biaisé révèle la clé privée)."""

    def test_meme_message_meme_signature(self):
        priv, _ = generer_cles()
        self.assertEqual(signer(b"msg", priv), signer(b"msg", priv))

    def test_messages_differents_nonces_differents(self):
        priv, _ = generer_cles()
        R1 = signer(b"message 1", priv)[:32]
        R2 = signer(b"message 2", priv)[:32]
        self.assertNotEqual(R1, R2)    # le nonce dépend du message : jamais réutilisé


class TestMalleabilite(unittest.TestCase):
    def test_S_plus_L_rejete(self):
        """(R, S) et (R, S + L) vérifieraient la même équation : on rejette S >= L."""
        priv, pub = generer_cles()
        sig = signer(b"message", priv)
        S = int.from_bytes(sig[32:], "little")
        sig_malleable = sig[:32] + (S + L).to_bytes(32, "little")
        self.assertTrue(verifier(b"message", sig, pub))
        self.assertFalse(verifier(b"message", sig_malleable, pub))

    def test_S_egal_L_rejete(self):
        priv, pub = generer_cles()
        sig = signer(b"message", priv)
        self.assertFalse(verifier(b"message", sig[:32] + L.to_bytes(32, "little"), pub))


class TestPetitOrdreEtCofacteur(unittest.TestCase):
    def test_point_de_base_pas_d_ordre_faible(self):
        self.assertFalse(est_ordre_faible(B))

    def test_neutre_et_ordre_2_sont_d_ordre_faible(self):
        self.assertTrue(est_ordre_faible(NEUTRE))            # ordre 1
        self.assertTrue(est_ordre_faible((0, P - 1)))        # ordre 2

    def test_cle_publique_d_ordre_faible_rejetee(self):
        """Avec A = point neutre, R = neutre et S = 0, l'équation 8SB = 8R + 8kA est vraie
        pour n'importe quel message : on rejette donc les clés publiques de petit ordre."""
        A = encoder(NEUTRE)
        fausse_signature = encoder(NEUTRE) + (0).to_bytes(32, "little")
        self.assertFalse(verifier(b"n'importe quoi", fausse_signature, A))

    def test_equation_sans_cofacteur_pour_signature_honnete(self):
        """Pour une vraie signature, S*B = R + k*A (le facteur 8 ne change rien)."""
        import hashlib
        from eddsa.keys import cle_publique
        priv, pub = generer_cles()
        sig = signer(b"message", priv)
        S = int.from_bytes(sig[32:], "little")
        k = int.from_bytes(hashlib.sha512(sig[:32] + pub + b"message").digest(), "little") % L
        gauche = multiplication(S, B)
        droite = addition(decoder(sig[:32]), multiplication(k, decoder(pub)))
        self.assertEqual(gauche, droite)


class TestEncodagesInvalides(unittest.TestCase):
    def test_y_hors_du_corps_rejete(self):
        self.assertIsNone(decoder(P.to_bytes(32, "little")))      # y = P >= P

    def test_mauvaises_longueurs(self):
        priv, pub = generer_cles()
        sig = signer(b"m", priv)
        self.assertFalse(verifier(b"m", sig[:-1], pub))
        self.assertFalse(verifier(b"m", sig, pub[:-1]))
        self.assertIsNone(decoder(b"\x00" * 31))

    def test_R_invalide_rejete(self):
        priv, pub = generer_cles()
        sig = signer(b"m", priv)
        faux = P.to_bytes(32, "little") + sig[32:]
        self.assertFalse(verifier(b"m", faux, pub))


if __name__ == "__main__":
    unittest.main()
