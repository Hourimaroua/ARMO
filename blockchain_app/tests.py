"""
blockchain_app/tests.py : tests de l'API JSON et du scénario complet de démonstration.
Lancer :  python manage.py test blockchain_app
"""
import json
from pathlib import Path
import tempfile

from django.test import SimpleTestCase

from .services import BlockchainService, set_service


class TestBlockchainAPI(SimpleTestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.state_path = Path(self._tmpdir.name) / "state.json"
        set_service(BlockchainService(state_path=self.state_path))

    def tearDown(self):
        set_service(None)
        self._tmpdir.cleanup()

    def _post_json(self, url: str, payload: dict):
        return self.client.post(
            url,
            data=json.dumps(payload),
            content_type="application/json",
        )

    def test_pages_html_se_chargent(self):
        for path in [
            "/blockchain/",
            "/blockchain/portefeuilles/",
            "/blockchain/envoyer/",
            "/blockchain/minage/",
            "/blockchain/chaine/",
            "/blockchain/validation/",
            "/blockchain/demo/",
            "/blockchain/attaques/",
            "/blockchain/performances/",
        ]:
            with self.subTest(path=path):
                rep = self.client.get(path)
                self.assertEqual(rep.status_code, 200)
                self.assertIn("csrftoken", rep.cookies)

    def test_scenario_demo_complet(self):
        # 1. Création d'un portefeuille ECDSA et d'un portefeuille EdDSA
        r1 = self._post_json("/blockchain/api/wallets", {"name": "Alice", "scheme": "ecdsa"})
        self.assertEqual(r1.status_code, 201)
        self.assertNotIn("private_key", r1.json()["data"])

        r2 = self._post_json("/blockchain/api/wallets", {"name": "Bob", "scheme": "eddsa"})
        self.assertEqual(r2.status_code, 201)
        self.assertNotIn("private_key", r2.json()["data"])

        # 2. Miner un bloc avec Alice comme mineur (reçoit 50)
        rm1 = self._post_json("/blockchain/api/mine", {"miner_wallet": "Alice", "difficulty": 1})
        self.assertEqual(rm1.status_code, 201)
        self.assertEqual(rm1.json()["data"]["block"]["index"], 1)

        # 3. Auto-transfert refusé
        rs = self._post_json(
            "/blockchain/api/transactions",
            {"from_wallet": "Alice", "to": "Alice", "amount": 5},
        )
        self.assertEqual(rs.status_code, 400)
        self.assertEqual(rs.json()["error"]["code"], "SAME_SENDER_RECIPIENT")

        # 4. Envoyer 12 d'Alice vers Bob
        rt = self._post_json(
            "/blockchain/api/transactions",
            {"from_wallet": "Alice", "to": "Bob", "amount": 12},
        )
        self.assertEqual(rt.status_code, 201)
        self.assertEqual(rt.json()["data"]["scheme"], "ecdsa")
        self.assertTrue(rt.json()["data"]["signature"])

        # 5. Mempool contient 1 transaction
        rmp = self.client.get("/blockchain/api/mempool")
        self.assertEqual(len(rmp.json()["data"]), 1)

        # 6. Miner le bloc 2
        rm2 = self._post_json("/blockchain/api/mine", {"miner_wallet": "Bob", "difficulty": 1})
        self.assertEqual(rm2.status_code, 201)
        self.assertEqual(rm2.json()["data"]["block"]["index"], 2)

        # 7. Vérifier la signature de la transaction (bloc 2, tx 1)
        rv = self._post_json(
            "/blockchain/api/verify-transaction",
            {"block_index": 2, "tx_index": 1},
        )
        self.assertTrue(rv.json()["data"]["valid"])

        # 8. Valider la chaîne entière -> valide
        rval = self._post_json("/blockchain/api/validate", {})
        self.assertTrue(rval.json()["data"]["valid"])

        # 9. Altérer le montant -> chaîne corrompue au bloc 2
        rtamp = self._post_json(
            "/blockchain/api/demo/tamper",
            {"block_index": 2, "tx_index": 1, "amount": 999},
        )
        self.assertFalse(rtamp.json()["data"]["validation"]["valid"])
        self.assertEqual(rtamp.json()["data"]["validation"]["error"]["block_index"], 2)

        # 10. Rejouer une transaction minée -> rejeté
        rrep = self._post_json(
            "/blockchain/api/demo/replay",
            {"block_index": 2, "tx_index": 1},
        )
        self.assertFalse(rrep.json()["data"]["accepted"])
        self.assertIsNotNone(rrep.json()["data"]["error"])

        # 11. Reset -> retour au bloc genèse seul
        rres = self._post_json("/blockchain/api/demo/reset", {})
        self.assertEqual(rres.json()["data"]["height"], 1)
        self.assertTrue(rres.json()["data"]["valid"])

    def test_mauvais_json_ne_plante_pas(self):
        rep = self.client.post(
            "/blockchain/api/wallets",
            data="{pas du json",
            content_type="application/json",
        )
        self.assertEqual(rep.status_code, 400)
        self.assertFalse(rep.json()["ok"])
        self.assertEqual(rep.json()["error"]["code"], "BAD_JSON")

    def test_bloc_introuvable(self):
        rep = self.client.get("/blockchain/api/blocks/99")
        self.assertEqual(rep.status_code, 404)
        self.assertEqual(rep.json()["error"]["code"], "BLOCK_NOT_FOUND")

    def test_attaques_et_performances(self):
        rn = self._post_json(
            "/blockchain/api/attacks/nonce-reuse",
            {"message1": "m1", "message2": "m2"},
        )
        self.assertEqual(rn.status_code, 200)
        self.assertTrue(rn.json()["data"]["same_r"])
        self.assertTrue(rn.json()["data"]["recovered_match"])
        self.assertTrue(rn.json()["data"]["rfc6979_prevents_reuse"])

        rm = self._post_json("/blockchain/api/attacks/malleability", {"message": "tx"})
        self.assertEqual(rm.status_code, 200)
        self.assertTrue(rm.json()["data"]["ecdsa_malleable_valid_without_low_s"])
        self.assertFalse(rm.json()["data"]["ecdsa_malleable_valid_with_low_s"])
        self.assertFalse(rm.json()["data"]["eddsa_s_plus_l_valid"])

        re = self._post_json("/blockchain/api/attacks/eddsa-resistance", {})
        self.assertEqual(re.status_code, 200)
        self.assertTrue(re.json()["data"]["deterministic_same_msg"])
        self.assertTrue(re.json()["data"]["small_order_detected"])
        self.assertTrue(re.json()["data"]["neutral_forged_sig_rejected"])

        rp = self._post_json("/blockchain/api/performances/run", {"iterations": 2})
        self.assertEqual(rp.status_code, 200)
        self.assertGreaterEqual(len(rp.json()["data"]["results"]), 2)
