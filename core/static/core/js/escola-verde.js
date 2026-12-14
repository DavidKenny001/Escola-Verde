/* Comportamentos e micro-interações — Escola Verde */
(function () {
  "use strict";

  var reduzMovimento = (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) ||
    document.documentElement.classList.contains("ev-sem-movimento");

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

  if (abrirSidebar) abrirSidebar.addEventListener("click", function () { toggleSidebar(true); });
  if (fecharSidebar) fecharSidebar.addEventListener("click", function () { toggleSidebar(false); });
  if (overlay) overlay.addEventListener("click", function () { toggleSidebar(false); });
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

  // 5. Evitar duplo envio em formulários POST
  document.querySelectorAll('form[method="post"]').forEach(function (form) {
    form.addEventListener("submit", function () {
      var btn = form.querySelector('button[type="submit"]');
      if (btn && !btn.disabled) {
        btn.disabled = true;
        btn.textContent = "Enviando...";
      }
    });
  });

  // 6. Animação suave das barras horizontais e entrada dos cards
  function animarVisualizacoes(escopo) {
    var raiz = escopo || document;
    var barras = raiz.querySelectorAll("[data-percentual]");

    barras.forEach(function (barra) {
      var valor = parseFloat(String(barra.getAttribute("data-percentual") || "0").replace(",", "."));
      if (isNaN(valor)) return;
      var largura = Math.max(0, Math.min(100, valor)) + "%";
      if (reduzMovimento) {
        barra.style.width = largura;
      } else {
        barra.style.width = "0%";
        window.requestAnimationFrame(function () {
          window.requestAnimationFrame(function () {
            barra.style.width = largura;
          });
        });
      }
    });

    if (!reduzMovimento) {
      raiz.querySelectorAll(".ev-stat, .ev-card, .ev-table-wrap").forEach(function (el, idx) {
        el.classList.remove("ev-anim-in");
        el.style.animationDelay = Math.min(idx * 35, 180) + "ms";
        void el.offsetWidth;
        el.classList.add("ev-anim-in");
      });
    }
  }

  animarVisualizacoes(document);

  // 7. Filtros dinâmicos independentes por bloco (Progressive Enhancement)
  function montarUrlFiltro(form, limpar) {
    var base = form.getAttribute("action") || window.location.pathname;
    var atual = window.location.pathname === base ? window.location.search : "";
    var params = new URLSearchParams(atual);
    var chavePagina = form.getAttribute("data-ev-page-param") || "page";
    params.delete(chavePagina);

    form.querySelectorAll("select[name], input[name]").forEach(function (campo) {
      if (campo.type === "hidden" || campo.disabled) return;
      var nome = campo.getAttribute("name");
      if (!nome) return;
      if (limpar) {
        campo.value = "";
        params.delete(nome);
      } else {
        var limpo = String(campo.value || "").trim();
        if (limpo) params.set(nome, limpo);
        else params.delete(nome);
      }
    });

    var qs = params.toString();
    return qs ? base + "?" + qs : base;
  }

  function atualizarAreaFiltrada(url, origemEl) {
    var alvo = origemEl ? origemEl.closest("[data-ev-filtro-alvo]") : document.querySelector("[data-ev-filtro-alvo]");
    if (!alvo || !window.fetch || !window.DOMParser) {
      window.location.href = url;
      return;
    }

    var nomeAlvo = alvo.getAttribute("data-ev-filtro-alvo");
    alvo.classList.add("is-loading");
    alvo.setAttribute("aria-busy", "true");

    fetch(url, { headers: { "X-Requested-With": "fetch" } })
      .then(function (resp) {
        if (!resp.ok) throw new Error("Erro ao carregar filtro");
        return resp.text();
      })
      .then(function (html) {
        var doc = new window.DOMParser().parseFromString(html, "text/html");
        var seletor = nomeAlvo ? '[data-ev-filtro-alvo="' + nomeAlvo + '"]' : "[data-ev-filtro-alvo]";
        var novoAlvo = doc.querySelector(seletor);
        if (!novoAlvo) {
          window.location.href = url;
          return;
        }
        alvo.innerHTML = novoAlvo.innerHTML;
        alvo.classList.remove("is-loading");
        alvo.removeAttribute("aria-busy");

        var statsAtual = document.querySelector("[data-ev-stats]");
        var statsNovo = doc.querySelector("[data-ev-stats]");
        if (statsAtual && statsNovo) {
          statsAtual.innerHTML = statsNovo.innerHTML;
          animarVisualizacoes(statsAtual);
        }

        if (window.history && window.history.replaceState) {
          window.history.replaceState(null, "", url);
        }
        animarVisualizacoes(alvo);
      })
      .catch(function () {
        window.location.href = url;
      });
  }

  document.addEventListener("change", function (e) {
    var select = e.target.closest("[data-ev-ajax-filtro] select");
    if (!select) return;
    var form = select.closest("form");
    if (form) atualizarAreaFiltrada(montarUrlFiltro(form, false), form);
  });

  document.addEventListener("submit", function (e) {
    var form = e.target.closest("[data-ev-ajax-filtro]");
    if (!form) return;
    e.preventDefault();
    atualizarAreaFiltrada(montarUrlFiltro(form, false), form);
  });

  document.addEventListener("click", function (e) {
    var limpar = e.target.closest("[data-ev-filtro-limpar]");
    if (limpar) {
      var alvo = limpar.closest("[data-ev-filtro-alvo]");
      var form = alvo ? alvo.querySelector("[data-ev-ajax-filtro]") : null;
      if (form) {
        e.preventDefault();
        atualizarAreaFiltrada(montarUrlFiltro(form, true), form);
      }
      return;
    }

    var linkPag = e.target.closest("[data-ev-filtro-alvo] .ev-paginacao a");
    if (!linkPag) return;
    var href = linkPag.getAttribute("href");
    if (!href) return;
    e.preventDefault();
    atualizarAreaFiltrada(href, linkPag);
  });

  // 8. Painel de acessibilidade (preferências salvas no navegador)
  var a11y = document.querySelector("[data-ev-a11y]");
  if (a11y) {
    var ESCALAS = [0.9, 1, 1.15, 1.3, 1.5];
    var PADRAO = { escala: 1, contraste: false, links: false, espaco: false, leitura: false, movimento: false };
    var CLASSES = {
      contraste: "ev-contraste",
      links: "ev-links-destacados",
      espaco: "ev-espaco-texto",
      leitura: "ev-fonte-leitura",
      movimento: "ev-sem-movimento"
    };
    var raiz = document.documentElement;
    var prefs = Object.assign({}, PADRAO);

    try {
      var salvo = JSON.parse(localStorage.getItem("ev-a11y") || "{}");
      Object.keys(PADRAO).forEach(function (k) {
        if (typeof salvo[k] === typeof PADRAO[k]) prefs[k] = salvo[k];
      });
      if (!ESCALAS[prefs.escala]) prefs.escala = 1;
    } catch (e) {}

    var toggle = a11y.querySelector(".ev-a11y-toggle");
    var painel = a11y.querySelector(".ev-a11y-painel");
    var saida = a11y.querySelector("[data-a11y-escala]");
    var btnMenos = a11y.querySelector('[data-a11y="fonte-menos"]');
    var btnMais = a11y.querySelector('[data-a11y="fonte-mais"]');

    function carregarFonteLeitura() {
      if (document.getElementById("ev-fonte-leitura-css")) return;
      var link = document.createElement("link");
      link.id = "ev-fonte-leitura-css";
      link.rel = "stylesheet";
      link.href = "https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&display=swap";
      document.head.appendChild(link);
    }

    function aplicar() {
      raiz.style.fontSize = ESCALAS[prefs.escala] === 1 ? "" : (ESCALAS[prefs.escala] * 100) + "%";
      Object.keys(CLASSES).forEach(function (k) {
        raiz.classList.toggle(CLASSES[k], !!prefs[k]);
        var b = a11y.querySelector('[data-a11y="' + k + '"]');
        if (b) b.setAttribute("aria-pressed", String(!!prefs[k]));
      });
      if (prefs.leitura) carregarFonteLeitura();
      if (saida) saida.textContent = Math.round(ESCALAS[prefs.escala] * 100) + "%";
      if (btnMenos) btnMenos.disabled = prefs.escala === 0;
      if (btnMais) btnMais.disabled = prefs.escala === ESCALAS.length - 1;
    }

    function salvar() {
      try { localStorage.setItem("ev-a11y", JSON.stringify(prefs)); } catch (e) {}
    }

    function abrirPainel(abrir) {
      painel.hidden = !abrir;
      toggle.setAttribute("aria-expanded", String(abrir));
    }

    toggle.addEventListener("click", function () { abrirPainel(painel.hidden); });

    a11y.addEventListener("click", function (e) {
      var b = e.target.closest("[data-a11y]");
      if (!b) return;
      var acao = b.getAttribute("data-a11y");
      if (acao === "fonte-menos") prefs.escala = Math.max(0, prefs.escala - 1);
      else if (acao === "fonte-mais") prefs.escala = Math.min(ESCALAS.length - 1, prefs.escala + 1);
      else if (acao === "restaurar") prefs = Object.assign({}, PADRAO);
      else if (acao in CLASSES) prefs[acao] = !prefs[acao];
      aplicar();
      salvar();
    });

    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && !painel.hidden) {
        abrirPainel(false);
        toggle.focus();
      }
    });

    document.addEventListener("click", function (e) {
      if (!painel.hidden && !a11y.contains(e.target)) abrirPainel(false);
    });

    aplicar();
  }
})();