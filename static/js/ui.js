export const $ = (selector, root = document) => root.querySelector(selector);
export const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

export function escapeHTML(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}

export function money(value) {
  return new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(value || 0);
}

export function statusClass(status) {
  return { Aberta: "open", "Em andamento": "progress", "Concluída": "done" }[status] || "";
}

export function toast(message, type = "success") {
  const region = $("#toast-region");
  const element = document.createElement("div");
  element.className = `toast ${type}`;
  element.textContent = message;
  region.append(element);
  window.setTimeout(() => element.remove(), 4200);
}

export function emptyState(message, hint = "") {
  return `<div class="empty-state"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M8 9h8M8 13h5"/></svg><p>${escapeHTML(message)}</p>${hint ? `<span>${escapeHTML(hint)}</span>` : ""}</div>`;
}

export function navigate(view) {
  document.querySelectorAll(".view-section").forEach((section) => {
    section.hidden = section.id !== `view-${view}`;
  });
  document.querySelectorAll("[data-view]").forEach((button) => {
    button.classList.toggle("active", button.dataset.view === view);
  });
  const labels = {
    dashboard: "Painel",
    projects: "Projetos",
    clients: "Clientes",
    materials: "Materiais",
    brain: "Cérebro",
  };
  $("#page-title").textContent = labels[view];
  $("#breadcrumb").textContent = labels[view].toLocaleUpperCase("pt-BR");
}
