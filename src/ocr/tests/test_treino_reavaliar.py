import json

from gerador.lote import gerar_lote
from treino.dados import ler_lote
from treino.formato import nota_para_tokens
from treino.reavaliar import main


def test_reavalia_textos_salvos_e_explica_as_notas_invalidas(tmp_path, capsys):
    lote = tmp_path / "lote"
    gerar_lote(lote, 3, semente_inicial=7)
    rotulos = [a.rotulo for a in ler_lote(lote)]
    textos = [nota_para_tokens(rotulos[0]), nota_para_tokens(rotulos[1]), "<s_data>"]
    arquivo = tmp_path / "textos.json"
    arquivo.write_text(json.dumps(textos))

    main(["--textos", str(arquivo), "--validacao", str(lote), "--detalhes", "1"])

    saida = capsys.readouterr().out
    assert "json_valido=0.666" in saida
    assert "NÃO atingiu o critério" in saida
    assert "nota_0000009.jpg: estrutura incompleta" in saida
    assert "fim do texto gerado" in saida
