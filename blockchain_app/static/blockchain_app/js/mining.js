(function () {
  "use strict";

  async function loadWallets() {
    const select = document.getElementById("miner-wallet");
    const noWallet = document.getElementById("mining-no-wallet");
    const submitBtn = document.getElementById("mine-submit");
    try {
      const wallets = await window.BlockchainAPI.get("/api/wallets");
      select.innerHTML = "";
      if (!wallets.length) {
        noWallet.hidden = false;
        submitBtn.disabled = true;
        return;
      }
      noWallet.hidden = true;
      submitBtn.disabled = false;
      wallets.forEach(function (w) {
        const opt = document.createElement("option");
        opt.value = w.name;
        opt.textContent = w.name + " (" + w.scheme.toUpperCase() + " — " + w.balance + " pièces)";
        select.appendChild(opt);
      });
    } catch (err) {
      window.BC.toast(err.message, "danger");
    }
  }

  async function loadMempool() {
    const container = document.getElementById("mempool-container");
    try {
      const txs = await window.BlockchainAPI.get("/api/mempool");
      if (!txs.length) {
        container.innerHTML =
          '<div class="empty-state">' +
            "<strong>Aucune transaction en attente.</strong>" +
            "Vous pouvez quand même miner un bloc vide (seule la récompense coinbase de 50 pièces sera créée) ou envoyer des pièces." +
          "</div>";
        return;
      }

      let rows = "";
      txs.forEach(function (tx) {
        rows +=
          "<tr>" +
            "<td>" + window.BC.schemeBadge(tx.scheme) + "</td>" +
            "<td>" + window.BC.escapeHtml(tx.sender_name || window.BC.truncateHex(tx.sender)) + "</td>" +
            "<td>" + window.BC.escapeHtml(tx.recipient_name || window.BC.truncateHex(tx.recipient)) + "</td>" +
            "<td><strong>" + window.BC.escapeHtml(tx.amount) + "</strong> pièces</td>" +
            '<td class="mono">' + window.BC.escapeHtml(tx.nonce) + "</td>" +
            '<td><span class="badge badge-warning">En attente (mempool)</span></td>' +
          "</tr>";
      });

      container.innerHTML =
        '<div class="table-wrap"><table class="table">' +
          "<thead><tr>" +
            "<th>Schéma</th><th>Expéditeur</th><th>Destinataire</th><th>Montant</th><th>Nonce</th><th>Statut</th>" +
          "</tr></thead>" +
          "<tbody>" + rows + "</tbody>" +
        "</table></div>";
    } catch (err) {
      container.innerHTML =
        '<div class="alert alert-danger">' + window.BC.escapeHtml(err.message) + "</div>";
    }
  }

  function animateCounter(el, target) {
    const steps = 16;
    let currentStep = 0;
    const timer = window.setInterval(function () {
      currentStep += 1;
      const val = Math.round((target * currentStep) / steps);
      el.textContent = val.toLocaleString("fr-FR");
      if (currentStep >= steps) {
        window.clearInterval(timer);
        el.textContent = target.toLocaleString("fr-FR");
      }
    }, 22);
  }

  async function onMine(ev) {
    ev.preventDefault();
    const minerName = document.getElementById("miner-wallet").value;
    const difficulty = Number(document.getElementById("mine-difficulty").value);
    const submitBtn = document.getElementById("mine-submit");
    const spinner = document.getElementById("mining-spinner");
    const resultBox = document.getElementById("mine-result");

    submitBtn.disabled = true;
    spinner.hidden = false;
    resultBox.hidden = true;

    try {
      const res = await window.BlockchainAPI.post("/api/mine", {
        miner_wallet: minerName,
        difficulty: difficulty,
      });
      document.getElementById("mine-result-title").textContent =
        "Bloc #" + res.block.index + " miné avec succès ! " + res.miner_name +
        " reçoit +" + res.reward + " pièces.";
      document.getElementById("mine-res-nonce").textContent = String(res.block.nonce);
      animateCounter(document.getElementById("mine-res-attempts"), res.attempts);
      document.getElementById("mine-res-duration").textContent = res.duration_ms + " ms";
      document.getElementById("mine-res-hash").innerHTML =
        window.BC.hashWidget(res.block.hash, "Hash du bloc #" + res.block.index);
      resultBox.hidden = false;

      window.BC.toast("Bloc #" + res.block.index + " ajouté à la chaîne.", "success");
      await loadMempool();
      await loadWallets();
      await window.BC.refreshChainStatus();
    } catch (err) {
      window.BC.toast(err.message, "danger");
    } finally {
      spinner.hidden = true;
      submitBtn.disabled = false;
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    const diffSelect = document.getElementById("mine-difficulty");
    const warning = document.getElementById("difficulty-warning");
    diffSelect.addEventListener("change", function () {
      warning.hidden = Number(diffSelect.value) < 5;
    });

    loadWallets();
    loadMempool();
    document.getElementById("mine-form").addEventListener("submit", onMine);
    document.getElementById("mempool-refresh").addEventListener("click", loadMempool);
  });
})();
