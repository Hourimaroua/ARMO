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
