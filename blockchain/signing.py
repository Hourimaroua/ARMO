"""
blockchain/signing.py : adaptateur mince vers les schémas de signature (ECDSA et EdDSA).

Interface commune (tout en octets) :
    generer_cles()                        -> (cle_privee, cle_publique)
    signer(message, cle_privee)           -> signature
    verifier(message, signature, cle_pub) -> True / False

Tout le code de blockchain/ et blockchain_app/ passe exclusivement par get_scheme(...).
Quand le package ecdsa/ de Personne 1 sera poussé, seul ce fichier devra être ajusté
si nécessaire.
"""
from dataclasses import dataclass
from typing import Callable

SCHEMAS_SUPPORTES = ("ecdsa", "eddsa")

# Conventions pour la version temporaire ECDSA (secp256k1, SHA-256)
ECDSA_PRIV_KEY_BYTES = 32       # entier big-endian sur 32 octets
ECDSA_PUB_KEY_BYTES = 65        # point SEC1 non compressé (0x04 || X || Y)
ECDSA_SIG_BYTES = 64            # signature brute r || s (32 + 32 octets, big-endian)
SECP256K1_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141


@dataclass(frozen=True)
class SignatureScheme:
    """Regroupe les trois fonctions de l'interface commune."""
    name: str
    generer_cles: Callable[[], tuple[bytes, bytes]]
    signer: Callable[[bytes, bytes], bytes]
    verifier: Callable[[bytes, bytes, bytes], bool]
    est_temporaire: bool = False


def _charger_eddsa() -> SignatureScheme:
    """Charge l'implémentation Ed25519 existante (Personne 2)."""
    from eddsa.keys import generer_cles
    from eddsa.signature import signer, verifier

    return SignatureScheme(
        name="eddsa",
        generer_cles=generer_cles,
        signer=signer,
        verifier=verifier,
        est_temporaire=False,
    )


def _charger_ecdsa_equipe() -> SignatureScheme | None:
    """Tente de charger le package ecdsa/ de Personne 1 s'il existe déjà."""
    try:
        from ecdsa.keys import generer_cles  # type: ignore[import-not-found]
        from ecdsa.signature import signer  # type: ignore[import-not-found]
        from ecdsa.verification import verifier  # type: ignore[import-not-found]
    except (ImportError, AttributeError):
        return None

    return SignatureScheme(
        name="ecdsa",
        generer_cles=generer_cles,
        signer=signer,
        verifier=verifier,
        est_temporaire=False,
    )


def _charger_ecdsa_temporaire() -> SignatureScheme:
    # TEMPORAIRE: remplacer par le package ecdsa/ de Personne 1
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils

    def generer_cles() -> tuple[bytes, bytes]:
        priv = ec.generate_private_key(ec.SECP256K1())
        priv_bytes = priv.private_numbers().private_value.to_bytes(ECDSA_PRIV_KEY_BYTES, "big")
        pub_bytes = priv.public_key().public_bytes(
            serialization.Encoding.X962,
            serialization.PublicFormat.UncompressedPoint,
        )
        return priv_bytes, pub_bytes

    def signer(message: bytes, cle_privee: bytes) -> bytes:
        if len(cle_privee) != ECDSA_PRIV_KEY_BYTES:
            raise ValueError(f"Clé privée ECDSA invalide ({len(cle_privee)} octets, attendu {ECDSA_PRIV_KEY_BYTES}).")
        d = int.from_bytes(cle_privee, "big")
        priv = ec.derive_private_key(d, ec.SECP256K1())
        der_sig = priv.sign(message, ec.ECDSA(hashes.SHA256()))
        r, s = utils.decode_dss_signature(der_sig)
        # Normalisation « low-s » pour limiter la malléabilité (cf. énoncé ARMO)
        if s > SECP256K1_ORDER // 2:
            s = SECP256K1_ORDER - s
        half = ECDSA_SIG_BYTES // 2
        return r.to_bytes(half, "big") + s.to_bytes(half, "big")

    def verifier(message: bytes, signature: bytes, cle_pub: bytes) -> bool:
        if len(signature) != ECDSA_SIG_BYTES or len(cle_pub) != ECDSA_PUB_KEY_BYTES:
            return False
        half = ECDSA_SIG_BYTES // 2
        r = int.from_bytes(signature[:half], "big")
        s = int.from_bytes(signature[half:], "big")
        if r <= 0 or r >= SECP256K1_ORDER or s <= 0 or s >= SECP256K1_ORDER:
            return False
        try:
            pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256K1(), cle_pub)
            der_sig = utils.encode_dss_signature(r, s)
            pub.verify(der_sig, message, ec.ECDSA(hashes.SHA256()))
            return True
        except (InvalidSignature, ValueError):
            return False

    return SignatureScheme(
        name="ecdsa",
        generer_cles=generer_cles,
        signer=signer,
        verifier=verifier,
        est_temporaire=True,
    )


def _charger_ecdsa() -> SignatureScheme:
    """Charge ecdsa/ de Personne 1 si disponible, sinon le substitut temporaire."""
    equipe = _charger_ecdsa_equipe()
    if equipe is not None:
        return equipe
    return _charger_ecdsa_temporaire()


def get_scheme(name: str) -> SignatureScheme:
    """Retourne l'adaptateur pour le schéma demandé ('ecdsa' ou 'eddsa')."""
    if not isinstance(name, str):
        raise ValueError(f"Schéma inconnu : {name!r}. Schémas supportés : {', '.join(SCHEMAS_SUPPORTES)}.")
    normalise = name.strip().lower()
    if normalise == "eddsa":
        return _charger_eddsa()
    if normalise == "ecdsa":
        return _charger_ecdsa()
    raise ValueError(f"Schéma inconnu : {name!r}. Schémas supportés : {', '.join(SCHEMAS_SUPPORTES)}.")
