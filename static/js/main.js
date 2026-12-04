import { api } from "./api.js";
import { state, serviceName, componentName } from "./state.js";
import {
  $, $$, navigate, toast,
} from "./ui.js";
import { renderDashboard } from "./views/dashboard.js";
import { closeProject, openProject, populateProjectControls, renderProjects } from "./views/projects.js";
import { renderClients } from "./views/clients.js";
import { replenish, renderMaterials } from "./views/materials.js";
import { askBrain, renderBrain, saveNote } from "./views/cerebro.js";

const themeKey = "autotech-theme";
const root = document.documentElement;
const storedTheme = localStorage.getItem(themeKey);
if (storedTheme === "light" || storedTheme === "dark") root.dataset.theme = storedTheme;

function switchTheme() {
  const active = root.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  const next = active === "dark" ? "light" : "dark";
  root.dataset.theme = next;
  localStorage.setItem(themeKey, next);
}

function setNavigation() {
  const permitted = {
    materials: state.user.perfil !== "Cliente",
    brain: state.user.perfil !== "Cliente",
  };
  $$("#primary-nav [data-view]").forEach((button) => {
    button.hidden = permitted[button.dataset.view] === false;
  });
  const mobile = $(".mobile-nav");
  mobile.replaceChildren();
  $$("#primary-nav [data-view]").filter((button) => !button.hidden).forEach((source) => {
    const button = document.createElement("button");
    button.className = "nav-item";
    button.type = "button";
    button.dataset.view = source.dataset.view;
    button.innerHTML = source.innerHTML;
    mobile.append(button);
  });
  $("#new-client-panel").hidden = state.user.perfil !== "Admin";
  const canCreateProject = state.user.perfil === "Admin" || state.user.perfil === "Cliente";
  $("#new-project-panel").hidden = !canCreateProject || (state.user.perfil === "Cliente" && !state.user.id_cliente);
  $("#user-name").textContent = state.user.nome;
  $("#user-role").textContent = state.user.perfil;
  $("#user-initial").textContent = state.user.nome.trim().charAt(0).toLocaleUpperCase("pt-BR");
  $("#welcome-text").textContent = `Olá, ${state.user.nome}. Aqui está o resumo da operação.`;
  if (state.user.perfil === "Cliente" && !state.user.id_cliente) {
    toast("Seu usuário ainda precisa ser associado a um cadastro de cliente pelo Admin.", "error");
  }
}

function renderWorkspace() {
  renderDashboard(state);
  populateProjectControls();
  renderProjects();
  renderClients();
  renderMaterials();
}

async function reloadData() {
  [state.data, state.projects] = await Promise.all([
    api("/api/dados"),
    api("/api/projetos"),
  ]);
  renderWorkspace();
  if (state.user.perfil !== "Cliente") await renderBrain();
}

async function enterApplication(user) {
  state.user = user;
  $("#gate").hidden = true;
  $("#application").hidden = false;
  setNavigation();
  await reloadData();
  navigate("dashboard");
}

async function refreshSession() {
  try {
    const user = await api("/api/eu");
    if (user.logado) {
      await enterApplication(user);
    } else {
      $("#application").hidden = true;
      $("#gate").hidden = false;
    }
  } catch (error) {
    $("#gate").hidden = false;
    toast(error.message, "error");
  }
}

function setAuthMode(mode) {
  const registering = mode === "register";
  $("#register-fields").hidden = !registering;
  $("#auth-name").required = registering;
  $("#auth-password").autocomplete = registering ? "new-password" : "current-password";
  $("#auth-submit").textContent = registering ? "Criar conta" : "Entrar";
  $("#login-tab").classList.toggle("active", !registering);
  $("#register-tab").classList.toggle("active", registering);
  $("#login-tab").setAttribute("aria-selected", String(!registering));
  $("#register-tab").setAttribute("aria-selected", String(registering));
  $("#auth-message").textContent = "";
}

async function submitAuth(event) {
  event.preventDefault();
  const registering = !$("#register-fields").hidden;
  const payload = {
    email: $("#auth-email").value.trim(),
    senha: $("#auth-password").value,
  };
  if (registering) {
    payload.nome = $("#auth-name").value.trim();
    payload.perfil = $("#auth-profile").value;
  }
  try {
    await api(registering ? "/api/cadastro" : "/api/login", "POST", payload);
    await enterApplication(await api("/api/eu"));
    $("#auth-form").reset();
    setAuthMode("login");
  } catch (error) {
    $("#auth-message").textContent = error.message;
  }
}

async function createClient(event) {
  event.preventDefault();
  try {
    await api("/api/clientes", "POST", {
      nome: $("#client-name").value.trim(),
      telefone: $("#client-phone").value.trim(),
    });
    $("#client-form").reset();
    await reloadData();
    toast("Cliente cadastrado.");
  } catch (error) {
    toast(error.message, "error");
  }
}

function selectedComponents() {
  return $$("#project-components input:checked").map((input) => Number(input.value));
}

async function analyzeProject() {
  const description = $("#project-description").value.trim();
  if (!description) {
    $("#project-description").focus();
    toast("Descreva o pedido antes de analisar.", "error");
    return;
  }
  $("#analysis-result").textContent = "Analisando pedido...";
  try {
    state.suggestion = await api("/api/analisar", "POST", { texto: description });
    $("#project-service").value = String(state.suggestion.servico);
    $("#project-priority").value = state.suggestion.prioridade;
    $$("#project-components input").forEach((input) => {
      input.checked = state.suggestion.componentes.includes(Number(input.value));
    });
    const materials = state.suggestion.componentes.map(componentName).filter(Boolean).join(", ");
    $("#analysis-result").textContent = `${state.suggestion.origem === "IA" ? "Análise por IA" : "Sugestão automática"}: ${serviceName(state.suggestion.servico)} · ${state.suggestion.prioridade} · materiais: ${materials || "nenhum"}.`;
  } catch (error) {
    $("#analysis-result").textContent = error.message;
  }
}

async function createProject(event) {
  event.preventDefault();
  const payload = {
    descricao: $("#project-description").value.trim(),
    prioridade: $("#project-priority").value,
    prazo: $("#project-deadline").value || null,
    id_cliente: Number($("#project-client").value),
    id_profissional: Number($("#project-professional").value),
    id_servico: Number($("#project-service").value),
    componentes: selectedComponents(),
  };
  try {
    await api("/api/projetos", "POST", payload);
    $("#project-form").reset();
    $("#analysis-result").textContent = "";
    state.suggestion = null;
    await reloadData();
    toast("Projeto criado.");
    navigate("projects");
  } catch (error) {
    toast(error.message, "error");
  }
}

async function questionBrain(event) {
  event.preventDefault();
  $("#answer").textContent = "Consultando...";
  try {
    await askBrain($("#question").value.trim());
  } catch (error) {
    $("#answer").textContent = error.message;
  }
}

async function createNote(event) {
  event.preventDefault();
  try {
    await saveNote($("#note-title").value.trim(), $("#note-content").value.trim());
    $("#note-form").reset();
    await renderBrain();
  } catch (error) {
    toast(error.message, "error");
  }
}

document.addEventListener("click", async (event) => {
  const navigationButton = event.target.closest("[data-view]");
  if (navigationButton) {
    if (navigationButton.matches("a")) event.preventDefault();
    state.view = navigationButton.dataset.view;
    navigate(state.view);
  }
  const projectButton = event.target.closest("[data-project-id]");
  if (projectButton && projectButton.id !== "advance-project") {
    openProject(projectButton.dataset.projectId);
  }
  if (event.target.closest("#advance-project")) {
    const projectId = $("#advance-project").dataset.projectId;
    try {
      await api(`/api/projetos/${projectId}/avancar`, "POST", {});
      closeProject();
      await reloadData();
      toast("Status do projeto atualizado.");
    } catch (error) {
      toast(error.message, "error");
    }
  }
  const replenishButton = event.target.closest("[data-replenish]");
  if (replenishButton) await replenish(replenishButton.dataset.replenish);
});

document.addEventListener("autotech:refresh", () => {
  reloadData().catch((error) => toast(error.message, "error"));
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeProject();
});
$("#drawer-close").addEventListener("click", closeProject);
$("#login-tab").addEventListener("click", () => setAuthMode("login"));
$("#register-tab").addEventListener("click", () => setAuthMode("register"));
$("#auth-form").addEventListener("submit", submitAuth);
$("#client-form").addEventListener("submit", createClient);
$("#project-form").addEventListener("submit", createProject);
$("#analyze-project").addEventListener("click", analyzeProject);
$("#question-form").addEventListener("submit", questionBrain);
$("#note-form").addEventListener("submit", createNote);
$("#filter-status").addEventListener("change", renderProjects);
$("#filter-client").addEventListener("change", renderProjects);
$("#filter-professional").addEventListener("change", renderProjects);
$("#sort-projects").addEventListener("change", renderProjects);
$("#global-search").addEventListener("input", (event) => {
  state.search = event.target.value;
  renderProjects();
});
$("#theme-toggle").addEventListener("click", switchTheme);
$("#theme-toggle-mobile").addEventListener("click", switchTheme);
$("#logout").addEventListener("click", async () => {
  try {
    await api("/api/logout", "POST", {});
    state.user = null;
    $("#application").hidden = true;
    $("#gate").hidden = false;
    setAuthMode("login");
  } catch (error) {
    toast(error.message, "error");
  }
});

setAuthMode("login");
refreshSession();
