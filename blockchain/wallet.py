"""
blockchain/wallet.py : portefeuille de démonstration (ECDSA ou EdDSA).

ATTENTION : les clés privées sont stockées côté serveur uniquement pour
permettre la démonstration pédagogique. En production, une clé privée ne
quitte jamais le poste de son propriétaire.
"""
from dataclasses import dataclass

from .signing import get_scheme


@dataclass
class Wallet:
    """Paire de clés associée à un nom lisible et à un schéma de signature."""
    name: str
    scheme: str
    public_key: str    # hexadécimal
    private_key: str   # hexadécimal — stockage serveur pour la démo uniquement

    @classmethod
    def generate(cls, name: str, scheme: str) -> "Wallet":
        """Génère un nouveau portefeuille via l'adaptateur signing.get_scheme."""
        nom_propre = name.strip()
        if not nom_propre:
            raise ValueError("Le nom du portefeuille ne peut pas être vide.")
        adaptateur = get_scheme(scheme)
        priv_bytes, pub_bytes = adaptateur.generer_cles()
        return cls(
            name=nom_propre,
            scheme=adaptateur.name,
            public_key=pub_bytes.hex(),
            private_key=priv_bytes.hex(),
        )

    def private_key_bytes(self) -> bytes:
        return bytes.fromhex(self.private_key)

    def public_key_bytes(self) -> bytes:
        return bytes.fromhex(self.public_key)

    def to_public_dict(self) -> dict:
        """Représentation exposable par l'API (ne contient jamais la clé privée)."""
        return {
            "name": self.name,
            "scheme": self.scheme,
            "public_key": self.public_key,
        }

    def to_dict(self) -> dict:
        """Sérialisation complète pour persistance locale de démo uniquement."""
        return {
            "name": self.name,
            "scheme": self.scheme,
            "public_key": self.public_key,
            "private_key": self.private_key,  # démo uniquement
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Wallet":
        return cls(
            name=str(data["name"]),
            scheme=str(data["scheme"]),
            public_key=str(data["public_key"]),
            private_key=str(data["private_key"]),
        )
