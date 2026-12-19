"""
config/settings.py : réglages Django du projet Blockchain-ARMO (version minimale, sans base de données).
Chaque personne ajoute SON application dans INSTALLED_APPS (une ligne chacune).
"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "cle-de-developpement-uniquement"     # projet de cours : ne pas utiliser en production
DEBUG = True
ALLOWED_HOSTS = []

INSTALLED_APPS = [
    "eddsa_app",        # front EdDSA (personne 2)
<<<<<<< HEAD
    # "ecdsa_app",      # front ECDSA (personne 1)
    "django.contrib.staticfiles",  # fichiers statiques CSS/JS hors ligne (personne 3)
    "blockchain_app",   # front blockchain (personne 3)
=======
    "ecdsa_app",        # front ECDSA (personne 1)
    # "blockchain_app", # front blockchain (personne 3)
>>>>>>> origin/main
]

MIDDLEWARE = [
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
}]

LANGUAGE_CODE = "fr"
TIME_ZONE = "Africa/Algiers"
USE_TZ = True
<<<<<<< HEAD
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Fichiers statiques locaux (personne 3)
STATIC_URL = "static/"
=======
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
>>>>>>> origin/main
