(function () {
  "use strict";

  function renderBench(data) {
    const out = document.getElementById("bench-result");
    const rows = data.results || [];
    if (!rows.length) {
      out.innerHTML = '<div class="empty-state">Aucun résultat disponible.</div>';
      return;
    }

    const tableRows = rows.map(function (r) {
      return (
        "<tr>" +
          "<td><strong>" + window.BC.escapeHtml(r.nom) + "</strong></td>" +
          '<td class="mono">' + r.gen_ms.toFixed(2) + " ms</td>" +
          '<td class="mono">' + r.sign_ms.toFixed(2) + " ms</td>" +
          '<td class="mono">' + r.ver_ms.toFixed(2) + " ms</td>" +
          '<td class="mono">' + window.BC.escapeHtml(r.taille_cle_priv) + " o</td>" +
          '<td class="mono">' + window.BC.escapeHtml(r.taille_cle_pub) + " o</td>" +
          '<td class="mono">' + window.BC.escapeHtml(r.taille_sig) + " o</td>" +
          '<td class="mono"><strong>' + r.debit_ver.toFixed(1) + " verif/s</strong></td>" +
        "</tr>"
      );
    }).join("");

    out.innerHTML =
      '<div class="table-wrap">' +
        '<table class="table">' +
          "<thead><tr>" +
            "<th>Schéma</th>" +
            "<th>Keygen</th>" +
            "<th>Signature</th>" +
            "<th>Vérification</th>" +
            "<th>Clé priv.</th>" +
            "<th>Clé pub.</th>" +
            "<th>Signature</th>" +
            "<th>Débit bloc</th>" +
          "</tr></thead>" +
          "<tbody>" + tableRows + "</tbody>" +
        "</table>" +
      "</div>" +
      '<p style="margin: 12px 0 0; font-size: 0.85rem; color: var(--color-text-muted);">' +
        "Moyennes sur <strong>" + window.BC.escapeHtml(data.iterations) + "</strong> itérations. " +
        "Note : EdDSA possède une clé publique plus compacte (32 octets contre 33 octets compressée en ECDSA) et évite l'inversion modulaire lors de la signature." +
      "</p>";
  }

  async function onRunBench() {
    const btn = document.getElementById("btn-run-bench");
    const out = document.getElementById("bench-result");
    const n = Number(document.getElementById("bench-iterations").value) || 5;
    btn.disabled = true;
    out.innerHTML = '<div class="empty-state"><strong>Mesures en cours…</strong> Exécution des opérations ECDSA et EdDSA.</div>';
    try {
      const data = await window.BlockchainAPI.post("/api/performances/run", { iterations: n });
      renderBench(data);
      window.BC.toast("Benchmark terminé (" + data.iterations + " itérations).", "success");
    } catch (err) {
      out.innerHTML = '<div class="alert alert-danger">' + window.BC.escapeHtml(err.message) + "</div>";
      window.BC.toast(err.message, "danger");
    } finally {
      btn.disabled = false;
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.getElementById("btn-run-bench").addEventListener("click", onRunBench);
  });
})();
