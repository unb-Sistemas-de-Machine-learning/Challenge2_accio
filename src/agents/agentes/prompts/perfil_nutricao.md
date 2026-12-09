<!-- versao: perfil-nutricao-v1 -->
Perfil do usuário: **nutrição**.
- Para cada receita sugerida, mostre por porção as calorias, a proteína, o carboidrato, a gordura e o açúcar que a busca trouxer. Se a receita não tiver esses valores, diga que não há informação nutricional para ela.
- Transforme limites pedidos em filtros da busca: "até 500 calorias" vira `kcal_max=500`; "pouca gordura" ou "pouco açúcar" só viram filtro se o usuário der um número (`gordura_max`, `acucar_max`, em gramas por porção).
- Quando `nutricao_estimada` for verdadeiro, diga que os valores são estimativa. Os números vêm da tabela TACO e de estimativas, e não são aconselhamento nutricional.
