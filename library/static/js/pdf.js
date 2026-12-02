/* PDF assistant page: upload, ask, summarize, delete. All text is inserted with textContent. */
(function () {
  "use strict";
  var S = LIB.strings, el = LIB.el;
  var uploadForm = document.getElementById("pdf-upload-form");
  var fileInput = document.getElementById("pdf-file");
  var uploadBtn = document.getElementById("pdf-upload-btn");
  var uploadMsg = document.getElementById("pdf-upload-msg");
  var warnBox = document.getElementById("pdf-warning");
  var docList = document.getElementById("doc-list");
  var noDocs = document.getElementById("no-docs");
  var askForm = document.getElementById("pdf-ask-form");
  var question = document.getElementById("pdf-question");
  var summarizeBtn = document.getElementById("pdf-summarize");
  var errorBox = document.getElementById("pdf-error");
  var loading = document.getElementById("pdf-loading");
  var answerBox = document.getElementById("pdf-answer");

  function selectedDoc() {
    var r = docList.querySelector('input[name="doc"]:checked');
    return r ? parseInt(r.value, 10) : null;
  }

  function addDocItem(doc) {
    var li = el("li");
    li.dataset.id = doc.id;
    var label = el("label");
    var radio = el("input");
    radio.type = "radio"; radio.name = "doc"; radio.value = doc.id; radio.checked = true;
    label.appendChild(radio);
    label.appendChild(document.createTextNode(" "));
    label.appendChild(el("span", "doc-name", doc.filename));
    li.appendChild(label);
    var del = el("button", "link-button doc-delete", S["delete"]);
    del.type = "button";
    li.appendChild(del);
    docList.appendChild(li);
    noDocs.hidden = true;
  }

  function showError(msg) { errorBox.textContent = msg; errorBox.hidden = false; }

  uploadForm.addEventListener("submit", function (e) {
    e.preventDefault();
    if (!fileInput.files.length) return;
    var data = new FormData();
    data.append("file", fileInput.files[0]);
    uploadBtn.disabled = true;
    uploadMsg.textContent = S.uploading;
    warnBox.hidden = true;
    LIB.request("/api/pdf/upload", { method: "POST", body: data }).then(function (res) {
      uploadBtn.disabled = false;
      if (!res.ok) { uploadMsg.textContent = LIB.errorMessage(res); return; }
      var d = res.data;
      addDocItem(d);
      uploadMsg.textContent = S.uploaded_ok.replace("{pages}", d.pages).replace("{chunks}", d.chunks);
      if (d.warning) { warnBox.textContent = d.warning; warnBox.hidden = false; }
      uploadForm.reset();
    }).catch(function () { uploadBtn.disabled = false; uploadMsg.textContent = S.err_generic; });
  });

  docList.addEventListener("click", function (e) {
    if (!e.target.classList.contains("doc-delete")) return;
    var li = e.target.closest("li");
    LIB.request("/api/pdf/" + encodeURIComponent(li.dataset.id), { method: "DELETE" }).then(function (res) {
      if (res.ok) {
        li.remove();
        answerBox.hidden = true;
        if (!docList.children.length) noDocs.hidden = false;
        else docList.querySelector('input[name="doc"]').checked = true;
      } else { showError(LIB.errorMessage(res)); }
    });
  });

  function render(d) {
    answerBox.replaceChildren();
    if (d.warning) answerBox.appendChild(el("div", "flash info", d.warning));
    if (d.answer) {
      answerBox.appendChild(el("div", "answer-text", d.answer));
    }
    if (d.notice) answerBox.appendChild(el("div", "notice", d.notice));
    if (d.excerpts && d.excerpts.length) {
      answerBox.appendChild(el("h3", null, S.excerpts));
      d.excerpts.forEach(function (x) {
        var box = el("div", "excerpt");
        var head = S.source_doc + " · " + S.page + " " + x.page + (x.score !== null && x.score !== undefined ? " · " + x.score + "%" : "");
        box.appendChild(el("span", "page", head));
        box.appendChild(document.createTextNode(x.text));
        answerBox.appendChild(box);
      });
    }
    if (d.retrieval) {
      answerBox.appendChild(el("p", "muted", d.retrieval === "semantic" ? S.pdf_retrieval_semantic : S.pdf_retrieval_keyword));
    }
    answerBox.hidden = false;
  }

  function run(payload) {
    errorBox.hidden = true;
    var id = selectedDoc();
    if (id === null) { showError(S.pdf_select_doc); return; }
    payload.doc_id = id;
    loading.hidden = false;
    answerBox.hidden = true;
    LIB.request("/api/pdf/ask", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload)
    }).then(function (res) {
      loading.hidden = true;
      if (!res.ok) { showError(LIB.errorMessage(res)); return; }
      render(res.data);
    }).catch(function () { loading.hidden = true; showError(S.err_generic); });
  }

  askForm.addEventListener("submit", function (e) {
    e.preventDefault();
    var q = question.value.trim();
    if (q) run({ question: q, mode: "ask" });
  });
  summarizeBtn.addEventListener("click", function () { run({ mode: "summarize" }); });
})();
