import { api } from "../api.js";
import { state } from "../state.js";
import { $, emptyState, escapeHTML, toast } from "../ui.js";

export function renderMaterials() {
  const components = state.data.componentes;
  if (!components.length) {
    $("#materials-list").innerHTML = emptyState("Nenhum material cadastrado", "Os componentes de estoque aparecerão aqui.");
    return;
  }
  $("#materials-list").innerHTML = `<table><thead><tr><th>Material</th><th>Disponível</th><th>Estoque mínimo</th><th>Preço</th><th>Situação</th><th>Ação</th></tr></thead><tbody>${components.map((item) => {
    const low = item.estoque < item.estoque_minimo;
    const price = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(item.preco);
    return `<tr class="${low ? "stock-low-row" : ""}"><td>${escapeHTML(item.nome)}</td><td>${item.estoque}</td><td>${item.estoque_minimo}</td><td>${price}</td><td>${low ? '<span class="badge low-stock">Estoque baixo</span>' : '<span class="badge">Normal</span>'}</td><td><div class="stock-action"><label class="sr-only" for="replenish-${item.id_componente}">Quantidade para ${escapeHTML(item.nome)}</label><input id="replenish-${item.id_componente}" type="number" min="1" step="1" value="1"><button class="button secondary small" type="button" data-replenish="${item.id_componente}">Repor</button></div></td></tr>`;
  }).join("")}</tbody></table>`;
}

export async function replenish(componentId) {
  const input = $(`#replenish-${componentId}`);
  const quantity = Number(input.value);
  if (!Number.isInteger(quantity) || quantity <= 0) {
    toast("Informe uma quantidade inteira maior que zero.", "error");
    input.focus();
    return;
  }
  try {
    await api(`/api/componentes/${componentId}/repor`, "POST", { quantidade: quantity });
    state.data = await api("/api/dados");
    renderMaterials();
    toast("Estoque atualizado.");
    document.dispatchEvent(new CustomEvent("autotech:refresh"));
  } catch (error) {
    toast(error.message, "error");
  }
}
