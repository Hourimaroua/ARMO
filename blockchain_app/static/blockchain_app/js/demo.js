(function () {
  "use strict";

  const ctx = {
    txBlock: null,
    txIndex: 1,
    done: {},
    results: {},
  };

  const STEPS = [
    {
      id: "wallets",
      title: "Créer les portefeuilles Alice (ECDSA) et Bob (EdDSA)",
      desc: "Génère deux paires de clés utilisant deux schémas cryptographiques différents dans le même réseau.",
      label: "Créer Alice & Bob",
      run: async function () {
        await window.BlockchainAPI.post("/api/demo/reset", {});
        await window.BlockchainAPI.post("/api/wallets", { name: "Alice", scheme: "ecdsa" });
        await window.BlockchainAPI.post("/api/wallets", { name: "Bob", scheme: "eddsa" });
        ctx.txBlock = null;
        return "Alice (ECDSA) et Bob (EdDSA) créés avec un solde de 0.";
      },
    },
    {
      id: "mine1",
      title: "Miner un bloc pour Alice (récompense coinbase)",
      desc: "Exécute la preuve de travail (difficulté 3) pour créditer 50 pièces à Alice.",
      label: "Miner (bloc 1)",
      run: async function () {
        const res = await window.BlockchainAPI.post("/api/mine", { miner_wallet: "Alice", difficulty: 3 });
        return "Bloc #" + res.block.index + " miné en " + res.attempts + " essais (" + res.duration_ms + " ms). Alice a 50 pièces.";
      },
    },
    {
      id: "send",
      title: "Envoyer 15 pièces d'Alice vers Bob",
      desc: "Signe une transaction ECDSA avec le nonce 0 et la place dans le mempool.",
      label: "Envoyer 15",
      run: async function () {
        const tx = await window.BlockchainAPI.post("/api/transactions", {
          from_wallet: "Alice",
          to: "Bob",
          amount: 15,
        });
        return "Transaction signée (" + tx.scheme.toUpperCase() + ", nonce " + tx.nonce + ") ajoutée au mempool.";
      },
    },
    {
      id: "mine2",
      title: "Miner le bloc contenant la transaction",
      desc: "Confirme la transaction dans un nouveau bloc miné par Bob (qui reçoit +50 pièces).",
      label: "Miner (bloc 2)",
      run: async function () {
        const res = await window.BlockchainAPI.post("/api/mine", { miner_wallet: "Bob", difficulty: 3 });
        ctx.txBlock = res.block.index;
        ctx.txIndex = res.block.transactions.length > 1 ? 1 : 0;
        return "Bloc #" + res.block.index + " confirmé en " + res.attempts + " essais (" + res.duration_ms + " ms).";
      },
    },
    {
      id: "verify",
      title: "Vérifier la signature de la transaction",
      desc: "Contrôle cryptographiquement que la transaction confirmée a bien été signée par Alice.",
      label: "Vérifier signature",
      run: async function () {
        const bIdx = ctx.txBlock !== null ? ctx.txBlock : 2;
        const res = await window.BlockchainAPI.post("/api/verify-transaction", {
          block_index: bIdx,
          tx_index: ctx.txIndex,
        });
        return (res.valid ? "✓ " : "✕ ") + res.message;
      },
    },
    {
      id: "validate1",
      title: "Valider toute la chaîne",
      desc: "Recalcule chaque hash, preuve de travail, racine de Merkle, signature, nonce et solde.",
      label: "Valider",
      run: async function () {
        const r = await window.BlockchainAPI.post("/api/validate", {});
        return (r.valid ? "✓ Valide : " : "✕ Invalide : ") +
          r.blocks_checked + " blocs, " + r.signatures_checked + " signature(s) en " + r.elapsed_ms + " ms.";
      },
    },
    {
      id: "tamper",
      title: "Falsifier le montant de la transaction (15 → 999)",
      desc: "Modifie directement une donnée déjà inscrite dans la chaîne pour simuler une attaque.",
      label: "Altérer",
      run: async function () {
        const bIdx = ctx.txBlock !== null ? ctx.txBlock : 2;
        const r = await window.BlockchainAPI.post("/api/demo/tamper", {
          block_index: bIdx,
          tx_index: ctx.txIndex,
          amount: 999,
        });
        return "Bloc #" + r.block_index + " altéré : " + r.old_amount + " → " + r.new_amount + " pièces.";
      },
    },
    {
      id: "validate2",
      title: "Valider à nouveau la chaîne",
      desc: "La validation doit repérer immédiatement l'anomalie sur le bloc altéré.",
      label: "Re-valider",
      run: async function () {
        const r = await window.BlockchainAPI.post("/api/validate", {});
        if (r.valid) return "Attendu : corrompue, obtenu : valide.";
        return "✕ Corruption détectée au bloc #" + r.error.block_index + " [" + r.error.code + "] : " + r.error.message;
      },
    },
    {
      id: "replay",
      title: "Tenter une attaque par rejeu",
      desc: "Resoumet la transaction déjà minée : rejetée pour nonce déjà utilisé (ou signature invalide si elle vient d'être altérée à l'étape 7).",
      label: "Rejouer",
      run: async function () {
        const bIdx = ctx.txBlock !== null ? ctx.txBlock : 2;
        const r = await window.BlockchainAPI.post("/api/demo/replay", {
          block_index: bIdx,
          tx_index: ctx.txIndex,
        });
        if (!r.accepted) {
          return "🛡️ Rejeu bloqué [" + r.error.code + "] : " + r.error.message;
        }
        return "Attention : transaction acceptée.";
      },
    },
    {
      id: "reset",
      title: "Réinitialiser la démonstration",
      desc: "Nettoie les portefeuilles et revient au bloc genèse vide et valide.",
      label: "Réinitialiser",
      run: async function () {
        await window.BlockchainAPI.post("/api/demo/reset", {});
        ctx.txBlock = null;
        return "Réseau remis à zéro (bloc genèse uniquement).";
      },
    },
  ];

  function render() {
    const container = document.getElementById("demo-steps");
    container.innerHTML = STEPS.map(function (step, i) {
      const done = !!ctx.done[step.id];
      const result = ctx.results[step.id];
      return (
        '<div class="demo-step ' + (done ? "is-done" : "") + '">' +
          '<div class="demo-step-left">' +
            '<span class="demo-step-num">' + (done ? "✓" : String(i + 1)) + "</span>" +
            "<div>" +
              '<div class="demo-step-title">' + window.BC.escapeHtml(step.title) + "</div>" +
              '<div class="demo-step-desc">' + window.BC.escapeHtml(step.desc) + "</div>" +
              (result ? '<div class="demo-step-result">' + window.BC.escapeHtml(result) + "</div>" : "") +
            "</div>" +
          "</div>" +
          '<button type="button" class="btn ' + (done ? "btn-secondary" : "btn-primary") + ' btn-sm" data-step-id="' + window.BC.escapeHtml(step.id) + '">' +
            window.BC.escapeHtml(step.label) +
          "</button>" +
        "</div>"
      );
    }).join("");

    container.querySelectorAll("[data-step-id]").forEach(function (btn) {
      btn.addEventListener("click", async function () {
        const id = btn.getAttribute("data-step-id");
        const step = STEPS.find(function (s) { return s.id === id; });
        if (!step) return;
        btn.disabled = true;
        try {
          const msg = await step.run();
          ctx.done[id] = true;
          ctx.results[id] = msg;
          await window.BC.refreshChainStatus();
          render();
          window.BC.toast("Étape terminée : " + step.label, "success");
        } catch (err) {
          window.BC.toast(err.message, "danger");
          btn.disabled = false;
        }
      });
    });
  }

  async function onLoadDemo() {
    const btn = document.getElementById("btn-load-demo");
    btn.disabled = true;
    try {
      const state = await window.BlockchainAPI.post("/api/demo/load", {});
      ctx.txBlock = 3;
      ctx.txIndex = 1;
      await window.BC.refreshChainStatus();
      window.BC.toast(
        "Données de démo chargées (" + state.height + " blocs, " + state.wallet_count + " portefeuilles).",
        "success"
      );
    } catch (err) {
      window.BC.toast(err.message, "danger");
    } finally {
      btn.disabled = false;
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    render();
    document.getElementById("btn-load-demo").addEventListener("click", onLoadDemo);
  });
})();
