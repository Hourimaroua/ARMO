"""
blockchain_app/urls.py : routes des pages HTML et de l'API JSON (montées sous /blockchain/).
"""
from django.urls import path

from . import views

urlpatterns = [
    # Pages HTML
    path("", views.page_dashboard, name="blockchain_dashboard"),
    path("portefeuilles/", views.page_wallets, name="blockchain_wallets"),
    path("envoyer/", views.page_send, name="blockchain_send"),
    path("minage/", views.page_mining, name="blockchain_mining"),
    path("chaine/", views.page_chain, name="blockchain_chain"),
    path("validation/", views.page_validation, name="blockchain_validation"),
    path("demo/", views.page_demo, name="blockchain_demo"),
    path("attaques/", views.page_attacks, name="blockchain_attacks"),
    path("performances/", views.page_performances, name="blockchain_performances"),
    # API JSON (sans slash final pour éviter les redirections 301 sur POST)
    path("api/state", views.api_state, name="bc_api_state"),
    path("api/wallets", views.api_wallets, name="bc_api_wallets"),
    path("api/transactions", views.api_transactions, name="bc_api_transactions"),
    path("api/mempool", views.api_mempool, name="bc_api_mempool"),
    path("api/mine", views.api_mine, name="bc_api_mine"),
    path("api/blocks", views.api_blocks, name="bc_api_blocks"),
    path("api/blocks/<int:index>", views.api_block_detail, name="bc_api_block_detail"),
    path("api/validate", views.api_validate, name="bc_api_validate"),
    path("api/verify-transaction", views.api_verify_transaction, name="bc_api_verify_tx"),
    path("api/demo/tamper", views.api_demo_tamper, name="bc_api_demo_tamper"),
    path("api/demo/replay", views.api_demo_replay, name="bc_api_demo_replay"),
    path("api/demo/reset", views.api_demo_reset, name="bc_api_demo_reset"),
    path("api/demo/load", views.api_demo_load, name="bc_api_demo_load"),
    path("api/attacks/nonce-reuse", views.api_attack_nonce_reuse, name="bc_api_attack_nonce_reuse"),
    path("api/attacks/malleability", views.api_attack_malleability, name="bc_api_attack_malleability"),
    path("api/attacks/eddsa-resistance", views.api_attack_eddsa_resistance, name="bc_api_attack_eddsa_resistance"),
    path("api/performances/run", views.api_performances_run, name="bc_api_performances_run"),
]
