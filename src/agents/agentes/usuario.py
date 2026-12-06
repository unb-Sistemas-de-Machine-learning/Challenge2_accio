from uuid import UUID

from langchain_core.runnables import RunnableConfig

CONTA_INICIAL = UUID("00000000-0000-0000-0000-000000000001")  # migração 003 da API
PERFIS = ("pratico", "nutricao")
PERFIL_PADRAO = "pratico"


class UsuarioAusente(RuntimeError):
    pass


def usuario_da_execucao(config: RunnableConfig | None) -> UUID:
    """Dono da despensa nesta execução, vindo de `configurable` (nunca do modelo)."""
    usuario_id = ((config or {}).get("configurable") or {}).get("usuario_id")
    if usuario_id is None:
        raise UsuarioAusente("a execução precisa de configurable['usuario_id']")
    return UUID(str(usuario_id))


def perfil_da_execucao(config: RunnableConfig | None) -> str:
    perfil = ((config or {}).get("configurable") or {}).get("perfil") or PERFIL_PADRAO
    if perfil not in PERFIS:
        raise ValueError(f"perfil desconhecido: {perfil}")
    return perfil
