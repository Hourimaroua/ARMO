"""
tests/test_blockchain.py : tests unitaires complets du module blockchain/.

Couvre : Merkle, PoW, validation de chaîne valide, altération de montant,
altération de previous_hash, altération de signature, rejeu d'une transaction
minée, solde insuffisant, bloc mixte ECDSA + EdDSA, et abus coinbase.
"""
import copy
import hashlib
import time
import unittest

from blockchain import (
    COINBASE_REWARD,
    Blockchain,
    BlockchainError,
    Transaction,
    Wallet,
    calculer_racine_merkle,
    mine,
    verifier_pow,
)


def _creer_tx_signee(sender: Wallet, recipient: Wallet, amount: int, nonce: int) -> Transaction:
    tx = Transaction(
        sender=sender.public_key,
        recipient=recipient.public_key,
        amount=amount,
        nonce=nonce,
        timestamp=int(time.time()),
        scheme=sender.scheme,
    )
    tx.sign(sender.private_key_bytes())
    return tx


class TestMerkle(unittest.TestCase):
    def test_liste_vide(self):
        self.assertEqual(calculer_racine_merkle([]), hashlib.sha256(b"").hexdigest())

    def test_nombre_impair_duplique_dernier(self):
        ids = ["aaa", "bbb", "ccc"]
        h01 = hashlib.sha256(b"aaabbb").hexdigest()
        h22 = hashlib.sha256(b"cccccc").hexdigest()
        attendu = hashlib.sha256((h01 + h22).encode("utf-8")).hexdigest()
        self.assertEqual(calculer_racine_merkle(ids), attendu)

    def test_modifier_une_transaction_change_la_racine(self):
        r1 = calculer_racine_merkle(["tx1", "tx2", "tx3"])
        r2 = calculer_racine_merkle(["tx1", "tx2_modifie", "tx3"])
        self.assertNotEqual(r1, r2)


class TestPowEtChain(unittest.TestCase):
    def setUp(self):
        self.bc = Blockchain(default_difficulty=2)
        self.alice = Wallet.generate("Alice", "ecdsa")
        self.bob = Wallet.generate("Bob", "eddsa")
        self.charlie = Wallet.generate("Charlie", "eddsa")

    def test_minage_respecte_difficulte(self):
        bloc, tentatives, duree = self.bc.mine_block(self.alice.public_key, difficulty=2)
        self.assertTrue(verifier_pow(bloc.hash, 2))
        self.assertTrue(bloc.hash.startswith("00"))
        self.assertGreaterEqual(tentatives, 1)
        self.assertGreaterEqual(duree, 0.0)
        self.assertEqual(self.bc.balance_of(self.alice.public_key), COINBASE_REWARD)

    def test_chaine_valide_mixte_ecdsa_et_eddsa(self):
        # Alice (ECDSA) et Bob (EdDSA) minent chacun un bloc pour obtenir 50 coins
        self.bc.mine_block(self.alice.public_key, difficulty=1)
        self.bc.mine_block(self.bob.public_key, difficulty=1)

        tx_ecdsa = _creer_tx_signee(self.alice, self.charlie, 12, nonce=0)
        tx_eddsa = _creer_tx_signee(self.bob, self.charlie, 8, nonce=0)
        self.bc.add_transaction(tx_ecdsa)
        self.bc.add_transaction(tx_eddsa)

        bloc, _, _ = self.bc.mine_block(self.alice.public_key, difficulty=2)
        self.assertEqual(len(bloc.transactions), 3)  # coinbase + ECDSA + EdDSA

        rapport = self.bc.validate()
        self.assertTrue(rapport["valid"])
        self.assertIsNone(rapport["error"])
        self.assertEqual(rapport["blocks_checked"], 4)
        self.assertEqual(rapport["signatures_checked"], 2)
        self.assertGreaterEqual(rapport["elapsed_ms"], 0.0)
        self.assertEqual(self.bc.balance_of(self.charlie.public_key), 20)
        self.assertEqual(self.bc.balance_of(self.alice.public_key), 88)
        self.assertEqual(self.bc.balance_of(self.bob.public_key), 42)

    def test_alteration_montant_detectee(self):
        self.bc.mine_block(self.alice.public_key, difficulty=1)
        tx = _creer_tx_signee(self.alice, self.bob, 10, nonce=0)
        self.bc.add_transaction(tx)
        self.bc.mine_block(self.alice.public_key, difficulty=1)

        # Cas 1 : montant modifié sans recalculer Merkle -> BAD_MERKLE au bloc 2
        copie1 = copy.deepcopy(self.bc)
        copie1.chain[2].transactions[1].amount = 999
        rapport1 = copie1.validate()
        self.assertFalse(rapport1["valid"])
        self.assertEqual(rapport1["error"]["block_index"], 2)
        self.assertEqual(rapport1["error"]["code"], "BAD_MERKLE")

        # Cas 2 : un attaquant recalcule Merkle + PoW mais ne peut pas forger la signature -> BAD_SIGNATURE
        copie2 = copy.deepcopy(self.bc)
        copie2.chain[2].transactions[1].amount = 20
        copie2.chain[2].merkle_root = copie2.chain[2].compute_merkle_root()
        mine(copie2.chain[2])
        rapport2 = copie2.validate()
        self.assertFalse(rapport2["valid"])
        self.assertEqual(rapport2["error"]["block_index"], 2)
        self.assertEqual(rapport2["error"]["code"], "BAD_SIGNATURE")

    def test_alteration_previous_hash_detectee(self):
        self.bc.mine_block(self.alice.public_key, difficulty=1)
        self.bc.mine_block(self.bob.public_key, difficulty=1)
        self.bc.chain[2].previous_hash = "f" * 64
        rapport = self.bc.validate()
        self.assertFalse(rapport["valid"])
        self.assertEqual(rapport["error"]["block_index"], 2)
        self.assertEqual(rapport["error"]["code"], "BAD_PREV_HASH")

    def test_alteration_signature_detectee(self):
        self.bc.mine_block(self.alice.public_key, difficulty=1)
        tx = _creer_tx_signee(self.alice, self.bob, 5, nonce=0)
        self.bc.add_transaction(tx)
        self.bc.mine_block(self.alice.public_key, difficulty=1)

        sig = bytearray.fromhex(self.bc.chain[2].transactions[1].signature)
        sig[0] ^= 0x01
        self.bc.chain[2].transactions[1].signature = bytes(sig).hex()
        # Si on laisse l'en-tête intact -> BAD_MERKLE ; si on remine -> BAD_SIGNATURE
        copie_reminee = copy.deepcopy(self.bc)
        copie_reminee.chain[2].merkle_root = copie_reminee.chain[2].compute_merkle_root()
        mine(copie_reminee.chain[2])

        self.assertEqual(self.bc.validate()["error"]["code"], "BAD_MERKLE")
        rapport_remine = copie_reminee.validate()
        self.assertFalse(rapport_remine["valid"])
        self.assertEqual(rapport_remine["error"]["block_index"], 2)
        self.assertEqual(rapport_remine["error"]["code"], "BAD_SIGNATURE")

    def test_rejeu_transaction_minee_rejete(self):
        self.bc.mine_block(self.alice.public_key, difficulty=1)
        tx = _creer_tx_signee(self.alice, self.bob, 10, nonce=0)
        self.bc.add_transaction(tx)
        self.bc.mine_block(self.alice.public_key, difficulty=1)

        rejeu = copy.deepcopy(tx)
        with self.assertRaises(BlockchainError) as ctx:
            self.bc.add_transaction(rejeu)
        self.assertEqual(ctx.exception.code, "BAD_NONCE")

    def test_solde_insuffisant_rejete(self):
        # Compte sans pièce
        tx = _creer_tx_signee(self.alice, self.bob, 1, nonce=0)
        with self.assertRaises(BlockchainError) as ctx:
            self.bc.add_transaction(tx)
        self.assertEqual(ctx.exception.code, "INSUFFICIENT_BALANCE")

        # Dépenses en attente cumulées dépassant le solde
        self.bc.mine_block(self.alice.public_key, difficulty=1)
        self.bc.add_transaction(_creer_tx_signee(self.alice, self.bob, 35, nonce=0))
        with self.assertRaises(BlockchainError) as ctx2:
            self.bc.add_transaction(_creer_tx_signee(self.alice, self.bob, 20, nonce=1))
        self.assertEqual(ctx2.exception.code, "INSUFFICIENT_BALANCE")

    def test_coinbase_frauduleuse_rejetee(self):
        # Dans le mempool
        fausse = Transaction.create_coinbase(self.alice.public_key, block_index=1)
        with self.assertRaises(BlockchainError) as ctx:
            self.bc.add_transaction(fausse)
        self.assertEqual(ctx.exception.code, "BAD_COINBASE")

        # Double coinbase dans un bloc miné
        self.bc.mine_block(self.alice.public_key, difficulty=1)
        self.bc.chain[1].transactions.append(
            Transaction.create_coinbase(self.alice.public_key, block_index=1)
        )
        self.bc.chain[1].merkle_root = self.bc.chain[1].compute_merkle_root()
        mine(self.bc.chain[1])
        rapport = self.bc.validate()
        self.assertFalse(rapport["valid"])
        self.assertEqual(rapport["error"]["code"], "BAD_COINBASE")
        self.assertEqual(rapport["error"]["block_index"], 1)

        # Coinbase avec mauvais montant
        bc2 = Blockchain(default_difficulty=1)
        bc2.mine_block(self.alice.public_key, difficulty=1)
        bc2.chain[1].transactions[0].amount = 1000
        bc2.chain[1].merkle_root = bc2.chain[1].compute_merkle_root()
        mine(bc2.chain[1])
        rapport2 = bc2.validate()
        self.assertFalse(rapport2["valid"])
        self.assertEqual(rapport2["error"]["code"], "BAD_COINBASE")

    def test_serialisation_json_aller_retour(self):
        self.bc.mine_block(self.alice.public_key, difficulty=1)
        self.bc.add_transaction(_creer_tx_signee(self.alice, self.bob, 15, nonce=0))
        restauree = Blockchain.from_dict(self.bc.to_dict())
        self.assertEqual(len(restauree.chain), 2)
        self.assertEqual(len(restauree.mempool), 1)
        self.assertTrue(restauree.validate()["valid"])


if __name__ == "__main__":
    unittest.main()
