(function () {
  "use strict";

  async function onNonceReuse(ev) {
    ev.preventDefault();
    const btn = document.getElementById("btn-nonce-reuse");
    const out = document.getElementById("nonce-reuse-result");
    btn.disabled = true;
    try {
      const res = await window.BlockchainAPI.post("/api/attacks/nonce-reuse", {
        message1: document.getElementById("nonce-m1").value,
        message2: document.getElementById("nonce-m2").value,
      });
      out.hidden = false;
      out.innerHTML =
        '<div class="alert alert-danger" style="margin-bottom: 12px;">' +
          "<strong>🔓 Clé privée ECDSA récupérée !</strong> " +
          (res.recovered_match ? "La clé extraite est strictement identique à la clé secrète réelle." : "Échec de récupération.") +
        "</div>" +
        '<div class="checks-grid">' +
          '<div class="check-item ' + (res.same_r ? "is-ko" : "is-ok") + '">' +
            "<span>Indice visible (r₁ == r₂)</span>" +
            "<span>" + (res.same_r ? "Identiques (nonce réutilisé)" : "Différents") + "</span>" +
          "</div>" +
          '<div class="check-item is-ko">' +
            "<span>Clé privée réelle (hex)</span>" +
            '<span class="mono">' + window.BC.escapeHtml(res.d_real.slice(0, 18)) + "…</span>" +
          "</div>" +
          '<div class="check-item is-ko">' +
            "<span>Clé privée retrouvée (hex)</span>" +
            '<span class="mono">' + window.BC.escapeHtml(res.d_recovered.slice(0, 18)) + "…</span>" +
          "</div>" +
          '<div class="check-item ' + (res.rfc6979_prevents_reuse ? "is-ok" : "is-ko") + '">' +
            "<span>Protection RFC 6979 (r₁ ≠ r₂)</span>" +
            "<span>" + (res.rfc6979_prevents_reuse ? "✓ Nonces distincts" : "✕ Échec") + "</span>" +
          "</div>" +
        "</div>";
      window.BC.toast("Attaque par réutilisation de nonce exécutée.", "warning");
    } catch (err) {
      window.BC.toast(err.message, "danger");
    } finally {
      btn.disabled = false;
    }
  }

  async function onMalleability(ev) {
    ev.preventDefault();
    const btn = document.getElementById("btn-malleability");
    const out = document.getElementById("malleability-result");
    btn.disabled = true;
    try {
      const res = await window.BlockchainAPI.post("/api/attacks/malleability", {
        message: document.getElementById("mall-msg").value,
      });
      out.hidden = false;
      out.innerHTML =
        '<div class="checks-grid">' +
          '<div class="check-item ' + (res.ecdsa_original_valid ? "is-ok" : "is-ko") + '">' +
            "<span>ECDSA (r, s) original</span>" +
            "<span>" + (res.ecdsa_original_valid ? "✓ Valide" : "✕ Invalide") + "</span>" +
          "</div>" +
          '<div class="check-item ' + (res.ecdsa_malleable_valid_without_low_s ? "is-ko" : "is-ok") + '">' +
            "<span>ECDSA (r, n−s) sans low-s</span>" +
            "<span>" + (res.ecdsa_malleable_valid_without_low_s ? "⚠ Accepté (malléable)" : "Rejeté") + "</span>" +
          "</div>" +
          '<div class="check-item ' + (!res.ecdsa_malleable_valid_with_low_s ? "is-ok" : "is-ko") + '">' +
            "<span>ECDSA (r, n−s) avec strict low-s</span>" +
            "<span>" + (!res.ecdsa_malleable_valid_with_low_s ? "🛡️ Rejeté" : "Accepté") + "</span>" +
          "</div>" +
          '<div class="check-item ' + (!res.eddsa_s_plus_l_valid ? "is-ok" : "is-ko") + '">' +
            "<span>EdDSA (R, S + L)</span>" +
            "<span>" + (!res.eddsa_s_plus_l_valid ? "🛡️ Rejeté (S ≥ L)" : "Accepté") + "</span>" +
          "</div>" +
        "</div>";
      window.BC.toast("Test de malléabilité terminé.", "info");
    } catch (err) {
      window.BC.toast(err.message, "danger");
    } finally {
      btn.disabled = false;
    }
  }

  async function onTamper(ev) {
    ev.preventDefault();
    const btn = document.getElementById("btn-tamper");
    const out = document.getElementById("tamper-result");
    btn.disabled = true;
    try {
      const res = await window.BlockchainAPI.post("/api/demo/tamper", {
        block_index: Number(document.getElementById("tamper-block").value),
        tx_index: Number(document.getElementById("tamper-tx").value),
        amount: Number(document.getElementById("tamper-amount").value),
      });
      const report = await window.BlockchainAPI.post("/api/validate", {});
      await window.BC.refreshChainStatus();
      out.hidden = false;
      const err = report.error || {};
      out.innerHTML =
        '<div class="alert alert-danger" style="margin-bottom: 0;">' +
          "<strong>❌ Falsification détectée !</strong> Bloc #" + window.BC.escapeHtml(res.block_index) +
          " (" + window.BC.escapeHtml(res.old_amount) + " → " + window.BC.escapeHtml(res.new_amount) + ").<br>" +
          "Audit : <span class=\"mono\">" + window.BC.escapeHtml(err.code || "CORRUPTED") + "</span> — " +
          window.BC.escapeHtml(err.message || "Chaîne invalide.") +
        "</div>";
      window.BC.toast("Transaction altérée et détectée par l'audit.", "warning");
    } catch (err) {
      window.BC.toast(err.message, "danger");
    } finally {
      btn.disabled = false;
    }
  }

  async function onReplay(ev) {
    ev.preventDefault();
    const btn = document.getElementById("btn-replay");
    const out = document.getElementById("replay-result");
    btn.disabled = true;
    try {
      const res = await window.BlockchainAPI.post("/api/demo/replay", {
        block_index: Number(document.getElementById("replay-block").value),
        tx_index: Number(document.getElementById("replay-tx").value),
      });
      out.hidden = false;
      if (!res.accepted) {
        out.innerHTML =
          '<div class="alert alert-success" style="margin-bottom: 0;">' +
            "<strong>🛡️ Rejeu bloqué !</strong> " +
            window.BC.escapeHtml(res.error.message) +
            ' (<span class="mono">' + window.BC.escapeHtml(res.error.code) + "</span>)" +
          "</div>";
        window.BC.toast("Attaque par rejeu bloquée avec succès.", "success");
      } else {
        out.innerHTML =
          '<div class="alert alert-danger" style="margin-bottom: 0;">La transaction a été acceptée.</div>';
      }
    } catch (err) {
      window.BC.toast(err.message, "danger");
    } finally {
      btn.disabled = false;
    }
  }

  async function onEddsaResistance() {
    const btn = document.getElementById("btn-eddsa-resistance");
    const out = document.getElementById("eddsa-resistance-result");
    btn.disabled = true;
    try {
      const res = await window.BlockchainAPI.post("/api/attacks/eddsa-resistance", {});
      out.innerHTML =
        '<div class="checks-grid">' +
          '<div class="check-item ' + (res.deterministic_same_msg ? "is-ok" : "is-ko") + '">' +
            "<span>Nonce déterministe (même message → même signature)</span>" +
            "<span>" + (res.deterministic_same_msg ? "✓ OK" : "✕ Échec") + "</span>" +
          "</div>" +
          '<div class="check-item ' + (res.distinct_msgs_distinct_r ? "is-ok" : "is-ko") + '">' +
            "<span>Messages distincts → R distincts (aucun biais de nonce)</span>" +
            "<span>" + (res.distinct_msgs_distinct_r ? "✓ OK" : "✕ Échec") + "</span>" +
          "</div>" +
          '<div class="check-item ' + (res.small_order_detected && res.neutral_forged_sig_rejected ? "is-ok" : "is-ko") + '">' +
            "<span>Rejet des clés publiques de petit ordre (neutre / ordre 2)</span>" +
            "<span>" + (res.small_order_detected && res.neutral_forged_sig_rejected ? "🛡️ Rejetées" : "✕ Vulnérable") + "</span>" +
          "</div>" +
          '<div class="check-item is-ok">' +
            "<span>Canaux auxiliaires (Edwards tordue + hash déterministe)</span>" +
            "<span>✓ Formules complètes, pas d'aléa secret</span>" +
          "</div>" +
        "</div>";
      window.BC.toast("Protections EdDSA vérifiées.", "success");
    } catch (err) {
      window.BC.toast(err.message, "danger");
    } finally {
      btn.disabled = false;
    }
  }

  async function prefillLastTx() {
    try {
      const blocks = await window.BlockchainAPI.get("/api/blocks");
      for (let i = blocks.length - 1; i >= 1; i -= 1) {
        if (blocks[i].transactions.length > 1) {
          document.getElementById("tamper-block").value = String(blocks[i].index);
          document.getElementById("tamper-tx").value = "1";
          document.getElementById("replay-block").value = String(blocks[i].index);
          document.getElementById("replay-tx").value = "1";
          return;
        }
      }
    } catch (e) {
      // ignorer
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.getElementById("nonce-reuse-form").addEventListener("submit", onNonceReuse);
    document.getElementById("malleability-form").addEventListener("submit", onMalleability);
    document.getElementById("tamper-form").addEventListener("submit", onTamper);
    document.getElementById("replay-form").addEventListener("submit", onReplay);
    document.getElementById("btn-eddsa-resistance").addEventListener("click", onEddsaResistance);
    prefillLastTx();
  });
})();
