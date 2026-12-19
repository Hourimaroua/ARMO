(function () {
  "use strict";

  let brokenIndex = null;
  let selectedIndex = null;

  function renderChain(blocks, validationError) {
    const scroll = document.getElementById("chain-scroll");
    const banner = document.getElementById("chain-broken-banner");

    brokenIndex = validationError ? validationError.block_index : null;
    if (validationError) {
      banner.hidden = false;
      banner.innerHTML =
        "<strong>Chaîne corrompue à partir du bloc #" + window.BC.escapeHtml(validationError.block_index) +
        " :</strong> " + window.BC.escapeHtml(validationError.message) +
        ' (<span class="mono">' + window.BC.escapeHtml(validationError.code) + "</span>)";
    } else {
      banner.hidden = true;
    }

    if (!blocks.length) {
      scroll.innerHTML = '<div class="empty-state"><strong>Aucun bloc.</strong></div>';
      return;
    }

    let html = "";
    blocks.forEach(function (b, idx) {
      const isBroken = brokenIndex !== null && b.index === brokenIndex;
      const isSelected = selectedIndex === b.index;
      if (idx > 0) {
        const arrowBroken = brokenIndex !== null && b.index === brokenIndex;
        html += '<div class="chain-arrow ' + (arrowBroken ? "is-broken" : "") + '" aria-hidden="true">→</div>';
      }
      html +=
        '<button type="button" class="block-card ' +
          (isBroken ? "is-broken " : "") +
          (isSelected ? "is-selected " : "") +
          '" data-block-index="' + window.BC.escapeHtml(b.index) + '">' +
          '<div class="block-card-head">' +
            "<span>Bloc #" + window.BC.escapeHtml(b.index) + "</span>" +
            (isBroken
              ? '<span class="badge badge-invalid">Cassé</span>'
              : '<span class="badge badge-valid">' + window.BC.escapeHtml(b.tx_count) + " tx</span>") +
          "</div>" +
          '<div class="block-card-meta">Hash :</div>' +
          '<div class="block-card-hash">' + window.BC.escapeHtml(window.BC.truncateHex(b.hash)) + "</div>" +
          '<div class="block-card-meta">Précédent :</div>' +
          '<div class="block-card-hash">' + window.BC.escapeHtml(window.BC.truncateHex(b.previous_hash)) + "</div>" +
        "</button>";
    });

    scroll.innerHTML = html;
    scroll.querySelectorAll("[data-block-index]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const idx = Number(btn.getAttribute("data-block-index"));
        selectBlock(idx);
      });
    });
  }

  async function selectBlock(index) {
    selectedIndex = index;
    document.querySelectorAll(".block-card").forEach(function (el) {
      el.classList.toggle("is-selected", Number(el.getAttribute("data-block-index")) === index);
    });

    const card = document.getElementById("block-detail-card");
    try {
      const b = await window.BlockchainAPI.get("/api/blocks/" + index);
      card.hidden = false;
      document.getElementById("detail-title").textContent =
        "Détail du bloc #" + b.index + (b.index === 0 ? " (genèse)" : "");
      const allOk = (b.checks || []).every(function (c) { return c.ok; });
      document.getElementById("detail-status-badge").innerHTML = allOk
        ? '<span class="badge badge-valid">Intègre</span>'
        : '<span class="badge badge-invalid">Anomalie détectée</span>';

      document.getElementById("detail-timestamp").textContent = window.BC.formatDate(b.timestamp);
      document.getElementById("detail-difficulty").textContent = String(b.difficulty) + " zéros";
      document.getElementById("detail-nonce").textContent = String(b.nonce);
      document.getElementById("detail-hash").innerHTML = window.BC.hashWidget(b.hash, "Hash du bloc #" + b.index);
      document.getElementById("detail-prev-hash").innerHTML = window.BC.hashWidget(b.previous_hash, "Hash précédent du bloc #" + b.index);
      document.getElementById("detail-merkle").innerHTML = window.BC.hashWidget(b.merkle_root, "Racine de Merkle du bloc #" + b.index);

      const checksEl = document.getElementById("detail-checks");
      checksEl.innerHTML = (b.checks || []).map(function (c) {
        return (
          '<div class="check-item ' + (c.ok ? "is-ok" : "is-ko") + '">' +
            "<span>" + window.BC.escapeHtml(c.label) + "</span>" +
            "<span>" + (c.ok ? "✓ OK" : "✕ Échec") + "</span>" +
          "</div>"
        );
      }).join("");

      const txsEl = document.getElementById("detail-txs");
      if (!b.transactions.length) {
        txsEl.innerHTML = '<div class="empty-state"><strong>Aucune transaction dans ce bloc.</strong>Le bloc genèse est vide par convention.</div>';
        return;
      }

      let rows = "";
      b.transactions.forEach(function (tx, txIdx) {
        const senderLabel = tx.is_coinbase
          ? "COINBASE (récompense)"
          : window.BC.escapeHtml(tx.sender_name || window.BC.truncateHex(tx.sender));
        const recipLabel = window.BC.escapeHtml(tx.recipient_name || window.BC.truncateHex(tx.recipient));

        rows +=
          "<tr>" +
            '<td class="mono">#' + txIdx + "</td>" +
            "<td>" + window.BC.schemeBadge(tx.is_coinbase ? "coinbase" : tx.scheme) + "</td>" +
            "<td>" + senderLabel + "</td>" +
            "<td>" + recipLabel + "</td>" +
            "<td><strong>" + window.BC.escapeHtml(tx.amount) + "</strong> pièces</td>" +
            '<td class="mono">' + window.BC.escapeHtml(tx.nonce) + "</td>" +
            '<td><span class="badge badge-valid">Confirmée (bloc ' + b.index + ")</span></td>" +
            "<td>" +
              '<button type="button" class="btn btn-secondary btn-sm" data-verify-tx="' + txIdx + '" data-verify-block="' + b.index + '">Vérifier la signature</button>' +
              '<div id="verify-res-' + b.index + "-" + txIdx + '" style="margin-top: 6px;"></div>' +
            "</td>" +
          "</tr>";
      });

      txsEl.innerHTML =
        '<div class="table-wrap"><table class="table">' +
          "<thead><tr>" +
            "<th>#</th><th>Schéma</th><th>Expéditeur</th><th>Destinataire</th><th>Montant</th><th>Nonce</th><th>Statut</th><th>Contrôle</th>" +
          "</tr></thead>" +
          "<tbody>" + rows + "</tbody>" +
        "</table></div>";

      txsEl.querySelectorAll("[data-verify-tx]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          verifyTx(
            Number(btn.getAttribute("data-verify-block")),
            Number(btn.getAttribute("data-verify-tx")),
            btn
          );
        });
      });
    } catch (err) {
      window.BC.toast(err.message, "danger");
    }
  }

  async function verifyTx(blockIndex, txIndex, btn) {
    const out = document.getElementById("verify-res-" + blockIndex + "-" + txIndex);
    btn.disabled = true;
    try {
      const res = await window.BlockchainAPI.post("/api/verify-transaction", {
        block_index: blockIndex,
        tx_index: txIndex,
      });
      out.innerHTML = res.valid
        ? '<span class="badge badge-valid">✓ Valide</span> <span class="field-hint">' + window.BC.escapeHtml(res.message) + "</span>"
        : '<span class="badge badge-invalid">✕ Invalide</span> <span class="field-hint">' + window.BC.escapeHtml(res.message) + "</span>";
    } catch (err) {
      window.BC.toast(err.message, "danger");
    } finally {
      btn.disabled = false;
    }
  }

  async function loadChain() {
    const state = await window.BC.refreshChainStatus();
    try {
      const blocks = await window.BlockchainAPI.get("/api/blocks");
      const valError = state ? state.validation_error : null;
      if (selectedIndex === null && blocks.length) {
        selectedIndex = valError ? valError.block_index : blocks[blocks.length - 1].index;
      }
      renderChain(blocks, valError);
      if (selectedIndex !== null && selectedIndex < blocks.length) {
        await selectBlock(selectedIndex);
      }
    } catch (err) {
      window.BC.toast(err.message, "danger");
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    loadChain();
    document.getElementById("chain-refresh").addEventListener("click", loadChain);
  });
})();
