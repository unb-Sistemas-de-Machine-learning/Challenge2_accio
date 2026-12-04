import NotasAcoes from "../features/notas/components/NotasAcoes";
import { useEnvioNota } from "../features/notas/hooks/useEnvioNota";

export default function NotasPage() {
  const notas = useEnvioNota();

  return (
    <NotasAcoes
      resultado={notas.resultado}
      enviando={notas.enviando}
      onAnexarFoto={() => void notas.escolherFoto("galeria")}
      onTirarFoto={() => void notas.escolherFoto("camera")}
    />
  );
}
