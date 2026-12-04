import { state } from "../state.js";
import { $, emptyState, escapeHTML, money, statusClass } from "../ui.js";

const priorityOrder = { Alta: 0, Média: 1, Baixa: 2 };

function populateFilter(selector, items, idKey) {
  const select = $(selector);
  const selected = select.value;
  select.innerHTML = `<option value="">Todos</option>${items.map((item) =>
    `<option value="${item[idKey]}">${escapeHTML(item.nome)}</option>`).join("")}`;
  select.value = selected;
}

export function populateProjectControls() {
  populateFilter("#filter-client", state.data.clientes, "id_cliente");
  populateFilter("#filter-professional", state.data.profissionais, "id_profissional");
  $("#project-client").innerHTML = state.data.clientes.map((item) =>
    `<option value="${item.id_cliente}">${escapeHTML(item.nome)}</option>`).join("");
  $("#project-professional").innerHTML = state.data.profissionais.map((item) =>
    `<option value="${item.id_profissional}">${escapeHTML(item.nome)}</option>`).join("");
  $("#project-service").innerHTML = state.data.servicos.map((item) =>
    `<option value="${item.id_servico}">${escapeHTML(item.nome)}</option>`).join("");
  $("#project-components").innerHTML = state.data.componentes.map((item) => `
    <label class="check-option"><input type="checkbox" value="${item.id_componente}">
    <span>${escapeHTML(item.nome)} · ${item.estoque} disponíveis</span></label>`).join("");
}

export function renderProjects() {
  const status = $("#filter-status").value;
  const client = $("#filter-client").value;
  const professional = $("#filter-professional").value;
  const search = state.search.trim().toLocaleLowerCase("pt-BR");
  const projects = state.projects.filter((project) => (
    (!status || project.status === status) &&
    (!client || project.id_cliente === Number(client)) &&
    (!professional || project.id_profissional === Number(professional)) &&
    (!search || `${project.descricao} ${project.cliente} ${project.servico} ${project.profissional}`.toLocaleLowerCase("pt-BR").includes(search))
  ));
  if ($("#sort-projects").value === "priority") {
    projects.sort((a, b) => priorityOrder[a.prioridade] - priorityOrder[b.prioridade]);
  } else {
    projects.sort((a, b) => b.id_projeto - a.id_projeto);
  }
  if (!projects.length) {
    $("#project-list").innerHTML = emptyState("Nenhum projeto encontrado", "Ajuste os filtros ou crie um novo projeto.");
    return;
  }
  $("#project-list").innerHTML = `<table><thead><tr><th>Projeto</th><th>Cliente</th><th>Responsável</th><th>Status</th><th>Prioridade</th><th>Custo</th></tr></thead><tbody>${projects.map((project) => `
    <tr><td><button class="table-action" type="button" data-project-id="${project.id_projeto}">#${project.id_projeto} · ${escapeHTML(project.descricao)}</button></td>
    <td>${escapeHTML(project.cliente)}</td><td>${escapeHTML(project.profissional)}</td>
    <td><span class="badge ${statusClass(project.status)}">${escapeHTML(project.status)}</span></td>
    <td>${escapeHTML(project.prioridade)}</td><td>${money(project.custo_estimado)}</td></tr>`).join("")}</tbody></table>`;
}

export function openProject(projectId) {
  const project = state.projects.find((item) => item.id_projeto === Number(projectId));
  if (!project) return;
  const deadline = project.prazo ? new Date(`${project.prazo}T00:00:00`) : null;
  const late = deadline && deadline < new Date() && project.status !== "Concluída";
  $("#project-detail").innerHTML = `
    <p class="eyebrow">PROJETO #${project.id_projeto}</p><h2>${escapeHTML(project.servico)}</h2>
    <p class="muted">${escapeHTML(project.descricao)}</p>
    <span class="badge ${statusClass(project.status)}">${escapeHTML(project.status)}</span>
    <div class="detail-list">
      <div class="detail-block"><strong>Cliente</strong><p>${escapeHTML(project.cliente)}</p><strong>Profissional</strong><p>${escapeHTML(project.profissional)}</p></div>
      <div class="detail-block"><strong>Prazo</strong><p>${deadline ? `${escapeHTML(project.prazo)}${late ? ' · <span class="badge low-stock">Atrasado</span>' : ""}` : "Não definido"}</p><strong>Custo estimado</strong><p>${money(project.custo_estimado)}</p></div>
      <div class="detail-block"><strong>Materiais</strong><p>${project.componentes.length ? project.componentes.map((item) => `${item.quantidade} × ${escapeHTML(item.nome)}`).join("<br>") : "Nenhum material associado."}</p></div>
      <div class="detail-block"><strong>Linha do tempo</strong><div class="timeline">${project.historico.map((event) =>
        `<div class="timeline-item"><p><span class="badge ${statusClass(event.status)}">${escapeHTML(event.status)}</span></p><time>${escapeHTML(event.data_hora.slice(0, 16))} · ${escapeHTML(event.autor || "Sistema")}</time></div>`).join("")}</div></div>
    </div>
    ${project.status !== "Concluída" && ["Admin", "Profissional"].includes(state.user.perfil) ? `<button id="advance-project" class="button primary full" type="button" data-project-id="${project.id_projeto}">Avançar status</button>` : ""}`;
  $("#project-drawer").hidden = false;
  $("#project-drawer").removeAttribute("inert");
  $("#project-drawer").classList.add("open");
  $("#project-drawer").setAttribute("aria-hidden", "false");
  $("#drawer-close").focus();
}

export function closeProject() {
  $("#project-drawer").classList.remove("open");
  $("#project-drawer").setAttribute("aria-hidden", "true");
  $("#project-drawer").hidden = true;
  $("#project-drawer").setAttribute("inert", "");
}

