/* Shared helpers: i18n strings, CSRF token, mobile menu, loading state, delete confirmation. */
(function () {
  "use strict";
  window.LIB = {
    strings: JSON.parse(document.getElementById("i18n-data").textContent),
    csrf: function () {
      var m = document.querySelector('meta[name="csrf-token"]');
      return m ? m.content : "";
    },
    // POST/DELETE helper that always sends the CSRF header and returns {ok, status, data}
    request: function (url, options) {
      options = options || {};
      options.headers = Object.assign({ "X-CSRF-Token": LIB.csrf() }, options.headers || {});
      options.credentials = "same-origin";
      return fetch(url, options).then(function (resp) {
        return resp.json().catch(function () { return {}; }).then(function (data) {
          return { ok: resp.ok, status: resp.status, data: data };
        });
      });
    },
    errorMessage: function (result) {
      return (result && result.data && result.data.error && result.data.error.message) || LIB.strings.err_generic;
    },
    el: function (tag, className, text) {
      var node = document.createElement(tag);
      if (className) node.className = className;
      if (text !== undefined && text !== null) node.textContent = text; // textContent: never parses HTML
      return node;
    }
  };

  var toggle = document.querySelector(".nav-toggle");
  var nav = document.getElementById("site-nav");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  // Show "Searching..." while a search form is submitted (semantic search can take a moment).
  document.querySelectorAll("form[data-loading]").forEach(function (form) {
    form.addEventListener("submit", function () {
      var btn = form.querySelector('button[type="submit"]');
      if (btn) { btn.disabled = true; btn.textContent = LIB.strings.searching; }
    });
  });

  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      if (!window.confirm(form.getAttribute("data-confirm"))) e.preventDefault();
    });
  });
})();
