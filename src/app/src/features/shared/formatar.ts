export function textoDePorcoes(porcoes: number): string {
  return porcoes === 1 ? "1 porção" : `${porcoes} porções`;
}

function mesmoDia(a: Date, b: Date): boolean {
  return (
    a.getFullYear() === b.getFullYear() &&
    a.getMonth() === b.getMonth() &&
    a.getDate() === b.getDate()
  );
}

export function textoDeQuando(data: Date, agora: Date = new Date()): string | null {
  if (Number.isNaN(data.getTime())) return null;
  const hora = data.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
  const ontem = new Date(agora);
  ontem.setDate(agora.getDate() - 1);

  if (mesmoDia(data, agora)) return `hoje às ${hora}`;
  if (mesmoDia(data, ontem)) return `ontem às ${hora}`;
  const dia = data.toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    ...(data.getFullYear() === agora.getFullYear() ? {} : { year: "numeric" }),
  });
  return `${dia} às ${hora}`;
}
