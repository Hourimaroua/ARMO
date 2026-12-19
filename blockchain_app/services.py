"""
blockchain_app/services.py : gestion de l'état unique en mémoire et persistance JSON.

Aucune base de données Django n'est utilisée : la blockchain et les portefeuilles
de démonstration sont sauvegardés de façon atomique dans data/blockchain_state.json.
"""
import copy
import json
import os
from pathlib import Path
import threading
import time

from django.conf import settings

from blockchain import (
    COINBASE_REWARD,
    DIFFICULTE_DEFAUT,
    Blockchain,
    BlockchainError,
    Transaction,
    Wallet,
    get_scheme,
)

STATE_FILE = Path(settings.BASE_DIR) / "data" / "blockchain_state.json"

_LOCK = threading.RLock()


class BlockchainService:
    """Service singleton encapsulant la blockchain, les portefeuilles et la persistance."""

    def __init__(self, state_path: Path | None = None):
        self.state_path: Path = Path(state_path) if state_path else STATE_FILE
        self.blockchain: Blockchain = Blockchain(default_difficulty=DIFFICULTE_DEFAUT)
        self.wallets: dict[str, Wallet] = {}
        self.load()

    def load(self) -> None:
        """Charge l'état depuis le JSON local (ou repart d'un état neuf si absent/invalide)."""
        with _LOCK:
            if not self.state_path.exists():
                self.blockchain = Blockchain(default_difficulty=DIFFICULTE_DEFAUT)
                self.wallets = {}
                return
            try:
                raw = json.loads(self.state_path.read_text(encoding="utf-8"))
                self.blockchain = Blockchain.from_dict(raw.get("blockchain", {}))
                self.wallets = {
                    name: Wallet.from_dict(w)
                    for name, w in raw.get("wallets", {}).items()
                }
            except (OSError, ValueError, KeyError, TypeError):
                # Fichier corrompu ou incomplet : repartir proprement sans planter
                self.blockchain = Blockchain(default_difficulty=DIFFICULTE_DEFAUT)
                self.wallets = {}

    def save(self) -> None:
        """Écrit l'état JSON de manière atomique."""
        with _LOCK:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "blockchain": self.blockchain.to_dict(),
                "wallets": {name: w.to_dict() for name, w in self.wallets.items()},
            }
            tmp_path = self.state_path.with_suffix(".json.tmp")
            tmp_path.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            os.replace(tmp_path, self.state_path)

    def reset(self) -> None:
        """Réinitialise complètement la chaîne et les portefeuilles."""
        with _LOCK:
            self.blockchain = Blockchain(default_difficulty=DIFFICULTE_DEFAUT)
            self.wallets = {}
            self.save()

    def resolve_wallet_name(self, pubkey: str) -> str | None:
        """Retrouve le nom lisible d'un portefeuille à partir de sa clé publique."""
        cible = pubkey.strip().lower()
        for name, w in self.wallets.items():
            if w.public_key.lower() == cible:
                return name
        return None

    def get_wallet_by_name(self, name: str) -> Wallet:
        nom = (name or "").strip()
        if nom not in self.wallets:
            raise BlockchainError("WALLET_NOT_FOUND", f"Portefeuille introuvable : « {nom} ».")
        return self.wallets[nom]

    def resolve_recipient_pubkey(self, to_value: str) -> str:
        """Accepte un nom de portefeuille existant ou une clé publique hexadécimale."""
        cible = (to_value or "").strip()
        if not cible:
            raise BlockchainError("BAD_RECIPIENT", "Le destinataire est obligatoire.")
        if cible in self.wallets:
            return self.wallets[cible].public_key
        try:
            octets = bytes.fromhex(cible)
        except ValueError:
            raise BlockchainError(
                "BAD_RECIPIENT",
                "Le destinataire doit être un nom de portefeuille connu ou une clé publique hexadécimale.",
            )
        if not octets:
            raise BlockchainError("BAD_RECIPIENT", "Clé publique destinataire vide.")
        return octets.hex()

    def serialize_tx(self, tx: Transaction, block_index: int | None = None, tx_index: int | None = None) -> dict:
        """Enrichit une transaction pour l'affichage (noms lisibles, tx_id, statut)."""
        data = tx.to_dict()
        data["tx_id"] = tx.tx_id()
        data["is_coinbase"] = tx.is_coinbase()
        data["sender_name"] = "Récompense de minage" if tx.is_coinbase() else self.resolve_wallet_name(tx.sender)
        data["recipient_name"] = self.resolve_wallet_name(tx.recipient)
        if block_index is not None:
            data["block_index"] = block_index
            data["status"] = "confirmed"
        else:
            data["block_index"] = None
            data["status"] = "pending"
        if tx_index is not None:
            data["tx_index"] = tx_index
        return data

    def serialize_block(self, bloc, include_checks: bool = False) -> dict:
        data = bloc.header_dict()
        data["hash"] = bloc.hash
        data["tx_count"] = len(bloc.transactions)
        data["transactions"] = [
            self.serialize_tx(tx, block_index=bloc.index, tx_index=idx)
            for idx, tx in enumerate(bloc.transactions)
        ]
        if include_checks:
            data["checks"] = self.blockchain.diagnose_block(bloc.index)
        return data

    def get_state(self) -> dict:
        with _LOCK:
            rapport = self.blockchain.validate()
            total_tx = sum(len(b.transactions) for b in self.blockchain.chain)
            last_block = self.blockchain.chain[-1]
            return {
                "height": len(self.blockchain.chain),
                "last_block_index": last_block.index,
                "last_block_hash": last_block.hash,
                "difficulty": self.blockchain.default_difficulty,
                "mempool_size": len(self.blockchain.mempool),
                "wallet_count": len(self.wallets),
                "total_transactions": total_tx,
                "valid": rapport["valid"],
                "validation_error": rapport["error"],
                "ecdsa_is_temporary": get_scheme("ecdsa").est_temporaire,
                "coinbase_reward": COINBASE_REWARD,
            }

    def list_wallets(self) -> list[dict]:
        with _LOCK:
            resultat = []
            for w in self.wallets.values():
                item = w.to_public_dict()
                item["balance"] = self.blockchain.balance_of(w.public_key)
                item["confirmed_balance"] = self.blockchain.confirmed_balance_of(w.public_key)
                item["pending_in"] = self.blockchain.pending_incoming_of(w.public_key)
                item["pending_out"] = self.blockchain.pending_outgoing_of(w.public_key)
                item["next_nonce"] = self.blockchain.next_nonce(w.public_key)
                resultat.append(item)
            return resultat

    def create_wallet(self, name: str, scheme: str) -> dict:
        with _LOCK:
            nom = (name or "").strip()
            if not nom:
                raise BlockchainError("BAD_WALLET_NAME", "Le nom du portefeuille est obligatoire.")
            if len(nom) > 40:
                raise BlockchainError("BAD_WALLET_NAME", "Le nom ne doit pas dépasser 40 caractères.")
            if nom in self.wallets:
                raise BlockchainError("WALLET_EXISTS", f"Un portefeuille nommé « {nom} » existe déjà.")
            try:
                wallet = Wallet.generate(nom, scheme)
            except ValueError as err:
                raise BlockchainError("UNKNOWN_SCHEME", str(err))
            self.wallets[nom] = wallet
            self.save()
            item = wallet.to_public_dict()
            item["balance"] = 0
            item["confirmed_balance"] = 0
            item["pending_in"] = 0
            item["pending_out"] = 0
            item["next_nonce"] = 0
            return item

    def create_and_add_transaction(self, from_wallet: str, to_value: str, amount) -> dict:
        with _LOCK:
            sender = self.get_wallet_by_name(from_wallet)
            recipient_pub = self.resolve_recipient_pubkey(to_value)

            if recipient_pub.lower() == sender.public_key.lower():
                raise BlockchainError(
                    "SAME_SENDER_RECIPIENT",
                    "Le destinataire doit être différent de l'expéditeur.",
                )

            if not isinstance(amount, int) or isinstance(amount, bool):
                if isinstance(amount, str) and amount.strip().lstrip("-").isdigit():
                    amount = int(amount.strip())
                else:
                    raise BlockchainError(
                        "BAD_AMOUNT",
                        "Le montant doit être un nombre entier strictement positif.",
                    )

            tx = Transaction(
                sender=sender.public_key,
                recipient=recipient_pub,
                amount=amount,
                nonce=self.blockchain.next_nonce(sender.public_key),
                timestamp=int(time.time()),
                scheme=sender.scheme,
            )
            tx.sign(sender.private_key_bytes())
            self.blockchain.add_transaction(tx)
            self.save()
            return self.serialize_tx(tx)

    def mine_block(self, miner_wallet: str, difficulty=None) -> dict:
        with _LOCK:
            miner = self.get_wallet_by_name(miner_wallet)
            diff = self.blockchain.default_difficulty if difficulty is None else difficulty
            if isinstance(diff, str) and diff.strip().isdigit():
                diff = int(diff.strip())
            if not isinstance(diff, int) or isinstance(diff, bool):
                raise BlockchainError("BAD_DIFFICULTY", "La difficulté doit être un entier entre 1 et 5.")
            bloc, tentatives, duree = self.blockchain.mine_block(miner.public_key, difficulty=diff)
            self.save()
            return {
                "block": self.serialize_block(bloc, include_checks=True),
                "attempts": tentatives,
                "duration_ms": round(duree * 1000, 2),
                "reward": COINBASE_REWARD,
                "miner_name": miner.name,
            }

    def verify_transaction(self, block_index: int, tx_index: int) -> dict:
        with _LOCK:
            if block_index < 0 or block_index >= len(self.blockchain.chain):
                raise BlockchainError("BLOCK_NOT_FOUND", f"Bloc {block_index} introuvable.")
            bloc = self.blockchain.chain[block_index]
            if tx_index < 0 or tx_index >= len(bloc.transactions):
                raise BlockchainError(
                    "TX_NOT_FOUND",
                    f"Transaction {tx_index} introuvable dans le bloc {block_index}.",
                )
            tx = bloc.transactions[tx_index]
            if tx.is_coinbase():
                return {
                    "block_index": block_index,
                    "tx_index": tx_index,
                    "is_coinbase": True,
                    "valid": tx_index == 0 and tx.amount == COINBASE_REWARD and not tx.signature,
                    "scheme": "coinbase",
                    "tx_id": tx.tx_id(),
                    "message": (
                        "Transaction coinbase valide (récompense de minage, non signée)."
                        if (tx_index == 0 and tx.amount == COINBASE_REWARD and not tx.signature)
                        else "Transaction coinbase invalide."
                    ),
                }
            valide = tx.verify()
            return {
                "block_index": block_index,
                "tx_index": tx_index,
                "is_coinbase": False,
                "valid": valide,
                "scheme": tx.scheme,
                "sender": tx.sender,
                "sender_name": self.resolve_wallet_name(tx.sender),
                "recipient_name": self.resolve_wallet_name(tx.recipient),
                "amount": tx.amount,
                "nonce": tx.nonce,
                "signature": tx.signature,
                "tx_id": tx.tx_id(),
                "message": (
                    f"Signature {tx.scheme.upper()} valide : l'expéditeur a bien signé cette transaction."
                    if valide
                    else f"Signature {tx.scheme.upper()} invalide : le contenu a été altéré ou la clé ne correspond pas."
                ),
            }

    def tamper_transaction(self, block_index: int, tx_index: int, new_amount) -> dict:
        with _LOCK:
            if block_index < 0 or block_index >= len(self.blockchain.chain):
                raise BlockchainError("BLOCK_NOT_FOUND", f"Bloc {block_index} introuvable.")
            bloc = self.blockchain.chain[block_index]
            if tx_index < 0 or tx_index >= len(bloc.transactions):
                raise BlockchainError(
                    "TX_NOT_FOUND",
                    f"Transaction {tx_index} introuvable dans le bloc {block_index}.",
                )
            if isinstance(new_amount, str) and new_amount.strip().lstrip("-").isdigit():
                new_amount = int(new_amount.strip())
            if not isinstance(new_amount, int) or isinstance(new_amount, bool) or new_amount <= 0:
                raise BlockchainError("BAD_AMOUNT", "Le nouveau montant doit être un entier positif.")
            tx = bloc.transactions[tx_index]
            ancien = tx.amount
            tx.amount = new_amount
            self.save()
            return {
                "block_index": block_index,
                "tx_index": tx_index,
                "old_amount": ancien,
                "new_amount": new_amount,
                "validation": self.blockchain.validate(),
            }

    def replay_transaction(self, block_index: int, tx_index: int) -> dict:
        with _LOCK:
            if block_index < 0 or block_index >= len(self.blockchain.chain):
                raise BlockchainError("BLOCK_NOT_FOUND", f"Bloc {block_index} introuvable.")
            bloc = self.blockchain.chain[block_index]
            if tx_index < 0 or tx_index >= len(bloc.transactions):
                raise BlockchainError(
                    "TX_NOT_FOUND",
                    f"Transaction {tx_index} introuvable dans le bloc {block_index}.",
                )
            tx = copy.deepcopy(bloc.transactions[tx_index])
            try:
                self.blockchain.add_transaction(tx)
                self.save()
                return {"accepted": True, "tx_id": tx.tx_id(), "error": None}
            except BlockchainError as err:
                return {
                    "accepted": False,
                    "tx_id": tx.tx_id(),
                    "error": {"code": err.code, "message": err.message},
                }

    def load_demo_data(self) -> dict:
        """Charge un scénario de démonstration propre (Alice ECDSA, Bob EdDSA, 3 blocs minés)."""
        with _LOCK:
            self.blockchain = Blockchain(default_difficulty=3)
            self.wallets = {}
            alice = self.create_wallet("Alice", "ecdsa")
            bob = self.create_wallet("Bob", "eddsa")
            # Bloc 1 : récompense pour Alice (50)
            self.blockchain.mine_block(alice["public_key"], difficulty=3)
            # Bloc 2 : récompense pour Bob (50)
            self.blockchain.mine_block(bob["public_key"], difficulty=3)
            # Deux transferts (un ECDSA, un EdDSA) dans le même bloc 3
            self.create_and_add_transaction("Alice", "Bob", 15)
            self.create_and_add_transaction("Bob", "Alice", 5)
            self.blockchain.mine_block(alice["public_key"], difficulty=3)
            self.save()
            return self.get_state()


_SERVICE_INSTANCE: BlockchainService | None = None


def get_service() -> BlockchainService:
    """Retourne l'instance unique du service blockchain."""
    global _SERVICE_INSTANCE
    if _SERVICE_INSTANCE is None:
        _SERVICE_INSTANCE = BlockchainService()
    return _SERVICE_INSTANCE


def set_service(service: BlockchainService | None) -> None:
    """Permet aux tests d'injecter un service isolé."""
    global _SERVICE_INSTANCE
    _SERVICE_INSTANCE = service
