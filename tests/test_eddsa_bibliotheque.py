"""
tests/test_eddsa_bibliotheque.py : comparaison de NOTRE Ed25519 (from scratch) avec une
bibliothèque de référence (paquet 'cryptography'), comme demandé dans l'énoncé.
Lancer :  python -m unittest tests.test_eddsa_bibliotheque -v
"""
import os
import unittest

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
    from cryptography.hazmat.primitives import serialization
    from cryptography.exceptions import InvalidSignature
    BIBLIOTHEQUE = True
except ImportError:
    BIBLIOTHEQUE = False

from eddsa.keys import cle_publique
from eddsa.signature import signer, verifier


@unittest.skipUnless(BIBLIOTHEQUE, "installer la bibliothèque : pip install cryptography")
class TestContreBibliotheque(unittest.TestCase):
    NB_ESSAIS = 15

    def _pub_bibliotheque(self, seed):
        cle = Ed25519PrivateKey.from_private_bytes(seed)
        return cle, cle.public_key().public_bytes(serialization.Encoding.Raw,
                                                  serialization.PublicFormat.Raw)

    def test_memes_cles_et_memes_signatures(self):
        """Ed25519 est déterministe : à graine et message égaux, les octets doivent être identiques."""
        for i in range(self.NB_ESSAIS):
            seed = os.urandom(32)
            message = os.urandom(i * 7)             # longueurs 0, 7, 14, ...
            cle_lib, pub_lib = self._pub_bibliotheque(seed)
            self.assertEqual(cle_publique(seed), pub_lib)
            self.assertEqual(signer(message, seed), cle_lib.sign(message))

    def test_la_bibliotheque_accepte_nos_signatures(self):
        for _ in range(self.NB_ESSAIS):
            seed, message = os.urandom(32), os.urandom(40)
            _, pub = self._pub_bibliotheque(seed)
            Ed25519PublicKey.from_public_bytes(pub).verify(signer(message, seed), message)  # lève si faux

    def test_nous_acceptons_les_signatures_de_la_bibliotheque(self):
        for _ in range(self.NB_ESSAIS):
            seed, message = os.urandom(32), os.urandom(40)
            cle_lib, pub = self._pub_bibliotheque(seed)
            self.assertTrue(verifier(message, cle_lib.sign(message), pub))

    def test_nous_et_la_bibliotheque_rejetons_une_signature_modifiee(self):
        seed, message = os.urandom(32), b"message"
        cle_lib, pub = self._pub_bibliotheque(seed)
        sig = bytearray(cle_lib.sign(message))
        sig[5] ^= 1
        self.assertFalse(verifier(message, bytes(sig), pub))
        with self.assertRaises(InvalidSignature):
            Ed25519PublicKey.from_public_bytes(pub).verify(bytes(sig), message)


if __name__ == "__main__":
    unittest.main()
