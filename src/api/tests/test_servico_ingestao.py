from datetime import date
from uuid import UUID

import pytest

from app.erros import ErroDeApi
from app.migracoes import aplicar_migracoes
from app.modelos import (
    ConfirmacaoDeNota,
    ItemConfirmado,
    ItemOcr,
    NotaLida,
    StatusDaNota,
)
from app.servicos import despensa, ingestao

CHAVE = "35261112345678000190650010000123410001234512"
USUARIO_TESTE = UUID("00000000-0000-0000-0000-000000000001")


@pytest.fixture
def banco(conexao):
    aplicar_migracoes(conexao)
    return conexao


def _chave_com_erros(quantidade: int) -> str:
    trocados = "".join(
        "0" if posicao < quantidade and digito != "0" else digito
        for posicao, digito in enumerate(CHAVE)
    )
    assert sum(a != b for a, b in zip(CHAVE, trocados)) == quantidade
    return trocados


def _nota(chave=CHAVE, data="2026-11-20", itens=None) -> NotaLida:
    itens = itens or [
        {"descricao": "LEITE INT 1L", "quantidade": 2, "unidade": "UN"},
        {"descricao": "ARROZ 5KG", "quantidade": 1, "unidade": "PCT"},
    ]
    return NotaLida.model_validate(
        {"data": data, "itens": itens, "chave_acesso": chave}
    )


def _registrar(banco, nota=None, imagem=b"foto-1"):
    return ingestao.registrar_leitura(banco, USUARIO_TESTE, imagem, nota or _nota())


def _consultar(banco, nota_id):
    return ingestao.consultar(banco, nota_id, USUARIO_TESTE)


def _confirmar(banco, nota_id, confirmacao):
    return ingestao.confirmar(banco, nota_id, USUARIO_TESTE, confirmacao)


def _descartar(banco, nota_id):
    return ingestao.descartar(banco, nota_id, USUARIO_TESTE)


def _contar(banco, tabela: str) -> int:
    return banco.execute(f"SELECT count(*) FROM {tabela}").fetchone()[0]


def _confirmacao(rascunho, **mudancas) -> ConfirmacaoDeNota:
    itens = [
        ItemConfirmado(
            item_id=i.id,
            descricao=i.descricao,
            quantidade=i.quantidade,
            unidade=i.unidade,
        )
        for i in rascunho.itens
    ]
    return ConfirmacaoDeNota(itens=itens, **mudancas)


def test_registrar_cria_rascunho_com_os_itens_e_nada_na_despensa(banco):
    rascunho = _registrar(banco)

    assert rascunho.status == StatusDaNota.RASCUNHO
    assert rascunho.repetida is False
    assert [i.descricao for i in rascunho.itens] == ["LEITE INT 1L", "ARROZ 5KG"]
    assert [i.ordem for i in rascunho.itens] == [1, 2]
    assert despensa.listar(banco, USUARIO_TESTE) == []
    json_ocr = banco.execute("SELECT json_ocr FROM notas").fetchone()[0]
    assert json_ocr["itens"][0]["descricao"] == "LEITE INT 1L"


def test_confirmar_completa_campos_ocr_ausentes_e_remove_item_nao_selecionado(banco):
    nota = _nota(
        itens=[
            {"descricao": None, "quantidade": None, "unidade": "UN"},
            {"descricao": "LEITE INT 1L", "quantidade": 2, "unidade": "UN"},
        ]
    )
    rascunho = _registrar(banco, nota)

    assert rascunho.itens[0].descricao is None
    assert rascunho.itens[0].quantidade is None
    assert despensa.listar(banco, USUARIO_TESTE) == []

    resultado = _confirmar(
        banco,
        rascunho.nota_id,
        ConfirmacaoDeNota(
            itens=[
                ItemConfirmado(
                    item_id=rascunho.itens[0].id,
                    descricao="ARROZ",
                    quantidade=1,
                    unidade="UN",
                )
            ]
        ),
    )

    assert [item.nome for item in resultado.itens_na_despensa] == ["ARROZ"]
    assert _contar(banco, "correcoes") == 3


def test_consultar_devolve_o_rascunho_e_nota_inexistente_da_404(banco):
    criado = _registrar(banco)

    assert _consultar(banco, criado.nota_id) == criado
    with pytest.raises(ErroDeApi) as erro:
        _consultar(banco, 999)
    assert erro.value.status_http == 404


def test_mesma_imagem_e_repetida_e_nao_cria_nota_nova(banco):
    original = _registrar(banco, _nota(chave=None, data="2026-11-01"))

    repetida = _registrar(
        banco,
        _nota(
            chave=None,
            data="2026-11-02",
            itens=[{"descricao": "OUTRO", "quantidade": 1, "unidade": "UN"}],
        ),
    )

    assert repetida.repetida is True
    assert repetida.nota_repetida_id == original.nota_id
    assert repetida.itens == original.itens
    assert _contar(banco, "notas") == 1


def test_chave_exata_e_repetida_mesmo_com_outra_foto(banco):
    original = _registrar(banco, imagem=b"foto-1")

    repetida = _registrar(
        banco,
        _nota(itens=[{"descricao": "X", "quantidade": 1, "unidade": "UN"}]),
        imagem=b"foto-2",
    )

    assert repetida.nota_repetida_id == original.nota_id


def test_chave_com_ate_4_digitos_errados_e_repetida(banco):
    original = _registrar(banco, imagem=b"foto-1")
    outra = _nota(
        chave=_chave_com_erros(4),
        data="2026-11-25",
        itens=[{"descricao": "Y", "quantidade": 1, "unidade": "UN"}],
    )

    repetida = _registrar(banco, outra, imagem=b"foto-2")

    assert repetida.repetida is True
    assert repetida.nota_repetida_id == original.nota_id


def test_chave_com_5_digitos_errados_nao_e_repetida(banco):
    _registrar(banco, imagem=b"foto-1")
    outra = _nota(
        chave=_chave_com_erros(5),
        data="2026-11-25",
        itens=[{"descricao": "Y", "quantidade": 1, "unidade": "UN"}],
    )

    nova = _registrar(banco, outra, imagem=b"foto-2")

    assert nova.repetida is False
    assert _contar(banco, "notas") == 2


def test_mesma_data_e_mesmos_itens_em_outra_ordem_e_repetida(banco):
    original = _registrar(banco, _nota(chave=None), imagem=b"foto-1")
    invertida = _nota(
        chave=None,
        itens=[
            {"descricao": "arroz  5kg", "quantidade": 1, "unidade": "PCT"},
            {"descricao": "LEITE INT 1L", "quantidade": 2, "unidade": "UN"},
        ],
    )

    repetida = _registrar(banco, invertida, imagem=b"foto-2")

    assert repetida.nota_repetida_id == original.nota_id


def test_data_igual_com_itens_diferentes_nao_e_repetida(banco):
    _registrar(banco, _nota(chave=None), imagem=b"foto-1")
    outra = _nota(
        chave=None,
        itens=[{"descricao": "LEITE INT 1L", "quantidade": 3, "unidade": "UN"}],
    )

    assert _registrar(banco, outra, imagem=b"foto-2").repetida is False


def test_nota_descartada_pode_ser_enviada_de_novo(banco):
    primeira = _registrar(banco)
    _descartar(banco, primeira.nota_id)

    segunda = _registrar(banco)

    assert segunda.repetida is False
    assert segunda.nota_id != primeira.nota_id


def test_nota_confirmada_continua_contando_como_repetida(banco):
    primeira = _registrar(banco)
    _confirmar(banco, primeira.nota_id, _confirmacao(primeira))

    segunda = _registrar(banco)

    assert segunda.repetida is True
    assert segunda.status == StatusDaNota.CONFIRMADA


@pytest.mark.parametrize("quantidade", [0.0001, 1e12])
def test_quantidade_que_o_banco_nao_guarda_rejeita_a_nota(banco, quantidade):
    # O modelo já recusa essas quantidades; montar sem validar cobre a defesa do
    # serviço caso a nota chegue por outro caminho.
    item = ItemOcr.model_construct(descricao="X", quantidade=quantidade, unidade="UN")
    nota = NotaLida.model_construct(
        data=date(2026, 11, 20), itens=[item], chave_acesso=CHAVE
    )

    with pytest.raises(ErroDeApi) as erro:
        _registrar(banco, nota)

    assert erro.value.erro.codigo == "nota_ilegivel"
    assert _contar(banco, "notas") == 0


def test_confirmar_sem_mudancas_grava_na_despensa_e_nenhuma_correcao(banco):
    rascunho = _registrar(banco)

    resultado = _confirmar(banco, rascunho.nota_id, _confirmacao(rascunho))

    assert resultado.status == StatusDaNota.CONFIRMADA
    assert resultado.correcoes_registradas == 0
    assert [(i.nome, i.origem) for i in resultado.itens_na_despensa] == [
        ("LEITE INT 1L", "nota"),
        ("ARROZ 5KG", "nota"),
    ]
    assert len(despensa.listar(banco, USUARIO_TESTE)) == 2
    assert _contar(banco, "correcoes") == 0
    vinculados = banco.execute(
        "SELECT count(*) FROM itens_despensa WHERE item_nota_id IS NOT NULL"
    ).fetchone()[0]
    assert vinculados == 2


def test_confirmar_registra_cada_tipo_de_correcao(banco):
    rascunho = _registrar(banco)
    leite, arroz = rascunho.itens
    confirmacao = ConfirmacaoDeNota(
        data=date(2026, 11, 21),
        chave_acesso="1" * 44,
        itens=[
            ItemConfirmado(
                item_id=leite.id,
                descricao="LEITE INTEGRAL 1L",
                quantidade=3,
                unidade="UN",
            ),
            ItemConfirmado(descricao="PAO", quantidade=0.5, unidade="KG"),
        ],
    )

    resultado = _confirmar(banco, rascunho.nota_id, confirmacao)

    linhas = banco.execute(
        "SELECT campo, valor_ocr, valor_usuario, item_nota_id FROM correcoes ORDER BY id"
    ).fetchall()
    por_campo = {campo: (ocr, usuario, item) for campo, ocr, usuario, item in linhas}
    assert resultado.correcoes_registradas == len(linhas) == 6
    assert por_campo["descricao"][:2] == ("LEITE INT 1L", "LEITE INTEGRAL 1L")
    assert por_campo["quantidade"][:2] == ("2", "3")
    assert por_campo["adicionado"][:2] == (None, "PAO")
    assert por_campo["removido"] == ("ARROZ 5KG", None, arroz.id)
    assert por_campo["data"] == ("2026-11-20", "2026-11-21", None)
    assert por_campo["chave_acesso"] == (CHAVE, "1" * 44, None)
    nota = banco.execute("SELECT data, chave_acesso FROM notas").fetchone()
    assert nota == (date(2026, 11, 21), "1" * 44)
    assert sorted(i.nome for i in despensa.listar(banco, USUARIO_TESTE)) == [
        "LEITE INTEGRAL 1L",
        "PAO",
    ]


def test_item_adicionado_vira_item_da_nota_com_origem_usuario(banco):
    rascunho = _registrar(banco)
    confirmacao = _confirmacao(rascunho)
    confirmacao.itens.append(
        ItemConfirmado(descricao="PAO", quantidade=1, unidade="UN")
    )

    _confirmar(banco, rascunho.nota_id, confirmacao)

    assert banco.execute(
        "SELECT ordem, origem FROM itens_nota WHERE descricao = 'PAO'"
    ).fetchone() == (3, "usuario")


def test_confirmar_duas_vezes_da_409_e_nao_duplica_a_despensa(banco):
    rascunho = _registrar(banco)
    _confirmar(banco, rascunho.nota_id, _confirmacao(rascunho))

    with pytest.raises(ErroDeApi) as erro:
        _confirmar(banco, rascunho.nota_id, _confirmacao(rascunho))

    assert erro.value.status_http == 409
    assert len(despensa.listar(banco, USUARIO_TESTE)) == 2


def test_confirmar_nota_descartada_ou_inexistente(banco):
    rascunho = _registrar(banco)
    _descartar(banco, rascunho.nota_id)

    with pytest.raises(ErroDeApi) as descartada:
        _confirmar(banco, rascunho.nota_id, _confirmacao(rascunho))
    with pytest.raises(ErroDeApi) as inexistente:
        _confirmar(banco, 999, ConfirmacaoDeNota(itens=[]))

    assert descartada.value.status_http == 409
    assert inexistente.value.status_http == 404


def test_item_de_outra_nota_ou_repetido_e_recusado(banco):
    uma = _registrar(banco, _nota(chave=None, data="2026-11-01"), imagem=b"a")
    outra = _registrar(banco, _nota(chave=None, data="2026-11-02"), imagem=b"b")
    estranho = _confirmacao(outra)
    duplicado = _confirmacao(uma)
    duplicado.itens.append(duplicado.itens[0])

    for confirmacao in (estranho, duplicado):
        with pytest.raises(ErroDeApi) as erro:
            _confirmar(banco, uma.nota_id, confirmacao)
        assert erro.value.status_http == 422
    assert despensa.listar(banco, USUARIO_TESTE) == []


def test_chave_corrigida_que_ja_pertence_a_outra_nota_da_409_sem_gravar_nada(banco):
    _registrar(banco, _nota(chave="1" * 44, data="2026-11-01"), imagem=b"a")
    rascunho = _registrar(banco, _nota(chave=None, data="2026-11-02"), imagem=b"b")

    with pytest.raises(ErroDeApi) as erro:
        _confirmar(
            banco, rascunho.nota_id, _confirmacao(rascunho, chave_acesso="1" * 44)
        )

    assert erro.value.status_http == 409
    assert despensa.listar(banco, USUARIO_TESTE) == []
    assert _contar(banco, "correcoes") == 0
    assert _consultar(banco, rascunho.nota_id).status == StatusDaNota.RASCUNHO


def test_descartar_so_vale_para_rascunho(banco):
    rascunho = _registrar(banco)
    assert _descartar(banco, rascunho.nota_id).status == StatusDaNota.DESCARTADA

    for nota_id, status in ((rascunho.nota_id, 409), (999, 404)):
        with pytest.raises(ErroDeApi) as erro:
            _descartar(banco, nota_id)
        assert erro.value.status_http == status


def test_porteiro_marca_o_nao_alimento_e_deixa_lo_de_fora_nao_conta_como_correcao(
    banco,
):
    nota = _nota(
        itens=[
            {"descricao": "LEITE INT 1L", "quantidade": 2, "unidade": "UN"},
            {"descricao": "DETERGENTE 500ML", "quantidade": 1, "unidade": "UN"},
        ]
    )
    rascunho = _registrar(banco, nota)
    assert [i.alimento for i in rascunho.itens] == [None, False]

    confirmacao = _confirmacao(rascunho)
    confirmacao.itens.pop()
    confirmada = _confirmar(banco, rascunho.nota_id, confirmacao)

    assert [i.nome for i in confirmada.itens_na_despensa] == ["LEITE INT 1L"]
    assert confirmada.correcoes_registradas == 0
