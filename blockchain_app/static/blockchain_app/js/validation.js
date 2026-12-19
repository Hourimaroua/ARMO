(function () {
  "use strict";

  const ERROR_LABELS = {
    BAD_PREV_HASH: "Lien cassé (previous_hash)",
    BAD_HASH: "Hash d'en-tête invalide",
    BAD_POW: "Preuve de travail échouée",
    BAD_MERKLE: "Racine de Merkle modifiée",
    BAD_SIGNATURE: "Signature cryptographique invalide",
    BAD_NONCE: "Nonce invalide / rejeu détecté",
    INSUFFICIENT_BALANCE: "Solde insuffisant",
    BAD_COINBASE: "Règle coinbase violée",
    UNKNOWN_SCHEME: "Schéma de signature inconnu",
  };

  function renderReport(report) {
    const out = document.getElementById("validation-result");
    const statsHtml =
      '<div class="stats-grid" style="margin-top: 16px; margin-bottom: 12px;">' +
        '<div class="stat-card"><div class="stat-label">Blocs vérifiés</div><div class="stat-value">' + window.BC.escapeHtml(report.blocks_checked) + "</div></div>" +
        '<div class="stat-card"><div class="stat-label">Signatures vérifiées</div><div class="stat-value">' + window.BC.escapeHtml(report.signatures_checked) + "</div></div>" +
        '<div class="stat-card"><div class="stat-label">Durée</div><div class="stat-value">' + window.BC.escapeHtml(report.elapsed_ms) + " ms</div></div>" +
      "</div>";

    if (report.valid) {
      out.innerHTML =
        '<div class="alert alert-success" style="margin-bottom: 0;">' +
          "<strong>✅ Chaîne parfaitement valide !</strong> Tous les liens, preuves de travail, racines de Merkle, signatures, nonces et soldes sont cohérents." +
        "</div>" +
        statsHtml;
      return;
    }

    const err = report.error || {};
    const label = ERROR_LABELS[err.code] || err.code || "Erreur";
    const checksHtml = (report.checks || []).map(function (c) {
      return (
        '<div class="check-item ' + (c.ok ? "is-ok" : "is-ko") + '">' +
          "<span>" + window.BC.escapeHtml(c.label) + "</span>" +
          "<span>" + (c.ok ? "✓ OK" : "✕ Échec") + "</span>" +
        "</div>"
      );
    }).join("");

    out.innerHTML =
      '<div class="alert alert-danger">' +
        "<strong>❌ Chaîne corrompue détectée au bloc #" + window.BC.escapeHtml(err.block_index) + "</strong>" +
        (err.tx_index !== null && err.tx_index !== undefined ? " (transaction #" + window.BC.escapeHtml(err.tx_index) + ")" : "") +
        "<br><strong>Contrôle en échec :</strong> " + window.BC.escapeHtml(label) +
        ' (<span class="mono">' + window.BC.escapeHtml(err.code) + "</span>)" +
        "<br>" + window.BC.escapeHtml(err.message) +
      "</div>" +
      (checksHtml ? '<div class="checks-grid">' + checksHtml + "</div>" : "") +
      statsHtml +
      '<a href="/blockchain/chaine/" class="btn btn-secondary btn-sm">Voir le bloc cassé dans la chaîne →</a>';
  }

  async function runValidate() {
    const btn = document.getElementById("btn-validate");
    btn.disabled = true;
    try {
      const report = await window.BlockchainAPI.post("/api/validate", {});
      renderReport(report);
      await window.BC.refreshChainStatus();
      window.BC.toast(
        report.valid ? "Chaîne valide." : "Anomalie détectée au bloc #" + report.error.block_index + ".",
        report.valid ? "success" : "danger"
      );
    } catch (err) {
      window.BC.toast(err.message, "danger");
    } finally {
      btn.disabled = false;
    }
  }

  async function onTamper(ev) {
    ev.preventDefault();
    const btn = document.getElementById("btn-tamper");
    btn.disabled = true;
    try {
      const res = await window.BlockchainAPI.post("/api/demo/tamper", {
        block_index: Number(document.getElementById("tamper-block").value),
        tx_index: Number(document.getElementById("tamper-tx").value),
        amount: Number(document.getElementById("tamper-amount").value),
      });
      window.BC.toast(
        "Transaction altérée (bloc #" + res.block_index + ", " + res.old_amount + " → " + res.new_amount + ").",
        "warning"
      );
      await runValidate();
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

  async function onReset() {
    const btn = document.getElementById("btn-reset");
    btn.disabled = true;
    try {
      await window.BlockchainAPI.post("/api/demo/reset", {});
      document.getElementById("replay-result").hidden = true;
      window.BC.toast("Chaîne et portefeuilles réinitialisés.", "info");
      await runValidate();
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
    document.getElementById("btn-validate").addEventListener("click", runValidate);
    document.getElementById("tamper-form").addEventListener("submit", onTamper);
    document.getElementById("replay-form").addEventListener("submit", onReplay);
    document.getElementById("btn-reset").addEventListener("click", onReset);
    prefillLastTx();
  });
})();
