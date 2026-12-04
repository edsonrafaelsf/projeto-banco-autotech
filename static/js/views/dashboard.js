import { emptyState, escapeHTML, statusClass } from "../ui.js";

const STATUSES = ["Aberta", "Em andamento", "Concluída"];

export function renderDashboard(state) {
  const counts = Object.fromEntries(STATUSES.map((status) => [
    status,
    state.projects.filter((project) => project.status === status).length,
  ]));
  const lowStock = state.data.componentes.filter((item) => item.estoque < item.estoque_minimo).length;
  document.querySelector("#kpis").innerHTML = [
    ["Em aberto", counts["Aberta"] + counts["Em andamento"]],
    ["Em andamento", counts["Em andamento"]],
    ["Concluídos", counts["Concluída"]],
    ["Estoque baixo", lowStock],
  ].map(([label, value]) => `<article class="kpi-card"><span class="kpi-label">${label}</span><strong class="kpi-value">${value}</strong><span class="muted">Atualizado agora</span></article>`).join("");

  const max = Math.max(...STATUSES.map((status) => counts[status]), 1);
  const bars = STATUSES.map((status, index) => {
    const y = 31 + index * 42;
    const width = Math.round(counts[status] / max * 250);
    return `<text x="0" y="${y + 13}" fill="var(--text)" font-size="13">${escapeHTML(status)}</text>
      <rect x="118" y="${y}" width="250" height="19" rx="8" fill="var(--surface-alt)"/>
      <rect x="118" y="${y}" width="${width}" height="19" rx="8" fill="var(--fedora-blue)"/>
      <text x="382" y="${y + 14}" fill="var(--text)" font-size="13" font-weight="700">${counts[status]}</text>`;
  }).join("");
  document.querySelector("#status-chart").innerHTML = `<svg viewBox="0 0 410 150" role="img" aria-label="Projetos por status"><title>Projetos por status</title>${bars}</svg>`;

  const updates = state.projects.flatMap((project) => project.historico.map((event) => ({
    ...event,
    projectId: project.id_projeto,
    description: project.descricao,
  }))).sort((a, b) => b.data_hora.localeCompare(a.data_hora)).slice(0, 7);
  document.querySelector("#timeline").innerHTML = updates.length ? updates.map((event) => `
    <div class="timeline-item"><p><span class="badge ${statusClass(event.status)}">${escapeHTML(event.status)}</span> Projeto #${event.projectId}</p>
    <p>${escapeHTML(event.description)}</p><time>${escapeHTML(event.data_hora.slice(0, 16))} · ${escapeHTML(event.autor || "Sistema")}</time></div>`).join("") : emptyState("Sem atividades recentes", "Os projetos e suas atualizações aparecerão aqui.");
}
