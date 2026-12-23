import os
import numpy as np
import pandas as pd

# Ajuste o nome abaixo se o seu arquivo estiver como "jogos_ps2_enriquecido_bruto.csv"
ARQUIVO_ENTRADA = os.path.join("dados", "jogos_ps2_enriquecido_bruto.csv")
ARQUIVO_AUDITORIA = os.path.join("dados", "jogos_para_revisao.csv")
ARQUIVO_FINAL = os.path.join("dados", "jogos_ps2_dashboard.csv")

# 32 IDs identificados na auditoria onde a RAWG devolveu um jogo diferente do livro.
# Guardar essa lista explícita no código garante reprodutibilidade: se você rodar o
# pipeline de novo amanhã, a mesma limpeza é aplicada automaticamente.
FALSOS_POSITIVOS_IDS = {
    52,   # Blood Omen 2: Legacy of Kain -> Legacy of Kain: Defiance
    159,  # FIFA Soccer 2002 -> FIFA 2001
    160,  # FIFA Soccer 2003 -> FIFA 2005
    196,  # Gladius -> Gradius V
    274,  # KOF: Maximum Impact - Maniax -> UFC: Sudden Impact
    275,  # KOF: Maximum Impact Regulation "A" -> Monster Jam: Maximum Destruction
    283,  # Le Mans 24 Hours -> Spider-Man: The Movie
    292,  # Mafia -> Pipe Mania
    295,  # Malice -> Dead or Alive 2
    311,  # Mega Man X7 -> Mega Man X8
    328,  # Mushihime-sama -> Aa Megami-sama
    329,  # Myst III: Exile -> Need For Speed: Most Wanted
    358,  # Pac-Man World 2 -> Pac-Man World 3
    415,  # Seaman: Kindan no Pet -> Inaka Gurashi
    419,  # Sega Sports Tennis -> SEGA Superstars Tennis
    421,  # Sengoku Basara X -> Sengoku Basara 2
    466,  # Space Channel 5: Special Edition -> Space Channel 5: Part 2
    468,  # Spider-Man -> Spider-Man 3
    469,  # Spider-Man 2 -> Spider-Man 3
    474,  # SSX -> SSX 3
    511,  # Tales of Destiny -> Tales of destiny 2
    525,  # Test Drive -> Test Drive Le Mans
    528,  # Test Drive: Off-Road Wide Open -> Test Drive Le Mans
    545,  # The King of Fighters 2002: Unlimited Match -> KOF '98 UM
    579,  # Tom Clancy's Rainbow Six 3 -> Rainbow Six: Lockdown
    596,  # Uchuu Keiji Tamashii -> Bleach: Erabareshi Tamashi
    607,  # Viewtiful Joe -> Viewtiful Joe 2
    622,  # Winning Eleven: Pro Evolution Soccer 2007 -> PES 2009
    626,  # World Soccer Winning Eleven 6 -> J.League Winning Eleven Tactics
    627,  # World Soccer Winning Eleven 7 -> J.League Winning Eleven Tactics
    628,  # World Soccer Winning Eleven 8 -> J.League Winning Eleven Tactics
    629,  # World Soccer Winning Eleven 9 -> J.League Winning Eleven 6
}

COLUNAS_API = [
    "rawg_id", "titulo_rawg", "data_lancamento", "ano_lancamento",
    "generos", "desenvolvedoras", "publicadoras", "nota_metacritic",
    "nota_rawg", "votos_rawg", "classificacao_esrb", "exclusivo_ps2", "url_capa"
]


def pegar_primeiro_item(valor):
    """Extrai o primeiro valor de uma string separada por '|'. Ex: 'Action|RPG' -> 'Action'."""
    if pd.isna(valor) or not str(valor).strip():
        return np.nan
    return str(valor).split("|")[0].strip()


def classificar_destaque(qtd_jogos: int) -> str:
    """Classifica o nível de destaque que o livro deu para a página do jogo."""
    if qtd_jogos == 1:
        return "Página Inteira"
    elif qtd_jogos == 2:
        return "Meia Página"
    return "Padrão (3-4 jogos)"


def main():
    # 1. Carrega o arquivo bruto gerado na Etapa 4
    df = pd.read_csv(ARQUIVO_ENTRADA)
    print(f"Base bruta carregada: {len(df)} linhas e {len(df.columns)} colunas.")

    # 2. Gera um CSV de auditoria destacando automaticamente casos suspeitos
    mask_dup = df["rawg_id"].notna() & df.duplicated(subset=["rawg_id"], keep=False)
    mask_baixa_sim = df["similaridade_match"] < 0.70
    mask_ano_estranho = df["ano_lancamento"].notna() & (
        (df["ano_lancamento"] < 2000) | (df["ano_lancamento"] > 2013)
    )

    df_auditoria = df[mask_dup | mask_baixa_sim | mask_ano_estranho].copy()
    df_auditoria.to_csv(ARQUIVO_AUDITORIA, index=False, encoding="utf-8-sig")
    print(f"Relatório de auditoria salvo em '{ARQUIVO_AUDITORIA}' ({len(df_auditoria)} casos sinalizados).")

    # 3. Limpa os dados da API nos 32 falsos positivos confirmados
    # Convertemos exclusivo_ps2 para 'boolean' (tipo anulável do pandas) para aceitar vazio (pd.NA)
    df["exclusivo_ps2"] = df["exclusivo_ps2"].astype("boolean")
    df["status_match"] = "confirmado"

    mask_fp = df["id"].isin(FALSOS_POSITIVOS_IDS)
    for col in COLUNAS_API:
        df.loc[mask_fp, col] = pd.NA if col == "exclusivo_ps2" else np.nan
    df.loc[mask_fp, "status_match"] = "falso_positivo_removido"

    # 4. Converte zeros falsos em nota_rawg para NaN e remove colunas descartadas
    df.loc[df["nota_rawg"] == 0, "nota_rawg"] = np.nan
    df = df.drop(columns=["tempo_medio_horas", "status_busca"])

    # 5. Cria colunas de valor único para facilitar filtros e gráficos no dashboard
    df["genero_principal"] = df["generos"].apply(pegar_primeiro_item)
    df["desenvolvedora_principal"] = df["desenvolvedoras"].apply(pegar_primeiro_item)
    df["publicadora_principal"] = df["publicadoras"].apply(pegar_primeiro_item)

    # 6. Cria colunas derivadas da estrutura do livro usando groupby + transform
    # transform("count") calcula quantos jogos dividem a mesma página e repete o número em cada linha
    df["jogos_na_pagina"] = df.groupby("pagina")["id"].transform("count")
    df["destaque_livro"] = df["jogos_na_pagina"].apply(classificar_destaque)
    df["letra_inicial"] = df["titulo"].str[0].str.upper().apply(lambda c: c if c.isalpha() else "#")

    # 7. Sinaliza jogos com ano fora da janela 2000-2013 (ports antigos ou datas de remaster)
    df["alerta_ano_fora_ps2"] = df["ano_lancamento"].notna() & (
        (df["ano_lancamento"] < 2000) | (df["ano_lancamento"] > 2013)
    )

    # 8. Ajusta colunas inteiras para Int64 (aceita valores vazios sem virar 2005.0 no CSV)
    for col_int in ["rawg_id", "ano_lancamento", "nota_metacritic", "votos_rawg"]:
        df[col_int] = df[col_int].astype("Int64")

    # 9. Reorganiza a ordem das colunas para deixar o CSV mais legível
    ordem_colunas = [
        "id", "titulo", "letra_inicial", "pagina", "jogos_na_pagina", "destaque_livro",
        "status_match", "similaridade_match", "rawg_id", "titulo_rawg",
        "data_lancamento", "ano_lancamento", "alerta_ano_fora_ps2",
        "genero_principal", "generos",
        "desenvolvedora_principal", "desenvolvedoras",
        "publicadora_principal", "publicadoras",
        "nota_metacritic", "nota_rawg", "votos_rawg",
        "classificacao_esrb", "exclusivo_ps2", "url_capa"
    ]
    df = df[ordem_colunas]

    # 10. Exporta o CSV final pronto para o dashboard
    df.to_csv(ARQUIVO_FINAL, index=False, encoding="utf-8-sig")
    print(f"\nCSV final salvo em '{ARQUIVO_FINAL}' ({len(df)} linhas, {len(df.columns)} colunas).")

    # Resumo rápido no terminal para validar o resultado
    print("\n=== Média Metacritic por destaque no livro ===")
    resumo = df.groupby("destaque_livro")["nota_metacritic"].agg(["count", "mean", "median"]).round(2)
    print(resumo)

    print("\n=== Top 5 gêneros principais ===")
    print(df["genero_principal"].value_counts().head(5))


if __name__ == "__main__":
    main()