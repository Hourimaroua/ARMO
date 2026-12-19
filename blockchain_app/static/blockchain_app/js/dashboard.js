(function () {
  "use strict";

  async function loadDashboard() {
    const state = await window.BC.refreshChainStatus();
    if (!state) return;

    document.getElementById("stat-height").textContent = String(state.height);
    document.getElementById("stat-mempool").textContent = String(state.mempool_size);
    document.getElementById("stat-wallets").textContent = String(state.wallet_count);
    document.getElementById("stat-difficulty").textContent = String(state.difficulty) + " zéros";
    document.getElementById("stat-total-tx").textContent = String(state.total_transactions);

    const validEl = document.getElementById("stat-valid");
    if (state.valid) {
      validEl.innerHTML = '<span class="badge badge-valid">Valide</span>';
    } else {
      validEl.innerHTML = '<span class="badge badge-invalid">Corrompue</span>';
    }

    const hashBox = document.getElementById("last-block-hash");
    hashBox.innerHTML =
      "<strong>Bloc #" + window.BC.escapeHtml(state.last_block_index) + "</strong> — " +
      window.BC.hashWidget(state.last_block_hash, "Hash du dernier bloc");

    const note = document.getElementById("ecdsa-note");
    if (note) note.hidden = !state.ecdsa_is_temporary;
  }

  document.addEventListener("DOMContentLoaded", function () {
    loadDashboard();
    const btn = document.getElementById("btn-refresh-dashboard");
    if (btn) btn.addEventListener("click", loadDashboard);
  });
})();
