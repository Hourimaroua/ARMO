/* Utilitaires partagés : échappement DOM, troncature/copie, toasts, modal, statut global */
window.BC = (function () {
  "use strict";

  function escapeHtml(value) {
    return String(value === null || value === undefined ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function truncateHex(hex) {
    const s = String(hex || "");
    if (s.length <= 18) return s;
    return s.slice(0, 8) + "…" + s.slice(-6);
  }

  function schemeBadge(scheme) {
    const s = String(scheme || "").toLowerCase();
    if (s === "ecdsa") return '<span class="badge badge-ecdsa">ECDSA</span>';
    if (s === "eddsa") return '<span class="badge badge-eddsa">EdDSA</span>';
    if (s === "coinbase" || s === "") return '<span class="badge badge-coinbase">Coinbase</span>';
    return '<span class="badge">' + escapeHtml(scheme) + "</span>";
  }

  function hashWidget(value, label) {
    const safeVal = escapeHtml(value);
    const safeLabel = escapeHtml(label || "Valeur complète");
    const shortVal = escapeHtml(truncateHex(value));
    return (
      '<span class="hash-cell">' +
        '<span class="hash-text" data-full-value="' + safeVal + '" data-full-label="' + safeLabel + '" title="' + safeVal + '">' +
          shortVal +
        "</span>" +
        '<button type="button" class="btn-copy" data-copy="' + safeVal + '">Copier</button>' +
      "</span>"
    );
  }

  function formatDate(ts) {
    if (!ts) return "Genèse";
    try {
      return new Date(Number(ts) * 1000).toLocaleString("fr-FR");
    } catch (e) {
      return String(ts);
    }
  }

  function toast(message, type) {
    const container = document.getElementById("toast-container");
    if (!container) return;
    const el = document.createElement("div");
    el.className = "toast toast-" + (type || "info");
    el.textContent = String(message);
    container.appendChild(el);
    window.setTimeout(function () {
      if (el.parentNode) el.parentNode.removeChild(el);
    }, 3600);
  }

  function openModal(title, value) {
    const backdrop = document.getElementById("value-modal");
    const titleEl = document.getElementById("value-modal-title");
    const bodyEl = document.getElementById("value-modal-body");
    if (!backdrop || !titleEl || !bodyEl) return;
    titleEl.textContent = title || "Valeur complète";
    bodyEl.textContent = value || "";
    backdrop.hidden = false;
  }

  function closeModal() {
    const backdrop = document.getElementById("value-modal");
    if (backdrop) backdrop.hidden = true;
  }

  async function refreshChainStatus() {
    const badge = document.getElementById("topbar-chain-status");
    if (!badge) return null;
    try {
      const state = await window.BlockchainAPI.get("/api/state");
      if (state.valid) {
        badge.className = "chain-status-badge is-valid";
        badge.innerHTML = '<span class="status-dot"></span><span>Chaîne valide</span>';
      } else {
        badge.className = "chain-status-badge is-invalid";
        badge.innerHTML = '<span class="status-dot"></span><span>Chaîne corrompue</span>';
      }
      return state;
    } catch (err) {
      badge.className = "chain-status-badge is-invalid";
      badge.innerHTML = '<span class="status-dot"></span><span>Erreur d\'état</span>';
      return null;
    }
  }

  function bindGlobalEvents() {
    // Panneaux collapsibles "Comprendre"
    document.querySelectorAll(".comprendre-toggle").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const panel = btn.nextElementSibling;
        if (!panel) return;
        const isHidden = panel.hidden;
        panel.hidden = !isHidden;
        btn.setAttribute("aria-expanded", String(isHidden));
        const chevron = btn.querySelector(".comprendre-chevron");
        if (chevron) chevron.textContent = isHidden ? "Masquer ▲" : "Afficher ▼";
      });
    });

    // Délégation globale pour Copier et Voir valeur complète
    document.addEventListener("click", function (ev) {
      const copyBtn = ev.target.closest("[data-copy]");
      if (copyBtn) {
        const text = copyBtn.getAttribute("data-copy") || "";
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(function () {
            const orig = copyBtn.textContent;
            copyBtn.textContent = "Copié !";
            window.setTimeout(function () { copyBtn.textContent = orig; }, 1200);
          }).catch(function () {
            openModal("Copier manuellement", text);
          });
        } else {
          openModal("Copier manuellement", text);
        }
        return;
      }

      const fullBtn = ev.target.closest("[data-full-value]");
      if (fullBtn) {
        openModal(
          fullBtn.getAttribute("data-full-label") || "Valeur complète",
          fullBtn.getAttribute("data-full-value") || ""
        );
      }
    });

    const closeBtn = document.getElementById("value-modal-close");
    if (closeBtn) closeBtn.addEventListener("click", closeModal);
    const backdrop = document.getElementById("value-modal");
    if (backdrop) {
      backdrop.addEventListener("click", function (ev) {
        if (ev.target === backdrop) closeModal();
      });
    }
    const copyModalBtn = document.getElementById("value-modal-copy");
    if (copyModalBtn) {
      copyModalBtn.addEventListener("click", function () {
        const text = (document.getElementById("value-modal-body") || {}).textContent || "";
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(function () {
            toast("Copié dans le presse-papiers.", "success");
          });
        }
      });
    }
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") closeModal();
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    bindGlobalEvents();
    refreshChainStatus();
  });

  return {
    escapeHtml: escapeHtml,
    truncateHex: truncateHex,
    schemeBadge: schemeBadge,
    hashWidget: hashWidget,
    formatDate: formatDate,
    toast: toast,
    openModal: openModal,
    refreshChainStatus: refreshChainStatus,
  };
})();
