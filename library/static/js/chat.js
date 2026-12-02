/* AI chat page. History lives only in this page (current session); "New conversation" clears it. */
(function () {
  "use strict";
  var S = LIB.strings, el = LIB.el;
  var log = document.getElementById("chat-log");
  var empty = document.getElementById("chat-empty");
  var form = document.getElementById("chat-form");
  var input = document.getElementById("chat-input");
  var sendBtn = document.getElementById("chat-send");
  var errorBox = document.getElementById("chat-error");
  var loading = document.getElementById("chat-loading");
  var history = [];

  function addMessage(role, text) {
    if (empty) empty.hidden = true;
    var box = el("div", "msg " + (role === "user" ? "msg-user" : "msg-bot"));
    box.appendChild(el("span", "msg-label", role === "user" ? S.you : S.assistant));
    box.appendChild(document.createTextNode(text));
    log.appendChild(box);
    log.scrollTop = log.scrollHeight;
    return box;
  }

  function addReferences(box, books) {
    if (!books || !books.length) return;
    var refs = el("div", "refs");
    refs.appendChild(el("h4", null, S.library_refs));
    books.forEach(function (b) {
      var card = el("div", "ref-card");
      var link = el("a", null, b.title);
      link.href = "/books/" + encodeURIComponent(b.id);
      card.appendChild(link);
      card.appendChild(el("div", "muted", b.author + (b.year ? " (" + b.year + ")" : "")));
      var status = b.available ? S.available : S.borrowed;
      card.appendChild(el("div", null, "📍 " + b.section + " · " + S.shelf + " " + b.shelf + " · " + status));
      refs.appendChild(card);
    });
    box.appendChild(refs);
  }

  function setBusy(busy) {
    loading.hidden = !busy;
    sendBtn.disabled = busy;
    input.disabled = busy;
    if (!busy) input.focus();
  }

  function send(text) {
    errorBox.hidden = true;
    addMessage("user", text);
    setBusy(true);
    LIB.request("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, history: history.slice(-6) })
    }).then(function (res) {
      setBusy(false);
      if (!res.ok) { errorBox.textContent = LIB.errorMessage(res); errorBox.hidden = false; return; }
      var d = res.data;
      var box = addMessage("bot", d.answer);
      addReferences(box, d.books);
      if (d.notice) box.appendChild(el("div", "notice", d.notice));
      history.push({ role: "user", content: text });
      history.push({ role: "assistant", content: d.answer });
    }).catch(function () {
      setBusy(false);
      errorBox.textContent = S.chat_error;
      errorBox.hidden = false;
    });
  }

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var text = input.value.trim();
    if (!text) return;
    input.value = "";
    send(text);
  });

  document.querySelectorAll(".example-btn").forEach(function (btn) {
    btn.addEventListener("click", function () { send(btn.textContent.trim()); });
  });

  document.getElementById("chat-new").addEventListener("click", function () {
    history = [];
    errorBox.hidden = true;
    Array.prototype.slice.call(log.querySelectorAll(".msg")).forEach(function (n) { n.remove(); });
    if (empty) empty.hidden = false;
    input.focus();
  });
})();
