"""
Tests de la page EdDSA.  Lancer :  python manage.py test eddsa_app
"""
from django.test import SimpleTestCase

from eddsa.keys import generer_cles
from eddsa.signature import signer


class TestPageEdDSA(SimpleTestCase):
    def test_la_page_s_affiche(self):
        reponse = self.client.get("/eddsa/")
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, "Générer")

    def test_generation_de_cles(self):
        reponse = self.client.post("/eddsa/", {"action": "generer"})
        cles = reponse.context["cles"]
        self.assertEqual((len(cles["privee"]), len(cles["publique"])), (64, 64))

    def test_signer_puis_verifier(self):
        priv, pub = generer_cles()
        rep = self.client.post("/eddsa/", {"action": "signer", "message": "bonjour", "cle_privee": priv.hex()})
        signature = rep.context["signature"]["valeur"]
        self.assertEqual(len(signature), 128)
        rep = self.client.post("/eddsa/", {"action": "verifier", "message": "bonjour",
                                           "cle_publique": pub.hex(), "signature": signature})
        self.assertTrue(rep.context["verification"]["valide"])

    def test_message_modifie_invalide(self):
        priv, pub = generer_cles()
        sig = signer("bonjour".encode(), priv).hex()
        rep = self.client.post("/eddsa/", {"action": "verifier", "message": "bonsoir",
                                           "cle_publique": pub.hex(), "signature": sig})
        self.assertFalse(rep.context["verification"]["valide"])

    def test_entree_invalide_affiche_une_erreur(self):
        rep = self.client.post("/eddsa/", {"action": "signer", "message": "x", "cle_privee": "pas-de-l-hexa"})
        self.assertIn("hexadécimal", rep.context["erreur"])
        rep = self.client.post("/eddsa/", {"action": "signer", "message": "x", "cle_privee": "abcd"})
        self.assertIn("32 octets", rep.context["erreur"])
