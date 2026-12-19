"""ecdsa_app/views.py : interface web de démonstration d'ECDSA (secp256k1, SHA-256, nonce RFC 6979).

Une seule page avec trois formulaires : générer des clés, signer, vérifier.
Les formats sont ceux de ecdsa/api.py : clé privée 32 octets, clé publique compressée 33 octets,
signature 64 octets (r || s), le tout en hexadécimal.
"""
from django.shortcuts import render

from ecdsa.api import cle_publique, generer_cles, signer, verifier


def _hex_vers_octets(valeur, octets, nom):
    """Convertit un champ hexadécimal en octets, avec un message d'erreur clair en français."""
    valeur = (valeur or "").strip().lower().removeprefix("0x")
    try:
        donnees = bytes.fromhex(valeur)
    except ValueError:
        raise ValueError(f"{nom} : valeur hexadécimale invalide.")
    if len(donnees) != octets:
        raise ValueError(f"{nom} : {2 * octets} caractères hexadécimaux attendus ({octets} octets).")
    return donnees


def index(request):
    contexte = {"valeurs": {}}
    if request.method == "POST":
        post = request.POST
        action = post.get("action", "")
        contexte["valeurs"] = {
            "action": action,
            "message": post.get("message", ""),
            "cle_privee": post.get("cle_privee", ""),
            "cle_publique": post.get("cle_publique", ""),
            "signature": post.get("signature", ""),
        }
        message = post.get("message", "").encode("utf-8")
        try:
            if action == "generer":
                priv, pub = generer_cles()
                contexte["cles"] = {"privee": priv.hex(), "publique": pub.hex()}
            elif action == "signer":
                priv = _hex_vers_octets(post.get("cle_privee"), 32, "Clé privée")
                contexte["signature"] = {"valeur": signer(message, priv).hex(),
                                         "cle_publique": cle_publique(priv).hex()}
            elif action == "verifier":
                pub = _hex_vers_octets(post.get("cle_publique"), 33, "Clé publique")
                sig = _hex_vers_octets(post.get("signature"), 64, "Signature")
                contexte["verification"] = {"valide": verifier(message, sig, pub)}
            else:
                raise ValueError("Action inconnue.")
        except ValueError as erreur:
            contexte["erreur"] = str(erreur)
    return render(request, "index.html", contexte)