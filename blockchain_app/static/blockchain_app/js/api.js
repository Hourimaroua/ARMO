/* Client API minimal avec gestion du jeton CSRF Django */
window.BlockchainAPI = (function () {
  "use strict";

  function getCookie(name) {
    const cookies = document.cookie ? document.cookie.split(";") : [];
    for (let i = 0; i < cookies.length; i += 1) {
      const c = cookies[i].trim();
      if (c.startsWith(name + "=")) {
        return decodeURIComponent(c.substring(name.length + 1));
      }
    }
    return "";
  }

  async function request(method, path, body) {
    const headers = { Accept: "application/json" };
    const options = {
      method: method,
      credentials: "same-origin",
      headers: headers,
    };
    if (method !== "GET" && method !== "HEAD") {
      headers["X-CSRFToken"] = getCookie("csrftoken");
      headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body || {});
    }

    let response;
    try {
      response = await fetch("/blockchain" + path, options);
    } catch (err) {
      throw { code: "NETWORK_ERROR", message: "Impossible de joindre le serveur local." };
    }

    let json = null;
    try {
      json = await response.json();
    } catch (err) {
      throw { code: "BAD_RESPONSE", message: "Réponse invalide du serveur (" + response.status + ")." };
    }

    if (!response.ok || !json || json.ok === false) {
      const error = (json && json.error) || {
        code: "HTTP_" + response.status,
        message: "Une erreur est survenue (" + response.status + ").",
      };
      throw error;
    }
    return json.data;
  }

  return {
    get: function (path) { return request("GET", path); },
    post: function (path, body) { return request("POST", path, body); },
  };
})();
