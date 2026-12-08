import {
  enfileirarManejoOffline,
  listarFilaOffline,
  obterCacheLotes,
  removerItensFila,
  salvarCacheLotes
} from "./db.js";

const state = {
  lotes: [],
  fila: [],
  altoContraste: localStorage.getItem("piscicultura_alto_contraste") === "true",
  escalaFonte: Number(localStorage.getItem("piscicultura_escala_fonte") || "1")
};

const el = {
  conexaoBadge: document.getElementById("conexao-badge"),
  filaBadge: document.getElementById("fila-badge"),
  btnContraste: document.getElementById("btn-contraste"),
  btnFonteMenos: document.getElementById("btn-fonte-menos"),
  btnFonteMais: document.getElementById("btn-fonte-mais"),
  tabs: Array.from(document.querySelectorAll(".nav-btn")),
  panels: {
    menu: document.getElementById("painel-menu"),
    manejo: document.getElementById("painel-manejo"),
    resumo: document.getElementById("painel-resumo")
  },
  resumoMenu: document.getElementById("resumo-menu"),
  loteSelect: document.getElementById("lote_id"),
  form: document.getElementById("form-manejo"),
  feedback: document.getElementById("form-feedback"),
  listaResumo: document.getElementById("lista-resumo"),
  btnSincronizar: document.getElementById("btn-sincronizar"),
  btnIrManejo: document.getElementById("btn-ir-manejo")
};

function aplicarAcessibilidade() {
  const escalaSegura = Math.min(1.3, Math.max(0.9, Number(state.escalaFonte.toFixed(2))));
  state.escalaFonte = escalaSegura;

  document.body.classList.toggle("alto-contraste", state.altoContraste);
  document.documentElement.style.setProperty("--font-scale", String(escalaSegura));

  el.btnContraste.setAttribute("aria-pressed", String(state.altoContraste));
  el.btnContraste.textContent = state.altoContraste
    ? "🌗 Alto contraste: Ligado"
    : "🌗 Alto contraste: Desligado";

  localStorage.setItem("piscicultura_alto_contraste", String(state.altoContraste));
  localStorage.setItem("piscicultura_escala_fonte", String(escalaSegura));
}

function calcularAlertaLocal(lote) {
  const disponivel = Number((lote.saldo_vivo_estimado_kg - lote.encomendas_comprometidas_kg).toFixed(2));
  if (lote.encomendas_comprometidas_kg > lote.saldo_vivo_estimado_kg) {
    const excesso = Number((lote.encomendas_comprometidas_kg - lote.saldo_vivo_estimado_kg).toFixed(2));
    return {
      nivel: "EXCEDIDO",
      icone: "⚠️",
      titulo: "ALERTA: Encomenda acima da disponibilidade",
      mensagem: `Encomendas (${lote.encomendas_comprometidas_kg.toFixed(2)} kg) superam o saldo vivo (${lote.saldo_vivo_estimado_kg.toFixed(2)} kg) em ${excesso.toFixed(2)} kg (saldo líquido: ${disponivel.toFixed(2)} kg).`
    };
  }
  return {
    nivel: "OK",
    icone: "✅",
    titulo: "Disponibilidade dentro do limite",
    mensagem: `Saldo líquido disponível de ${disponivel.toFixed(2)} kg.`
  };
}

function atualizarBadges() {
  const online = navigator.onLine;
  el.conexaoBadge.textContent = online ? "🟢 Online" : "🔴 Offline";
  el.conexaoBadge.className = `badge ${online ? "badge-online" : "badge-offline"}`;

  el.filaBadge.textContent = `⏳ Fila: ${state.fila.length}`;
}

function selecionarAba(alvo) {
  el.tabs.forEach((btn) => {
    const ativa = btn.dataset.tab === alvo;
    btn.setAttribute("aria-selected", String(ativa));
  });
  Object.entries(el.panels).forEach(([nome, painel]) => {
    painel.classList.toggle("hidden", nome !== alvo);
  });
}

function renderizarLotes() {
  el.loteSelect.innerHTML = state.lotes
    .map(
      (l) =>
        `<option value="${l.id}">${l.codigo} — ${l.especie} (Saldo: ${Number(l.saldo_vivo_estimado_kg).toFixed(1)} kg)</option>`
    )
    .join("");

  const totalSaldo = state.lotes.reduce((acc, l) => acc + Number(l.saldo_vivo_estimado_kg || 0), 0);
  el.resumoMenu.innerHTML = `<p><strong>Operador:</strong> José Carlos | <strong>Unidade:</strong> Itapeva - MG | <strong>Lotes ativos:</strong> ${state.lotes.length} | <strong>Saldo vivo total:</strong> ${totalSaldo.toFixed(2)} kg</p>`;

  el.listaResumo.innerHTML = state.lotes
    .map((l) => {
      const alerta = l.alerta || calcularAlertaLocal(l);
      const disp = Number((l.saldo_vivo_estimado_kg - l.encomendas_comprometidas_kg).toFixed(2));
      const classeAlerta =
        alerta.nivel === "EXCEDIDO"
          ? "alerta-excedido"
          : alerta.nivel === "ATENCAO"
          ? "alerta-atencao"
          : "alerta-ok";

      return `
        <article class="lote-item">
          <h3>${l.codigo} (${l.especie}) — ${l.unidade}</h3>
          <p><strong>Saldo vivo estimado:</strong> ${Number(l.saldo_vivo_estimado_kg).toFixed(2)} kg | <strong>Encomendas:</strong> ${Number(l.encomendas_comprometidas_kg).toFixed(2)} kg | <strong>Disponibilidade:</strong> ${disp.toFixed(2)} kg</p>
          <p><strong>Ração acumulada:</strong> ${Number(l.racao_acumulada_kg).toFixed(2)} kg | <strong>Custo estimado:</strong> R$ ${Number(l.custo_estimado_brl).toFixed(2)}</p>
          <div class="alerta ${classeAlerta}" role="status">
            <strong>${alerta.icone} ${alerta.titulo}:</strong> ${alerta.mensagem}
          </div>
        </article>
      `;
    })
    .join("");
}

function mostrarFeedback(tipo, mensagem) {
  el.feedback.className = tipo === "erro" ? "feedback-erro" : "feedback-ok";
  el.feedback.textContent = mensagem;
  el.feedback.classList.remove("hidden");
}

async function carregarLotes() {
  state.fila = await listarFilaOffline();
  atualizarBadges();

  if (navigator.onLine) {
    try {
      const resp = await fetch("/api/lotes");
      if (resp.ok) {
        state.lotes = await resp.json();
        await salvarCacheLotes(state.lotes);
        renderizarLotes();
        return;
      }
    } catch {
      // Fallback para cache local em IndexedDB
    }
  }

  state.lotes = await obterCacheLotes();
  renderizarLotes();
}

async function sincronizarFila() {
  state.fila = await listarFilaOffline();
  atualizarBadges();
  if (!navigator.onLine || state.fila.length === 0) return;

  try {
    const resp = await fetch("/api/sync/manejos", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ itens: state.fila })
    });
    if (resp.ok) {
      const data = await resp.json();
      const uuids = (data.sincronizados || []).map((i) => i.cliente_uuid).filter(Boolean);
      await removerItensFila(uuids);
      await carregarLotes();
    }
  } catch {
    // Mantém itens na fila local até próxima tentativa
  }
}

el.btnContraste.addEventListener("click", () => {
  state.altoContraste = !state.altoContraste;
  aplicarAcessibilidade();
});

el.btnFonteMais.addEventListener("click", () => {
  state.escalaFonte += 0.1;
  aplicarAcessibilidade();
});

el.btnFonteMenos.addEventListener("click", () => {
  state.escalaFonte -= 0.1;
  aplicarAcessibilidade();
});

el.tabs.forEach((btn) => btn.addEventListener("click", () => selecionarAba(btn.dataset.tab)));
el.btnIrManejo.addEventListener("click", () => selecionarAba("manejo"));
el.btnSincronizar.addEventListener("click", sincronizarFila);

window.addEventListener("online", async () => {
  atualizarBadges();
  await sincronizarFila();
});
window.addEventListener("offline", atualizarBadges);

el.form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {
    cliente_uuid: crypto.randomUUID ? crypto.randomUUID() : `local-${Date.now()}`,
    lote_id: Number(document.getElementById("lote_id").value),
    operador: document.getElementById("operador").value,
    racao_fornecida_kg: Number(document.getElementById("racao_fornecida_kg").value),
    encomenda_kg: Number(document.getElementById("encomenda_kg").value),
    custo_operacional_brl: Number(document.getElementById("custo_operacional_brl").value),
    observacao: document.getElementById("observacao").value
  };

  if (!payload.operador.trim()) {
    mostrarFeedback(
      "erro",
      "Problema: nome do operador vazio. Como corrigir: preencha o campo Operador antes de salvar."
    );
    return;
  }

  if (navigator.onLine) {
    try {
      const resp = await fetch("/api/manejos", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const data = await resp.json();
      if (!resp.ok) {
        mostrarFeedback("erro", data.detail || "Problema ao salvar registro. Como corrigir: revise os campos.");
        return;
      }
      mostrarFeedback("ok", "Registro salvo e sincronizado com sucesso.");
      el.form.reset();
      await carregarLotes();
      return;
    } catch {
      // Cai para fila offline em IndexedDB
    }
  }

  await enfileirarManejoOffline(payload);
  const loteAlvo = state.lotes.find((l) => l.id === payload.lote_id);
  if (loteAlvo) {
    loteAlvo.racao_acumulada_kg = Number((loteAlvo.racao_acumulada_kg + payload.racao_fornecida_kg).toFixed(2));
    loteAlvo.encomendas_comprometidas_kg = Number((loteAlvo.encomendas_comprometidas_kg + payload.encomenda_kg).toFixed(2));
    loteAlvo.custo_estimado_brl = Number((loteAlvo.custo_estimado_brl + payload.custo_operacional_brl).toFixed(2));
    await salvarCacheLotes(state.lotes);
    renderizarLotes();
  }
  state.fila = await listarFilaOffline();
  atualizarBadges();
  mostrarFeedback(
    "ok",
    "Sem conexão no momento: registro salvo na fila local (IndexedDB) para sincronização automática assim que a rede voltar."
  );
  el.form.reset();
});

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

aplicarAcessibilidade();
carregarLotes();
