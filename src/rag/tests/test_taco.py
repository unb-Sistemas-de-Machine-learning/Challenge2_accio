from receitas.esquema import aplicar_esquema
from receitas.taco import carregar_taco, montar_alimentos


def escrever_taco(pasta, kcal="124"):
    (pasta / "categories.csv").write_text("id,name\n1,Cereais e derivados\n")
    (pasta / "food.csv").write_text(
        'id,categoryId,name\n1,1,"Arroz, integral, cozido"\n'
    )
    (pasta / "nutrients.csv").write_text(
        f"foodId,kcal,protein,lipids,carbohydrates\n1,{kcal},2.6,1.0,25.8\n"
    )
    return pasta


def test_monta_alimento_com_categoria_e_nutrientes(tmp_path):
    alimentos = montar_alimentos(escrever_taco(tmp_path))

    assert alimentos == [
        {
            "id": 1,
            "nome": "Arroz, integral, cozido",
            "categoria": "Cereais e derivados",
            "kcal": 124.0,
            "proteina_g": 2.6,
            "gordura_g": 1.0,
            "carboidrato_g": 25.8,
        }
    ]


def test_valor_ausente_vira_nulo(tmp_path):
    alimentos = montar_alimentos(escrever_taco(tmp_path, kcal=""))

    assert alimentos[0]["kcal"] is None


def test_carregar_duas_vezes_nao_duplica(conexao, tmp_path):
    aplicar_esquema(conexao)
    pasta = escrever_taco(tmp_path)

    carregar_taco(conexao, pasta)
    carregar_taco(conexao, escrever_taco(pasta, kcal="130"))

    linhas = conexao.execute("SELECT id, kcal FROM alimentos_nutricao").fetchall()
    assert linhas == [(1, 130)]
