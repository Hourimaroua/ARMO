(function () {
  "use strict";

  async function loadWallets() {
    const container = document.getElementById("wallets-container");
    try {
      const wallets = await window.BlockchainAPI.get("/api/wallets");
      if (!wallets.length) {
        container.innerHTML =
          '<div class="empty-state">' +
            "<strong>Aucun portefeuille pour le moment.</strong>" +
            "Créez un premier portefeuille ECDSA ou EdDSA ci-dessus, puis minez un bloc pour obtenir 50 pièces." +
          "</div>";
        return;
      }

      let rows = "";
      wallets.forEach(function (w) {
        const pendingParts = [];
        if (w.pending_in > 0) pendingParts.push("+" + w.pending_in + " entrant");
        if (w.pending_out > 0) pendingParts.push("-" + w.pending_out + " sortant");
        const pendingInfo = pendingParts.length
          ? '<div class="field-hint">' + window.BC.escapeHtml(pendingParts.join(", ")) + "</div>"
          : "";

        rows +=
          "<tr>" +
            "<td><strong>" + window.BC.escapeHtml(w.name) + "</strong></td>" +
            "<td>" + window.BC.schemeBadge(w.scheme) + "</td>" +
            "<td>" + window.BC.hashWidget(w.public_key, "Clé publique de " + w.name) + "</td>" +
            "<td><strong>" + window.BC.escapeHtml(w.balance) + "</strong> pièces" + pendingInfo + "</td>" +
            "<td><span class=\"mono\">" + window.BC.escapeHtml(w.next_nonce) + "</span></td>" +
          "</tr>";
      });

      container.innerHTML =
        '<div class="table-wrap"><table class="table">' +
          "<thead><tr>" +
            "<th>Nom</th><th>Schéma</th><th>Clé publique</th><th>Solde disponible</th><th>Prochain nonce</th>" +
          "</tr></thead>" +
          "<tbody>" + rows + "</tbody>" +
        "</table></div>";
    } catch (err) {
      container.innerHTML =
        '<div class="alert alert-danger">' + window.BC.escapeHtml(err.message) + "</div>";
    }
  }

  async function onCreateWallet(ev) {
    ev.preventDefault();
    const nameInput = document.getElementById("wallet-name");
    const schemeSelect = document.getElementById("wallet-scheme");
    const nameErr = document.getElementById("wallet-name-error");
    const submitBtn = document.getElementById("wallet-submit");

    const name = nameInput.value.trim();
    nameErr.hidden = true;
    if (!name) {
      nameErr.textContent = "Veuillez entrer un nom pour le portefeuille.";
      nameErr.hidden = false;
      nameInput.focus();
      return;
    }

    submitBtn.disabled = true;
    try {
      const created = await window.BlockchainAPI.post("/api/wallets", {
        name: name,
        scheme: schemeSelect.value,
      });
      nameInput.value = "";
      window.BC.toast("Portefeuille « " + created.name + " » (" + created.scheme.toUpperCase() + ") créé.", "success");
      await loadWallets();
      await window.BC.refreshChainStatus();
    } catch (err) {
      nameErr.textContent = err.message;
      nameErr.hidden = false;
      window.BC.toast(err.message, "danger");
    } finally {
      submitBtn.disabled = false;
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    loadWallets();
    document.getElementById("wallet-form").addEventListener("submit", onCreateWallet);
    document.getElementById("wallets-refresh").addEventListener("click", loadWallets);
  });
})();
