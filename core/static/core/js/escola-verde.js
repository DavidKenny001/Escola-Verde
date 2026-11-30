/* Comportamentos mínimos de interface — Escola Verde */
(function () {
  "use strict";

  // 1. Menu da barra pública no mobile
  var publicToggle = document.querySelector("[data-ev-nav-toggle]");
  var publicNav = document.getElementById("ev-nav-principal");
  if (publicToggle && publicNav) {
    publicToggle.addEventListener("click", function () {
      var aberto = publicNav.classList.toggle("is-open");
      publicToggle.setAttribute("aria-expanded", String(aberto));
    });
  }

  // 2. Gaveta da barra lateral no painel (mobile)
  var sidebar = document.getElementById("ev-sidebar");
  var overlay = document.getElementById("ev-overlay");
  var abrirSidebar = document.querySelector("[data-ev-sidebar-open]");
  var fecharSidebar = document.querySelector("[data-ev-sidebar-close]");

  function toggleSidebar(abrir) {
    if (!sidebar || !overlay) return;
    sidebar.classList.toggle("is-open", abrir);
    overlay.classList.toggle("is-open", abrir);
    if (abrirSidebar) abrirSidebar.setAttribute("aria-expanded", String(abrir));
  }

  if (abrirSidebar) {
    abrirSidebar.addEventListener("click", function () { toggleSidebar(true); });
  }
  if (fecharSidebar) {
    fecharSidebar.addEventListener("click", function () { toggleSidebar(false); });
  }
  if (overlay) {
    overlay.addEventListener("click", function () { toggleSidebar(false); });
  }
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && sidebar && sidebar.classList.contains("is-open")) {
      toggleSidebar(false);
    }
  });

  // 3. Garantir no mínimo 6 linhas no campo de texto sem alterar forms.py
  var campoTexto = document.querySelector('textarea[name="texto"]');
  if (campoTexto && (!campoTexto.getAttribute("rows") || Number(campoTexto.getAttribute("rows")) < 6)) {
    campoTexto.setAttribute("rows", "6");
  }

  // 4. Aviso leve no cliente para arquivos acima de 10 MB
  var LIMITE_BYTES = 10 * 1024 * 1024;
  document.querySelectorAll('input[type="file"]').forEach(function (input) {
    input.addEventListener("change", function () {
      var anterior = input.parentElement.querySelector(".ev-js-aviso-arquivo");
      if (anterior) anterior.remove();

      if (input.files && input.files[0] && input.files[0].size > LIMITE_BYTES) {
        var p = document.createElement("p");
        p.className = "ev-field-erro ev-js-aviso-arquivo";
        p.setAttribute("role", "alert");
        p.textContent = "Este arquivo ultrapassa 10 MB e pode ser recusado ao salvar.";
        input.insertAdjacentElement("afterend", p);
      }
    });
  });

  // 5. Evitar duplo envio ao clicar em Salvar/Entrar
  document.querySelectorAll('form[method="post"]').forEach(function (form) {
    form.addEventListener("submit", function () {
      var btn = form.querySelector('button[type="submit"]');
      if (btn && !btn.disabled) {
        btn.disabled = true;
        btn.textContent = "Enviando...";
      }
    });
  });

  // 6. Largura proporcional das barras horizontais do painel
  document.querySelectorAll("[data-percentual]").forEach(function (barra) {
    var valor = parseFloat(String(barra.getAttribute("data-percentual") || "0").replace(",", "."));
    if (!isNaN(valor)) {
      barra.style.width = Math.max(0, Math.min(100, valor)) + "%";
    }
  });
})();