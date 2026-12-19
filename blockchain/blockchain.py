"""
blockchain/blockchain.py : gestion de la chaîne, du mempool, des soldes,
du minage et de la validation complète depuis le bloc genèse.
"""
import time

from .block import Block
from .merkle import calculer_racine_merkle
from .pow import DIFFICULTE_DEFAUT, mine, valider_difficulte, verifier_pow
from .signing import SCHEMAS_SUPPORTES, get_scheme
from .transaction import COINBASE_REWARD, COINBASE_SENDER, Transaction

GENESIS_PREV_HASH = "0" * 64
GENESIS_TIMESTAMP = 0
GENESIS_DIFFICULTY = 1


class BlockchainError(ValueError):
    """Erreur métier explicite portant un code normalisé."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def creer_bloc_genese() -> Block:
    """Construit le bloc genèse fixe et vide (index 0)."""
    racine = calculer_racine_merkle([])
    bloc = Block(
        index=0,
        timestamp=GENESIS_TIMESTAMP,
        previous_hash=GENESIS_PREV_HASH,
        merkle_root=racine,
        difficulty=GENESIS_DIFFICULTY,
        nonce=0,
        transactions=[],
        hash="",
    )
    bloc.hash = bloc.compute_hash()
    return bloc


def _normaliser_pubkey(pubkey: str) -> str:
    return pubkey.strip().lower() if isinstance(pubkey, str) else ""


def _est_entier_strict(valeur) -> bool:
    return isinstance(valeur, int) and not isinstance(valeur, bool)


class Blockchain:
    """Blockchain minimale supportant ECDSA et EdDSA dans le même réseau."""

    def __init__(
        self,
        default_difficulty: int = DIFFICULTE_DEFAUT,
        chain: list[Block] | None = None,
        mempool: list[Transaction] | None = None,
    ):
        valider_difficulte(default_difficulty)
        self.default_difficulty = default_difficulty
        self.chain: list[Block] = list(chain) if chain is not None else [creer_bloc_genese()]
        self.mempool: list[Transaction] = list(mempool) if mempool is not None else []

    def confirmed_balance_of(self, pubkey: str) -> int:
        """Solde calculé uniquement à partir des blocs confirmés."""
        cible = _normaliser_pubkey(pubkey)
        solde = 0
        for bloc in self.chain:
            for tx in bloc.transactions:
                if _normaliser_pubkey(tx.recipient) == cible:
                    solde += tx.amount
                if not tx.is_coinbase() and _normaliser_pubkey(tx.sender) == cible:
                    solde -= tx.amount
        return solde

    def pending_incoming_of(self, pubkey: str) -> int:
        """Montant en attente de réception dans le mempool."""
        cible = _normaliser_pubkey(pubkey)
        return sum(
            tx.amount
            for tx in self.mempool
            if not tx.is_coinbase() and _normaliser_pubkey(tx.recipient) == cible
        )

    def pending_outgoing_of(self, pubkey: str) -> int:
        """Montant en attente d'envoi dans le mempool."""
        cible = _normaliser_pubkey(pubkey)
        return sum(
            tx.amount
            for tx in self.mempool
            if not tx.is_coinbase() and _normaliser_pubkey(tx.sender) == cible
        )

    def balance_of(self, pubkey: str) -> int:
        """Solde disponible : confirmé moins dépenses en attente (évite la double dépense)."""
        return self.confirmed_balance_of(pubkey) - self.pending_outgoing_of(pubkey)

    def next_nonce(self, pubkey: str) -> int:
        """Prochain nonce attendu pour un expéditeur (confirmées + en attente)."""
        cible = _normaliser_pubkey(pubkey)
        max_nonce = -1
        for bloc in self.chain:
            for tx in bloc.transactions:
                if not tx.is_coinbase() and _normaliser_pubkey(tx.sender) == cible:
                    if _est_entier_strict(tx.nonce) and tx.nonce > max_nonce:
                        max_nonce = tx.nonce
        for tx in self.mempool:
            if not tx.is_coinbase() and _normaliser_pubkey(tx.sender) == cible:
                if _est_entier_strict(tx.nonce) and tx.nonce > max_nonce:
                    max_nonce = tx.nonce
        return max_nonce + 1

    def add_transaction(self, tx: Transaction) -> None:
        """Valide et ajoute une transaction signée au mempool."""
        if not isinstance(tx, Transaction):
            raise BlockchainError("BAD_TRANSACTION", "Objet transaction invalide.")

        # 1. Refuser toute fausse transaction coinbase dans le mempool
        if tx.is_coinbase() or _normaliser_pubkey(tx.sender) == COINBASE_SENDER.lower():
            raise BlockchainError(
                "BAD_COINBASE",
                "Une transaction coinbase ne peut être créée que lors du minage d'un bloc.",
            )

        # 2. Montant entier strictement positif
        if not _est_entier_strict(tx.amount) or tx.amount <= 0:
            raise BlockchainError(
                "BAD_AMOUNT",
                "Le montant doit être un nombre entier strictement positif.",
            )

        # 3. Destinataire présent
        if not tx.recipient or not _normaliser_pubkey(tx.recipient):
            raise BlockchainError(
                "BAD_RECIPIENT",
                "La clé publique du destinataire est obligatoire.",
            )

        # 4. Schéma supporté
        try:
            get_scheme(tx.scheme)
        except ValueError:
            raise BlockchainError(
                "UNKNOWN_SCHEME",
                f"Schéma de signature inconnu : « {tx.scheme} » (attendu : {', '.join(SCHEMAS_SUPPORTES)}).",
            )

        # 5. Vérification de la signature cryptographique
        if not tx.verify():
            raise BlockchainError(
                "BAD_SIGNATURE",
                "Signature cryptographique invalide : les données ne correspondent pas à la clé publique.",
            )

        # 6. Protection contre le rejeu : le nonce doit être exactement le prochain attendu
        attendu = self.next_nonce(tx.sender)
        if not _est_entier_strict(tx.nonce) or tx.nonce != attendu:
            if _est_entier_strict(tx.nonce) and tx.nonce < attendu:
                msg = (
                    f"Rejeu détecté (nonce déjà utilisé) : nonce reçu {tx.nonce}, "
                    f"nonce attendu {attendu}."
                )
            else:
                msg = f"Nonce invalide : nonce reçu {tx.nonce}, nonce attendu {attendu}."
            raise BlockchainError("BAD_NONCE", msg)

        # 7. Solde suffisant (en tenant compte des dépenses déjà en attente)
        solde_dispo = self.balance_of(tx.sender)
        if solde_dispo < tx.amount:
            raise BlockchainError(
                "INSUFFICIENT_BALANCE",
                f"Solde insuffisant : disponible {solde_dispo}, demandé {tx.amount}.",
            )

        self.mempool.append(tx)

    def mine_block(
        self,
        miner_pubkey: str,
        difficulty: int | None = None,
    ) -> tuple[Block, int, float]:
        """Prend les transactions du mempool, ajoute la coinbase, mine et ajoute le bloc."""
        miner = _normaliser_pubkey(miner_pubkey)
        if not miner:
            raise BlockchainError("BAD_MINER", "La clé publique du mineur est invalide.")

        diff = self.default_difficulty if difficulty is None else difficulty
        try:
            valider_difficulte(diff)
        except ValueError as err:
            raise BlockchainError("BAD_DIFFICULTY", str(err))

        index = len(self.chain)
        timestamp = int(time.time())
        coinbase = Transaction.create_coinbase(
            miner_pubkey=miner,
            block_index=index,
            reward=COINBASE_REWARD,
            timestamp=timestamp,
        )
        transactions = [coinbase] + list(self.mempool)
        merkle_root = calculer_racine_merkle(tx.tx_id() for tx in transactions)

        bloc = Block(
            index=index,
            timestamp=timestamp,
            previous_hash=self.chain[-1].hash,
            merkle_root=merkle_root,
            difficulty=diff,
            nonce=0,
            transactions=transactions,
            hash="",
        )
        tentatives, duree = mine(bloc)
        self.chain.append(bloc)
        self.mempool = []
        return bloc, tentatives, duree

    def _erreur(
        self,
        block_index: int,
        tx_index: int | None,
        code: str,
        message: str,
        blocks_checked: int,
        signatures_checked: int,
        t0: float,
    ) -> dict:
        return {
            "valid": False,
            "blocks_checked": blocks_checked,
            "signatures_checked": signatures_checked,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000, 3),
            "error": {
                "block_index": block_index,
                "tx_index": tx_index,
                "code": code,
                "message": message,
            },
        }

    def validate(self) -> dict:
        """Re-vérifie intégralement la chaîne depuis le bloc genèse.

        Retourne :
            {valid, blocks_checked, signatures_checked, elapsed_ms, error}
        où error est None ou {block_index, tx_index, code, message}.
        """
        t0 = time.perf_counter()
        blocks_checked = 0
        signatures_checked = 0
        soldes: dict[str, int] = {}
        nonces: dict[str, int] = {}

        if not self.chain:
            return self._erreur(
                0, None, "BAD_HASH", "La chaîne est vide (bloc genèse manquant).", 0, 0, t0
            )

        # --- Vérification du bloc genèse (index 0) ---
        genese = self.chain[0]
        blocks_checked = 1
        if genese.index != 0 or genese.previous_hash != GENESIS_PREV_HASH:
            return self._erreur(
                0,
                None,
                "BAD_PREV_HASH",
                "Le bloc genèse est invalide (index ou hash précédent incorrect).",
                blocks_checked,
                signatures_checked,
                t0,
            )
        if genese.transactions:
            return self._erreur(
                0,
                0,
                "BAD_COINBASE",
                "Le bloc genèse doit être vide.",
                blocks_checked,
                signatures_checked,
                t0,
            )
        if genese.merkle_root != calculer_racine_merkle([]):
            return self._erreur(
                0,
                None,
                "BAD_MERKLE",
                "La racine de Merkle du bloc genèse est invalide.",
                blocks_checked,
                signatures_checked,
                t0,
            )
        if genese.hash != genese.compute_hash():
            return self._erreur(
                0,
                None,
                "BAD_HASH",
                "Le hash du bloc genèse ne correspond pas à son en-tête.",
                blocks_checked,
                signatures_checked,
                t0,
            )

        # --- Vérification de chaque bloc suivant ---
        for i in range(1, len(self.chain)):
            bloc = self.chain[i]
            precedent = self.chain[i - 1]
            blocks_checked += 1

            # 1. Index et chaînage previous_hash
            if bloc.index != i or bloc.previous_hash != precedent.hash:
                return self._erreur(
                    i,
                    None,
                    "BAD_PREV_HASH",
                    f"Le lien vers le bloc {i - 1} est cassé (previous_hash ne correspond pas).",
                    blocks_checked,
                    signatures_checked,
                    t0,
                )

            # 2. Hash de l'en-tête
            hash_calcule = bloc.compute_hash()
            if bloc.hash != hash_calcule:
                return self._erreur(
                    i,
                    None,
                    "BAD_HASH",
                    f"Le hash stocké du bloc {i} ne correspond pas au hash recalculé de son en-tête.",
                    blocks_checked,
                    signatures_checked,
                    t0,
                )

            # 3. Preuve de travail
            try:
                valider_difficulte(bloc.difficulty)
            except ValueError:
                return self._erreur(
                    i,
                    None,
                    "BAD_POW",
                    f"La difficulté du bloc {i} est hors plage autorisée.",
                    blocks_checked,
                    signatures_checked,
                    t0,
                )
            if not verifier_pow(bloc.hash, bloc.difficulty):
                return self._erreur(
                    i,
                    None,
                    "BAD_POW",
                    f"La preuve de travail du bloc {i} échoue (le hash ne commence pas par {bloc.difficulty} zéros).",
                    blocks_checked,
                    signatures_checked,
                    t0,
                )

            # 4. Racine de Merkle
            try:
                racine_calculee = bloc.compute_merkle_root()
            except ValueError as err:
                return self._erreur(
                    i,
                    None,
                    "BAD_MERKLE",
                    f"Impossible de recalculer la racine de Merkle du bloc {i} : {err}",
                    blocks_checked,
                    signatures_checked,
                    t0,
                )
            if bloc.merkle_root != racine_calculee:
                return self._erreur(
                    i,
                    None,
                    "BAD_MERKLE",
                    f"La racine de Merkle du bloc {i} ne correspond plus à ses transactions (donnée modifiée).",
                    blocks_checked,
                    signatures_checked,
                    t0,
                )

            # 5. Règles sur chaque transaction du bloc
            coinbase_vue = False
            for j, tx in enumerate(bloc.transactions):
                if tx.is_coinbase() or _normaliser_pubkey(tx.sender) == COINBASE_SENDER.lower():
                    if j != 0 or coinbase_vue:
                        return self._erreur(
                            i,
                            j,
                            "BAD_COINBASE",
                            f"Transaction coinbase interdite à la position {j} du bloc {i} (uniquement en position 0, une seule fois).",
                            blocks_checked,
                            signatures_checked,
                            t0,
                        )
                    if not _est_entier_strict(tx.amount) or tx.amount != COINBASE_REWARD:
                        return self._erreur(
                            i,
                            j,
                            "BAD_COINBASE",
                            f"Récompense coinbase invalide dans le bloc {i} (attendu {COINBASE_REWARD}, reçu {tx.amount}).",
                            blocks_checked,
                            signatures_checked,
                            t0,
                        )
                    if tx.signature:
                        return self._erreur(
                            i,
                            j,
                            "BAD_COINBASE",
                            f"La transaction coinbase du bloc {i} ne doit pas contenir de signature.",
                            blocks_checked,
                            signatures_checked,
                            t0,
                        )
                    dest = _normaliser_pubkey(tx.recipient)
                    if not dest:
                        return self._erreur(
                            i,
                            j,
                            "BAD_COINBASE",
                            f"Le destinataire de la coinbase du bloc {i} est vide.",
                            blocks_checked,
                            signatures_checked,
                            t0,
                        )
                    soldes[dest] = soldes.get(dest, 0) + tx.amount
                    coinbase_vue = True
                    continue

                # Transaction normale : schéma
                try:
                    get_scheme(tx.scheme)
                except ValueError:
                    return self._erreur(
                        i,
                        j,
                        "UNKNOWN_SCHEME",
                        f"Schéma inconnu « {tx.scheme} » dans la transaction {j} du bloc {i}.",
                        blocks_checked,
                        signatures_checked,
                        t0,
                    )

                # Montant entier positif
                if not _est_entier_strict(tx.amount) or tx.amount <= 0:
                    return self._erreur(
                        i,
                        j,
                        "INSUFFICIENT_BALANCE",
                        f"Montant invalide ({tx.amount}) dans la transaction {j} du bloc {i}.",
                        blocks_checked,
                        signatures_checked,
                        t0,
                    )

                # Signature
                signatures_checked += 1
                if not tx.verify():
                    return self._erreur(
                        i,
                        j,
                        "BAD_SIGNATURE",
                        f"Signature invalide pour la transaction {j} du bloc {i}.",
                        blocks_checked,
                        signatures_checked,
                        t0,
                    )

                # Nonce séquentiel par expéditeur
                exp = _normaliser_pubkey(tx.sender)
                dest = _normaliser_pubkey(tx.recipient)
                attendu = nonces.get(exp, 0)
                if not _est_entier_strict(tx.nonce) or tx.nonce != attendu:
                    return self._erreur(
                        i,
                        j,
                        "BAD_NONCE",
                        f"Nonce invalide dans la transaction {j} du bloc {i} (attendu {attendu}, reçu {tx.nonce}).",
                        blocks_checked,
                        signatures_checked,
                        t0,
                    )

                # Solde suffisant (jamais négatif)
                solde_exp = soldes.get(exp, 0)
                if solde_exp < tx.amount:
                    return self._erreur(
                        i,
                        j,
                        "INSUFFICIENT_BALANCE",
                        f"Solde insuffisant pour la transaction {j} du bloc {i} (disponible {solde_exp}, montant {tx.amount}).",
                        blocks_checked,
                        signatures_checked,
                        t0,
                    )

                soldes[exp] = solde_exp - tx.amount
                soldes[dest] = soldes.get(dest, 0) + tx.amount
                nonces[exp] = attendu + 1

        return {
            "valid": True,
            "blocks_checked": blocks_checked,
            "signatures_checked": signatures_checked,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000, 3),
            "error": None,
        }

    def diagnose_block(self, block_index: int) -> list[dict]:
        """Liste toutes les anomalies détectées sur un bloc donné (utile pour la démo pédagogique)."""
        if block_index < 0 or block_index >= len(self.chain):
            return []
        bloc = self.chain[block_index]
        checks = []

        # Lien précédent
        if block_index == 0:
            prev_ok = bloc.index == 0 and bloc.previous_hash == GENESIS_PREV_HASH
        else:
            prev_ok = bloc.index == block_index and bloc.previous_hash == self.chain[block_index - 1].hash
        checks.append({
            "key": "prev_hash",
            "label": "Lien avec le bloc précédent",
            "ok": prev_ok,
        })

        # Hash d'en-tête
        hash_ok = bloc.hash == bloc.compute_hash()
        checks.append({
            "key": "hash",
            "label": "Hash de l'en-tête",
            "ok": hash_ok,
        })

        # PoW (sauf genèse)
        pow_ok = True if block_index == 0 else verifier_pow(bloc.hash, bloc.difficulty)
        checks.append({
            "key": "pow",
            "label": "Preuve de travail",
            "ok": pow_ok,
        })

        # Merkle
        try:
            merkle_ok = bloc.merkle_root == bloc.compute_merkle_root()
        except ValueError:
            merkle_ok = False
        checks.append({
            "key": "merkle",
            "label": "Racine de Merkle",
            "ok": merkle_ok,
        })

        # Signatures
        sigs_ok = True
        for tx in bloc.transactions:
            if tx.is_coinbase():
                continue
            if not tx.verify():
                sigs_ok = False
                break
        checks.append({
            "key": "signatures",
            "label": "Signatures des transactions",
            "ok": sigs_ok,
        })
        return checks

    def to_dict(self) -> dict:
        """Sérialise la chaîne et le mempool en JSON."""
        return {
            "default_difficulty": self.default_difficulty,
            "chain": [bloc.to_dict() for bloc in self.chain],
            "mempool": [tx.to_dict() for tx in self.mempool],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Blockchain":
        """Reconstruit une blockchain depuis un dictionnaire JSON."""
        chain = [Block.from_dict(b) for b in data.get("chain", [])]
        mempool = [Transaction.from_dict(t) for t in data.get("mempool", [])]
        default_diff = int(data.get("default_difficulty", DIFFICULTE_DEFAUT))
        return cls(default_difficulty=default_diff, chain=chain, mempool=mempool)
