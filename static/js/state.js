export const state = {
  user: null,
  data: { clientes: [], profissionais: [], servicos: [], componentes: [] },
  projects: [],
  notes: [],
  suggestion: null,
  view: "dashboard",
  search: "",
};

export function serviceName(id) {
  return state.data.servicos.find((item) => item.id_servico === Number(id))?.nome || "Serviço";
}

export function componentName(id) {
  return state.data.componentes.find((item) => item.id_componente === Number(id))?.nome || "";
}
