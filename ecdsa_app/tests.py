"""Tests de l'interface web ECDSA. Lancer :  python manage.py test ecdsa_app"""
from django.test import SimpleTestCase
from django.urls import reverse


class TestInterfaceECDSA(SimpleTestCase):
    def setUp(self):
        self.url = reverse("ecdsa_index")

    def test_page_s_affiche(self):
        reponse = self.client.get(self.url)
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, "ECDSA (secp256k1)")

    def test_generer_signer_verifier(self):
        cles = self.client.post(self.url, {"action": "generer"}).context["cles"]
        self.assertEqual((len(cles["privee"]), len(cles["publique"])), (64, 66))

        signe = self.client.post(self.url, {"action": "signer", "message": "Alice -> Bob : 5",
                                            "cle_privee": cles["privee"]}).context["signature"]
        self.assertEqual(len(signe["valeur"]), 128)
        self.assertEqual(signe["cle_publique"], cles["publique"])

        donnees = {"action": "verifier", "message": "Alice -> Bob : 5",
                   "cle_publique": cles["publique"], "signature": signe["valeur"]}
        self.assertTrue(self.client.post(self.url, donnees).context["verification"]["valide"])

        donnees["message"] = "Alice -> Bob : 500"
        self.assertFalse(self.client.post(self.url, donnees).context["verification"]["valide"])

    def test_entrees_invalides(self):
        for donnees in (
            {"action": "signer", "message": "m", "cle_privee": "zz"},
            {"action": "signer", "message": "m", "cle_privee": "00" * 32},   # d = 0
            {"action": "verifier", "message": "m", "cle_publique": "02", "signature": "00"},
            {"action": "inconnue"},
        ):
            with self.subTest(donnees):
                self.assertIn("erreur", self.client.post(self.url, donnees).context)