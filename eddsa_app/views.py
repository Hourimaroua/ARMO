"""
eddsa_app/views.py : page web pour Ed25519 (générer des clés, signer, vérifier).
La page appelle directement le code de eddsa/ (keys.py et signature.py).
"""
from django.shortcuts import render

from eddsa.keys import generer_cles, cle_publique
from eddsa.signature import signer, verifier


def _hex_vers_octets(texte, longueur, nom):
    """Convertit un texte hexadécimal en octets et contrôle la longueur."""
    try:
        octets = bytes.fromhex(texte.strip())
    except ValueError:
        raise ValueError(f"{nom} : doit être écrite en hexadécimal (0-9, a-f).")
    if len(octets) != longueur:
        raise ValueError(f"{nom} : doit faire {longueur} octets ({2 * longueur} caractères hexadécimaux).")
    return octets


def index(request):
    contexte = {"valeurs": request.POST}
    if request.method == "POST":
        action = request.POST.get("action")
        message = request.POST.get("message", "")
        try:
            if action == "generer":
                priv, pub = generer_cles()
                contexte["cles"] = {"privee": priv.hex(), "publique": pub.hex()}

            elif action == "signer":
                priv = _hex_vers_octets(request.POST.get("cle_privee", ""), 32, "Clé privée")
                signature = signer(message.encode("utf-8"), priv)
                contexte["signature"] = {"valeur": signature.hex(),
                                         "cle_publique": cle_publique(priv).hex()}

            elif action == "verifier":
                pub = _hex_vers_octets(request.POST.get("cle_publique", ""), 32, "Clé publique")
                sig = _hex_vers_octets(request.POST.get("signature", ""), 64, "Signature")
                contexte["verification"] = {"valide": verifier(message.encode("utf-8"), sig, pub)}
        except ValueError as erreur:
            contexte["erreur"] = str(erreur)
    return render(request, "eddsa_app/index.html", contexte)
