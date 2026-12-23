import unicodedata
import os
import numpy as np
import pandas as pd

ARQUIVO_DASHBOARD = os.path.join("dados", "jogos_ps2_dashboard.csv")
ARQUIVO_CANDIDATOS = os.path.join("dados", "recuperacao_candidatos.csv")

# 8 IDs rejeitados na auditoria manual de recuperacao_candidatos.csv
REJEITADOS_RESGATE = {
    159,  # FIFA Soccer 2002 -> devolveu FIFA Football 2005
    274,  # KOF: Maximum Impact - Maniax -> devolveu KOF XII
    275,  # KOF: Maximum Impact Regulation "A" -> devolveu KOF XIII
    295,  # Malice -> registro corrompido na RAWG (mesclado com indie de 2022)
    421,  # Sengoku Basara X -> devolveu Sengoku Basara 2 Heroes
    469,  # Spider-Man 2 -> devolveu Spider-Man (2002)
    528,  # Test Drive: Off-Road Wide Open -> devolveu Test Drive Off-Road 2 (1998)
    629,  # World Soccer Winning Eleven 9 -> devolveu Pro Evolution Soccer 2009
}

COLUNAS_ATUALIZAR = [
    "similaridade_match", "rawg_id", "titulo_rawg",
    "data_lancamento", "ano_lancamento",
    "generos", "desenvolvedoras", "publicadoras",
    "nota_metacritic", "nota_rawg", "votos_rawg",
    "classificacao_esrb", "exclusivo_ps2", "url_capa"
]


def pegar_primeiro_item(valor):
    """Extrai o primeiro valor de uma string separada por '|'. Ex: 'Action|RPG' -> 'Action'."""
    if pd.isna(valor) or not str(valor).strip():
        return np.nan
    return str(valor).split("|")[0].strip()


def main():
    # 1. Carrega a base do dashboard e os candidatos do resgate
    df_dash = pd.read_csv(ARQUIVO_DASHBOARD)
    df_cand = pd.read_csv(ARQUIVO_CANDIDATOS)

    # Garante tipo booleano anulável antes de atualizar células com True/False/pd.NA
    df_dash["exclusivo_ps2"] = df_dash["exclusivo_ps2"].astype("boolean")

    # 2. Separa apenas os 24 candidatos aprovados (usando ~ para negar a condição)
    df_aprovados = df_cand[~df_cand["id"].isin(REJEITADOS_RESGATE)].copy()
    print(f"Candidatos aprovados para atualização: {len(df_aprovados)}")
    print(f"Candidatos rejeitados (ficarão sem dados da API): {len(REJEITADOS_RESGATE)}")

    # 3. Atualiza cada um dos 24 jogos no DataFrame principal usando 'id' como chave
    for _, row in df_aprovados.iterrows():
        mask = df_dash["id"] == row["id"]

        for col in COLUNAS_ATUALIZAR:
            valor = row[col]
            if col == "exclusivo_ps2":
                df_dash.loc[mask, col] = pd.NA if pd.isna(valor) else bool(valor)
            else:
                df_dash.loc[mask, col] = valor

        df_dash.loc[mask, "status_match"] = "resgatado"

    # 4. Atualiza o rótulo dos 8 jogos que ficaram sem correspondência na RAWG
    df_dash.loc[df_dash["id"].isin(REJEITADOS_RESGATE), "status_match"] = "nao_encontrado_rawg"

    # Zera a similaridade antiga nos 8 jogos que ficaram sem correspondência na RAWG
    df_dash.loc[df_dash["status_match"] == "nao_encontrado_rawg", "similaridade_match"] = np.nan

    # Remove acentos antes de pegar a letra inicial (transforma 'Ōkami' -> 'O')
    df_dash["letra_inicial"] = (
        df_dash["titulo"]
        .apply(lambda t: unicodedata.normalize("NFKD", str(t))[0].upper())
        .apply(lambda c: c if c.isascii() and c.isalpha() else "#")
    )

    # 5. Recalcula as colunas derivadas para incluir os 24 jogos recém-resgatados
    df_dash["genero_principal"] = df_dash["generos"].apply(pegar_primeiro_item)
    df_dash["desenvolvedora_principal"] = df_dash["desenvolvedoras"].apply(pegar_primeiro_item)
    df_dash["publicadora_principal"] = df_dash["publicadoras"].apply(pegar_primeiro_item)
    df_dash["alerta_ano_fora_ps2"] = df_dash["ano_lancamento"].notna() & (
        (df_dash["ano_lancamento"] < 2000) | (df_dash["ano_lancamento"] > 2013)
    )

    # 6. Mantém os inteiros limpos sem ".0" no CSV final
    for col_int in ["rawg_id", "ano_lancamento", "nota_metacritic", "votos_rawg"]:
        df_dash[col_int] = df_dash[col_int].astype("Int64")

    # 7. Verificação de integridade antes de salvar (não pode haver nenhum rawg_id repetido)
    duplicatas = df_dash["rawg_id"].dropna().duplicated().sum()
    if duplicatas > 0:
        raise ValueError(f"Atenção: encontradas {duplicatas} duplicatas de rawg_id após o resgate!")

    # 8. Salva o CSV final consolidado
    df_dash.to_csv(ARQUIVO_DASHBOARD, index=False, encoding="utf-8-sig")
    print(f"\nBase final atualizada com sucesso em: {ARQUIVO_DASHBOARD}")

    # Resumo de cobertura para o seu portfólio / documentação do projeto
    print("\n=== Status final dos 645 jogos ===")
    print(df_dash["status_match"].value_counts())

    print("\n=== Cobertura das colunas principais ===")
    for col in [
        "ano_lancamento", "genero_principal", "desenvolvedora_principal",
        "publicadora_principal", "nota_metacritic", "nota_rawg"
    ]:
        preenchidos = df_dash[col].notna().sum()
        print(f"  {col:26}: {preenchidos:3d}/645 ({preenchidos / len(df_dash) * 100:.1f}%)")


if __name__ == "__main__":
    main()