(function () {
  "use strict";

  let walletsCache = [];

  function findWallet(name) {
    return walletsCache.find(function (w) { return w.name === name; }) || null;
  }

  function updateSenderHint() {
    const fromSelect = document.getElementById("tx-from");
    const hint = document.getElementById("tx-from-hint");
    const w = findWallet(fromSelect.value);
    if (!w) {
      hint.textContent = "";
      return;
    }
    hint.textContent =
      "Solde disponible : " + w.balance + " pièces · Schéma : " + w.scheme.toUpperCase() +
      " · Prochain nonce : " + w.next_nonce;
  }

  async function loadWallets() {
    const fromSelect = document.getElementById("tx-from");
    const toSelect = document.getElementById("tx-to");
    const hintBox = document.getElementById("send-empty-hint");
    const submitBtn = document.getElementById("tx-submit");

    try {
      walletsCache = await window.BlockchainAPI.get("/api/wallets");
      fromSelect.innerHTML = "";
      toSelect.innerHTML = "";

      if (walletsCache.length < 2) {
        hintBox.hidden = false;
        submitBtn.disabled = true;
      } else {
        hintBox.hidden = true;
        submitBtn.disabled = false;
      }

      walletsCache.forEach(function (w) {
        const opt1 = document.createElement("option");
        opt1.value = w.name;
        opt1.textContent = w.name + " (" + w.scheme.toUpperCase() + " — " + w.balance + " pièces)";
        fromSelect.appendChild(opt1);

        const opt2 = document.createElement("option");
        opt2.value = w.name;
        opt2.textContent = w.name + " (" + w.scheme.toUpperCase() + ")";
        toSelect.appendChild(opt2);
      });

      if (walletsCache.length >= 2) {
        toSelect.selectedIndex = 1;
      }
      updateSenderHint();
    } catch (err) {
      window.BC.toast(err.message, "danger");
    }
  }

  async function onSubmit(ev) {
    ev.preventDefault();
    const fromName = document.getElementById("tx-from").value;
    const toName = document.getElementById("tx-to").value;
    const amountRaw = document.getElementById("tx-amount").value.trim();
    const toErr = document.getElementById("tx-to-error");
    const amountErr = document.getElementById("tx-amount-error");
    const submitBtn = document.getElementById("tx-submit");

    toErr.hidden = true;
    amountErr.hidden = true;

    let valid = true;
    if (!toName || fromName === toName) {
      toErr.textContent = "Le destinataire doit être différent de l'expéditeur.";
      toErr.hidden = false;
      valid = false;
    }

    const amount = Number(amountRaw);
    if (!amountRaw || !Number.isInteger(amount) || amount <= 0) {
      amountErr.textContent = "Veuillez saisir un montant entier strictement positif.";
      amountErr.hidden = false;
      valid = false;
    } else {
      const sender = findWallet(fromName);
      if (sender && amount > sender.balance) {
        amountErr.textContent =
          "Solde insuffisant : " + sender.name + " dispose de " + sender.balance +
          " pièces (il faut miner un bloc pour recevoir la récompense de 50 pièces).";
        amountErr.hidden = false;
        valid = false;
      }
    }

    if (!valid) return;

    submitBtn.disabled = true;
    try {
      const tx = await window.BlockchainAPI.post("/api/transactions", {
        from_wallet: fromName,
        to: toName,
        amount: amount,
      });

      document.getElementById("tx-amount").value = "";
      document.getElementById("tx-result-scheme").innerHTML = window.BC.schemeBadge(tx.scheme);
      document.getElementById("tx-result-id").innerHTML = window.BC.hashWidget(tx.tx_id, "Identifiant de la transaction");
      document.getElementById("tx-result-nonce").textContent = String(tx.nonce);
      document.getElementById("tx-result-sig").textContent = tx.signature;
      document.getElementById("tx-result-card").hidden = false;

      window.BC.toast("Transaction signée et ajoutée au mempool.", "success");
      await loadWallets();
      await window.BC.refreshChainStatus();
    } catch (err) {
      window.BC.toast(err.message, "danger");
      if (err.code === "INSUFFICIENT_BALANCE" || err.code === "BAD_AMOUNT") {
        amountErr.textContent = err.message;
        amountErr.hidden = false;
      } else if (err.code === "SAME_SENDER_RECIPIENT") {
        toErr.textContent = err.message;
        toErr.hidden = false;
      }
    } finally {
      submitBtn.disabled = walletsCache.length < 2;
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    loadWallets();
    document.getElementById("tx-from").addEventListener("change", updateSenderHint);
    document.getElementById("send-form").addEventListener("submit", onSubmit);
  });
})();
