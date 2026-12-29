"""
blockchain_app/views.py : vues HTML et API JSON pour l'interface Blockchain-ARMO.

Toutes les routes POST sont protégées par CSRF (le cookie csrftoken est posé sur
chaque page HTML grâce à @ensure_csrf_cookie).
"""
import json

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from blockchain import BlockchainError
from .services import get_service


def _lire_json(request) -> dict:
    """Décode un corps JSON de requête en dictionnaire."""
    if not request.body:
        return {}
    try:
        data = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise BlockchainError("BAD_JSON", "Le corps de la requête n'est pas un JSON valide.")
    if not isinstance(data, dict):
        raise BlockchainError("BAD_JSON", "Le JSON attendu doit être un objet.")
    return data


def _ok(payload, status: int = 200) -> JsonResponse:
    return JsonResponse({"ok": True, "data": payload}, status=status)


def _erreur(code: str, message: str, status: int = 400) -> JsonResponse:
    return JsonResponse({"ok": False, "error": {"code": code, "message": message}}, status=status)


def _entier(data: dict, champ: str) -> int:
    valeur = data.get(champ)
    if isinstance(valeur, str) and valeur.strip().lstrip("-").isdigit():
        return int(valeur.strip())
    if isinstance(valeur, int) and not isinstance(valeur, bool):
        return valeur
    raise BlockchainError("BAD_INPUT", f"Le champ « {champ} » doit être un nombre entier.")


def _statut_pour_code(code: str) -> int:
    if code in ("WALLET_NOT_FOUND", "BLOCK_NOT_FOUND", "TX_NOT_FOUND"):
        return 404
    if code == "WALLET_EXISTS":
        return 409
    return 400


def _page_context(page_id: str, titre: str) -> dict:
    return {"page_id": page_id, "page_title": titre}


# ---------------------------------------------------------------
# Pages HTML
# ---------------------------------------------------------------
@ensure_csrf_cookie
@require_GET
def page_dashboard(request):
    return render(request, "blockchain_app/dashboard.html", _page_context("dashboard", "Tableau de bord"))


@ensure_csrf_cookie
@require_GET
def page_wallets(request):
    return render(request, "blockchain_app/wallets.html", _page_context("wallets", "Portefeuilles"))


@ensure_csrf_cookie
@require_GET
def page_send(request):
    return render(request, "blockchain_app/send.html", _page_context("send", "Envoyer"))


@ensure_csrf_cookie
@require_GET
def page_mining(request):
    return render(request, "blockchain_app/mining.html", _page_context("mining", "Mempool et minage"))


@ensure_csrf_cookie
@require_GET
def page_chain(request):
    return render(request, "blockchain_app/chain.html", _page_context("chain", "Chaîne"))


@ensure_csrf_cookie
@require_GET
def page_validation(request):
    return render(request, "blockchain_app/validation.html", _page_context("validation", "Validation"))


@ensure_csrf_cookie
@require_GET
def page_demo(request):
    return render(request, "blockchain_app/demo.html", _page_context("demo", "Démo guidée"))


@ensure_csrf_cookie
@require_GET
def page_attacks(request):
    return render(request, "blockchain_app/attacks.html", _page_context("attacks", "Attaques et sécurité"))


@ensure_csrf_cookie
@require_GET
def page_performances(request):
    return render(request, "blockchain_app/performances.html", _page_context("performances", "Performances"))


# ---------------------------------------------------------------
# API JSON
# ---------------------------------------------------------------
@require_GET
def api_state(request):
    return _ok(get_service().get_state())


@require_http_methods(["GET", "POST"])
def api_wallets(request):
    svc = get_service()
    if request.method == "GET":
        return _ok(svc.list_wallets())
    try:
        data = _lire_json(request)
        wallet = svc.create_wallet(str(data.get("name", "")), str(data.get("scheme", "")))
        return _ok(wallet, status=201)
    except BlockchainError as err:
        return _erreur(err.code, err.message, status=_statut_pour_code(err.code))


@require_POST
def api_transactions(request):
    svc = get_service()
    try:
        data = _lire_json(request)
        tx = svc.create_and_add_transaction(
            from_wallet=str(data.get("from_wallet", "")),
            to_value=str(data.get("to", "")),
            amount=data.get("amount"),
        )
        return _ok(tx, status=201)
    except BlockchainError as err:
        return _erreur(err.code, err.message, status=_statut_pour_code(err.code))


@require_GET
def api_mempool(request):
    svc = get_service()
    items = [svc.serialize_tx(tx, tx_index=idx) for idx, tx in enumerate(svc.blockchain.mempool)]
    return _ok(items)


@require_POST
def api_mine(request):
    svc = get_service()
    try:
        data = _lire_json(request)
        resultat = svc.mine_block(
            miner_wallet=str(data.get("miner_wallet", "")),
            difficulty=data.get("difficulty"),
        )
        return _ok(resultat, status=201)
    except BlockchainError as err:
        return _erreur(err.code, err.message, status=_statut_pour_code(err.code))


@require_GET
def api_blocks(request):
    svc = get_service()
    blocks = [svc.serialize_block(b, include_checks=False) for b in svc.blockchain.chain]
    return _ok(blocks)


@require_GET
def api_block_detail(request, index: int):
    svc = get_service()
    if index < 0 or index >= len(svc.blockchain.chain):
        return _erreur("BLOCK_NOT_FOUND", f"Bloc {index} introuvable.", status=404)
    return _ok(svc.serialize_block(svc.blockchain.chain[index], include_checks=True))


@require_POST
def api_validate(request):
    svc = get_service()
    rapport = svc.blockchain.validate()
    if not rapport["valid"] and rapport["error"] is not None:
        rapport["checks"] = svc.blockchain.diagnose_block(rapport["error"]["block_index"])
    else:
        rapport["checks"] = []
    return _ok(rapport)


@require_POST
def api_verify_transaction(request):
    svc = get_service()
    try:
        data = _lire_json(request)
        b_idx = _entier(data, "block_index")
        t_idx = _entier(data, "tx_index")
        return _ok(svc.verify_transaction(b_idx, t_idx))
    except BlockchainError as err:
        return _erreur(err.code, err.message, status=_statut_pour_code(err.code))


@require_POST
def api_demo_tamper(request):
    svc = get_service()
    try:
        data = _lire_json(request)
        b_idx = _entier(data, "block_index")
        t_idx = _entier(data, "tx_index")
        montant = _entier(data, "amount")
        return _ok(svc.tamper_transaction(b_idx, t_idx, montant))
    except BlockchainError as err:
        return _erreur(err.code, err.message, status=_statut_pour_code(err.code))


@require_POST
def api_demo_replay(request):
    svc = get_service()
    try:
        data = _lire_json(request)
        b_idx = _entier(data, "block_index")
        t_idx = _entier(data, "tx_index")
        return _ok(svc.replay_transaction(b_idx, t_idx))
    except BlockchainError as err:
        return _erreur(err.code, err.message, status=_statut_pour_code(err.code))


@require_POST
def api_demo_reset(request):
    svc = get_service()
    svc.reset()
    return _ok(svc.get_state())


@require_POST
def api_demo_load(request):
    svc = get_service()
    try:
        state = svc.load_demo_data()
        return _ok(state)
    except BlockchainError as err:
        return _erreur(err.code, err.message, status=_statut_pour_code(err.code))


@require_POST
def api_attack_nonce_reuse(request):
    from ecdsa.curve import SECP256K1
    from ecdsa.keys import generate_keypair
    from ecdsa.modular import mod_inv
    from ecdsa.signature import hash_to_int, sign

    try:
        data = _lire_json(request)
    except BlockchainError as err:
        return _erreur(err.code, err.message, status=400)

    msg1 = str(data.get("message1") or "Alice -> Bob : 10").encode("utf-8")
    msg2 = str(data.get("message2") or "Alice -> Carl : 20").encode("utf-8")
    if msg1 == msg2:
        return _erreur("SAME_MESSAGES", "Les deux messages doivent être différents pour récupérer la clé privée.", status=400)

    n = SECP256K1.n
    d, _ = generate_keypair()
    k = 0x1234567890ABCDEF1234567890ABCDEF1234567890ABCDEF1234567890ABCDEF % n
    r1, s1 = sign(d, msg1, k=k, low_s=False)
    r2, s2 = sign(d, msg2, k=k, low_s=False)

    e1 = hash_to_int(msg1, SECP256K1)
    e2 = hash_to_int(msg2, SECP256K1)
    k_recovered = (e1 - e2) * mod_inv(s1 - s2, n) % n
    d_recovered = (s1 * k_recovered - e1) * mod_inv(r1, n) % n

    rfc_r1, _ = sign(d, msg1, low_s=False)
    rfc_r2, _ = sign(d, msg2, low_s=False)

    return _ok({
        "same_r": r1 == r2,
        "r1": format(r1, "064x"),
        "d_real": format(d, "064x"),
        "d_recovered": format(d_recovered, "064x"),
        "recovered_match": d_recovered == d,
        "rfc6979_prevents_reuse": rfc_r1 != rfc_r2,
    })


@require_POST
def api_attack_malleability(request):
    from ecdsa.curve import SECP256K1
    from ecdsa.keys import generate_keypair
    from ecdsa.signature import sign
    from ecdsa.verification import verify
    from eddsa.curve import L
    from eddsa.keys import generer_cles as eddsa_generer_cles
    from eddsa.signature import signer as eddsa_signer, verifier as eddsa_verifier

    try:
        data = _lire_json(request)
    except BlockchainError as err:
        return _erreur(err.code, err.message, status=400)

    msg = str(data.get("message") or "Alice -> Bob : 15").encode("utf-8")

    # ECDSA (r, s) vs (r, n - s)
    d, q = generate_keypair()
    r, s = sign(d, msg)
    twin_s = SECP256K1.n - s

    # EdDSA (R, S) vs (R, S + L)
    ed_priv, ed_pub = eddsa_generer_cles()
    ed_sig = eddsa_signer(msg, ed_priv)
    ed_s = int.from_bytes(ed_sig[32:], "little")
    ed_sig_malleable = ed_sig[:32] + (ed_s + L).to_bytes(32, "little")

    return _ok({
        "ecdsa_original_valid": verify(q, msg, (r, s), strict_low_s=True),
        "ecdsa_malleable_valid_without_low_s": verify(q, msg, (r, twin_s), strict_low_s=False),
        "ecdsa_malleable_valid_with_low_s": verify(q, msg, (r, twin_s), strict_low_s=True),
        "eddsa_original_valid": eddsa_verifier(msg, ed_sig, ed_pub),
        "eddsa_s_plus_l_valid": eddsa_verifier(msg, ed_sig_malleable, ed_pub),
    })


@require_POST
def api_attack_eddsa_resistance(request):
    from eddsa.curve import NEUTRE, P, encoder, est_ordre_faible
    from eddsa.keys import generer_cles as eddsa_generer_cles
    from eddsa.signature import signer as eddsa_signer, verifier as eddsa_verifier

    priv, _ = eddsa_generer_cles()
    sig_a1 = eddsa_signer(b"message identique", priv)
    sig_a2 = eddsa_signer(b"message identique", priv)
    sig_b = eddsa_signer(b"autre message", priv)

    neutral_pub = encoder(NEUTRE)
    forged_sig = neutral_pub + (0).to_bytes(32, "little")

    return _ok({
        "deterministic_same_msg": sig_a1 == sig_a2,
        "distinct_msgs_distinct_r": sig_a1[:32] != sig_b[:32],
        "small_order_detected": est_ordre_faible(NEUTRE) and est_ordre_faible((0, P - 1)),
        "neutral_forged_sig_rejected": not eddsa_verifier(b"n'importe quoi", forged_sig, neutral_pub),
    })


@require_POST
def api_performances_run(request):
    from benchmarks.comparison import charger_bibliotheque, charger_ecdsa, charger_eddsa, mesurer

    try:
        data = _lire_json(request)
    except BlockchainError as err:
        return _erreur(err.code, err.message, status=400)

    iterations = data.get("iterations", 5)
    if not isinstance(iterations, int) or isinstance(iterations, bool) or iterations < 1 or iterations > 25:
        return _erreur("BAD_INPUT", "Le nombre d'itérations doit être un entier entre 1 et 25.", status=400)

    results = [mesurer("EdDSA (from scratch)", *charger_eddsa(), n=iterations)]
    bib = charger_bibliotheque()
    if bib:
        results.append(mesurer("EdDSA (bibliothèque)", *bib, n=iterations))
    ecdsa_fns = charger_ecdsa()
    if ecdsa_fns:
        results.append(mesurer("ECDSA (from scratch)", *ecdsa_fns, n=iterations))

    return _ok({"iterations": iterations, "results": results})
