import { state } from "../state.js";
import { $, emptyState, escapeHTML, statusClass } from "../ui.js";

export function renderClients() {
  const cards = state.data.clientes.map((client) => {
    const projects = state.projects.filter((project) => project.id_cliente === client.id_cliente);
    const open = projects.filter((project) => project.status !== "Concluída").length;
    return `<article class="client-card"><div class="panel-heading"><div><h3>${escapeHTML(client.nome)}</h3><span class="muted">${client.telefone ? `Telefone: ${escapeHTML(client.telefone)}` : "Sem telefone cadastrado"}</span></div><span class="badge">${projects.length} projeto(s)</span></div>
      <p class="muted">${open} em aberto</p><div class="client-projects">${projects.length ? projects.map((project) =>
        `<div class="client-project"><span>#${project.id_projeto} · ${escapeHTML(project.servico)}</span><span class="badge ${statusClass(project.status)}">${escapeHTML(project.status)}</span></div>`).join("") : '<span class="muted">Nenhum projeto cadastrado.</span>'}</div></article>`;
  });
  $("#client-list").innerHTML = cards.join("") || emptyState("Nenhum cliente cadastrado", "Cadastre o primeiro cliente para começar.");
}
