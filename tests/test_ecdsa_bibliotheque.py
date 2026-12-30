"""
tests/test_ecdsa_bibliotheque.py : comparaison de NOTRE ECDSA (from scratch, secp256k1) avec une
bibliothèque de référence (paquet 'cryptography'), comme demandé dans l'énoncé.
Lancer :  python -m unittest tests.test_ecdsa_bibliotheque -v
"""
import os
import unittest

try:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import (decode_dss_signature,
                                                                 encode_dss_signature)
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    BIBLIOTHEQUE = True
except ImportError:
    BIBLIOTHEQUE = False

from ecdsa.api import cle_publique, generer_cles, signer, verifier
from ecdsa.curve import SECP256K1


@unittest.skipUnless(BIBLIOTHEQUE, "installer la bibliothèque : pip install cryptography")
class TestContreBibliotheque(unittest.TestCase):
    NB_ESSAIS = 10

    def _cle_lib(self, priv):
        return ec.derive_private_key(int.from_bytes(priv, "big"), ec.SECP256K1())

    def test_memes_cles_publiques(self):
        """Même clé privée => même clé publique (format compressé de 33 octets)."""
        for _ in range(self.NB_ESSAIS):
            priv, _ = generer_cles()
            pub_lib = self._cle_lib(priv).public_key().public_bytes(
                Encoding.X962, PublicFormat.CompressedPoint)
            self.assertEqual(cle_publique(priv), pub_lib)

    def test_la_bibliotheque_accepte_nos_signatures(self):
        for _ in range(self.NB_ESSAIS):
            priv, pub = generer_cles()
            message = os.urandom(40)
            r = int.from_bytes(signer(message, priv)[:32], "big")
            s = int.from_bytes(signer(message, priv)[32:], "big")
            cle_pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256K1(), pub)
            cle_pub.verify(encode_dss_signature(r, s), message, ec.ECDSA(hashes.SHA256()))  # lève si faux

    def test_nous_acceptons_les_signatures_de_la_bibliotheque(self):
        """La bibliothèque n'est pas déterministe : on vérifie seulement l'acceptation."""
        for _ in range(self.NB_ESSAIS):
            priv, pub = generer_cles()
            message = os.urandom(40)
            der = self._cle_lib(priv).sign(message, ec.ECDSA(hashes.SHA256()))
            r, s = decode_dss_signature(der)
            n = SECP256K1.n
            s_bas = min(s, n - s)
            sig = r.to_bytes(32, "big") + s_bas.to_bytes(32, "big")
            self.assertTrue(verifier(message, sig, pub))
            sig_haute = r.to_bytes(32, "big") + (n - s_bas).to_bytes(32, "big")
            self.assertFalse(verifier(message, sig_haute, pub))   # low-s imposé
            
    def test_nous_et_la_bibliotheque_rejetons_une_signature_modifiee(self):
        priv, pub = generer_cles()
        message = b"message"
        sig = bytearray(signer(message, priv))
        sig[40] ^= 1
        self.assertFalse(verifier(message, bytes(sig), pub))
        r, s = int.from_bytes(sig[:32], "big"), int.from_bytes(sig[32:], "big")
        cle_pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256K1(), pub)
        with self.assertRaises(InvalidSignature):
            cle_pub.verify(encode_dss_signature(r, s), message, ec.ECDSA(hashes.SHA256()))


if __name__ == "__main__":
    unittest.main()