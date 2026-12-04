import { api } from "../api.js";
import { state } from "../state.js";
import { $, emptyState, escapeHTML, toast } from "../ui.js";

export async function renderBrain() {
  try {
    const graph = await api("/api/grafo");
    const width = Math.max(600, graph.colunas.length * 140);
    const maxRows = Math.max(...graph.colunas.map((column) => column[1].length), 1);
    const height = Math.max(300, maxRows * 45 + 60);
    const positions = new Map();
    graph.colunas.forEach((column, columnIndex) => {
      const step = (height - 65) / Math.max(column[1].length, 1);
      column[1].forEach((node, index) => {
        positions.set(node.k, { x: 70 + columnIndex * 130, y: 45 + index * step + step / 2, name: node.n });
      });
    });
    let markup = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Grafo dos relacionamentos do AutoTech">`;
    graph.arestas.forEach(([start, end]) => {
      const a = positions.get(start);
      const b = positions.get(end);
      if (a && b) markup += `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="var(--border)" stroke-width="1.5"/>`;
    });
    graph.colunas.forEach((column, columnIndex) => {
      markup += `<text x="${70 + columnIndex * 130}" y="18" text-anchor="middle" fill="var(--muted)" font-size="12">${escapeHTML(column[0])}</text>`;
      column[1].forEach((node) => {
        const point = positions.get(node.k);
        markup += `<circle cx="${point.x}" cy="${point.y}" r="6" fill="var(--fedora-blue)"/><text x="${point.x}" y="${point.y + 19}" text-anchor="middle" fill="var(--text)" font-size="10">${escapeHTML(node.n.slice(0, 17))}</text>`;
      });
    });
    $("#knowledge-graph").innerHTML = `${markup}</svg>`;
    state.notes = await api("/api/notas");
    renderNotes();
  } catch (error) {
    $("#knowledge-graph").innerHTML = emptyState(error.message);
  }
}

export function renderNotes() {
  $("#note-list").innerHTML = state.notes.length ? state.notes.slice().reverse().map((note) =>
    `<article class="note-card"><strong>${escapeHTML(note.titulo)}</strong><p>${escapeHTML(note.texto)}</p><p class="muted">${escapeHTML(note.autor || "")} · ${escapeHTML(note.data_criacao || "")}</p></article>`).join("") : emptyState("Nenhuma nota cadastrada", "Adicione notas para relacionar conhecimento.");
}

export async function askBrain(question) {
  const result = await api("/api/perguntar", "POST", { pergunta: question });
  $("#answer").textContent = result.resposta || `A IA externa está indisponível. Contexto encontrado: ${result.contexto.join(" · ")}`;
}

export async function saveNote(title, content) {
  await api("/api/notas", "POST", { titulo: title, texto: content });
  state.notes = await api("/api/notas");
  renderNotes();
  toast("Nota salva.");
}
