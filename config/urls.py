"""
config/urls.py : une ligne par application (chaque personne ajoute la sienne).
"""
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("", RedirectView.as_view(url="/eddsa/", permanent=False)),
    path("eddsa/", include("eddsa_app.urls")),
<<<<<<< HEAD
    # path("ecdsa/", include("ecdsa_app.urls")),
    path("blockchain/", include("blockchain_app.urls")),
]
=======
    path("ecdsa/", include("ecdsa_app.urls")),
    # path("blockchain/", include("blockchain_app.urls")),
]
>>>>>>> origin/main
