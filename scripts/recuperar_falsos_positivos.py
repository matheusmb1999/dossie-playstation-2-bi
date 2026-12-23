import os
import re
import time
import unicodedata
from difflib import SequenceMatcher

import pandas as pd
import requests
from dotenv import load_dotenv

# Reaproveitamos a função de detalhes e a constante do módulo da Etapa 3
from rawg_client import BASE_URL, PS2_PLATFORM_ID, buscar_detalhes_jogo

load_dotenv()
API_KEY = os.getenv("RAWG_API_KEY")

ARQUIVO_DASHBOARD = os.path.join("dados", "jogos_ps2_dashboard.csv")
ARQUIVO_CANDIDATOS = os.path.join("dados", "recuperacao_candidatos.csv")

# Tabela de De-Para (Aliases): mapeia o ID do livro para nomes alternativos de busca
ALIASES_BUSCA = {
    52:  ["Blood Omen 2", "Legacy of Kain: Blood Omen 2"],
    159: ["FIFA Football 2002", "FIFA 2002", "FIFA Soccer 2002"],
    160: ["FIFA Football 2003", "FIFA 2003", "FIFA Soccer 2003"],
    196: ["Gladius"],
    274: ["KOF: Maximum Impact", "The King of Fighters: Maximum Impact"],
    275: ["KOF: Maximum Impact Regulation A", "The King of Fighters: Maximum Impact Regulation A"],
    283: ["Le Mans 24 Hours", "Test Drive Le Mans"],
    292: ["Mafia", "Mafia: The City of Lost Heaven"],
    295: ["Malice"],
    311: ["Mega Man X7", "Rockman X7"],
    328: ["Mushihimesama", "Mushihime-sama"],
    329: ["Myst III: Exile", "Myst 3: Exile"],
    358: ["Pac-Man World 2"],
    415: ["Seaman"],
    419: ["Virtua Tennis 2", "Tennis 2K2", "Sega Sports Tennis"],
    421: ["Sengoku Basara X", "Sengoku Basara Cross"],
    466: ["Space Channel 5: Special Edition", "Space Channel 5"],
    468: ["Spider-Man: The Movie", "Spider-Man (2002)", "Spider-Man"],
    469: ["Spider-Man 2", "Spider-Man 2: The Game"],
    474: ["SSX"],
    511: ["Tales of Destiny", "Tales of Destiny: Director's Cut"],
    525: ["TD Overdrive: The Brotherhood of Speed", "Test Drive (2002)", "Test Drive"],
    528: ["Test Drive Off-Road Wide Open", "Test Drive: Off-Road Wide Open"],
    545: ["The King of Fighters 2002 Unlimited Match", "KOF 2002 Unlimited Match"],
    579: ["Tom Clancy's Rainbow Six 3", "Rainbow Six 3", "Tom Clancy's Rainbow Six 3: Raven Shield"],
    596: ["Uchuu Keiji Tamashii", "Space Sheriff Spirits"],
    607: ["Viewtiful Joe"],
    622: ["Pro Evolution Soccer 6", "Winning Eleven: Pro Evolution Soccer 2007"],
    626: ["Pro Evolution Soccer 2", "World Soccer Winning Eleven 6"],
    627: ["Pro Evolution Soccer 3", "World Soccer Winning Eleven 7"],
    628: ["Pro Evolution Soccer 4", "World Soccer Winning Eleven 8"],
    629: ["Pro Evolution Soccer 5", "World Soccer Winning Eleven 9"],
}


def normalizar_sem_ano(texto: str) -> str:
    """
    Normaliza o título removendo anos entre parênteses como '(2002)', acentos e pontuação.
    Assim, 'Mafia' vs 'Mafia (2002)' resulta em similaridade 1.0!
    """
    sem_ano = re.sub(r"\(\d{4}\)", "", texto)
    sem_acentos = unicodedata.normalize("NFKD", sem_ano)
    sem_acentos = "".join(c for c in sem_acentos if not unicodedata.combining(c))
    limpo = re.sub(r"[^a-z0-9\s]", " ", sem_acentos.lower())
    return " ".join(limpo.split())


def similaridade(a: str, b: str) -> float:
    return round(SequenceMatcher(None, normalizar_sem_ano(a), normalizar_sem_ano(b)).ratio(), 3)


def consultar_rawg(termo: str, usar_ps2: bool, janela_datas: str | None) -> list[dict]:
    """Faz uma consulta na RAWG configurando os filtros dinamicamente."""
    params = {
        "key": API_KEY,
        "search": termo,
        "page_size": 10,
    }
    if usar_ps2:
        params["platforms"] = PS2_PLATFORM_ID
    if janela_datas:
        params["dates"] = janela_datas

    resp = requests.get(BASE_URL, params=params, timeout=15)
    resp.raise_for_status()
    return resp.json().get("results") or []


def buscar_em_cascata(titulo_livro: str, aliases: list[str], ids_bloqueados: set[int]) -> dict | None:
    """
    Tenta encontrar o jogo passando por 3 níveis de busca (do mais restrito ao mais amplo).
    Ignora qualquer jogo cujo rawg_id já pertença a outro título confirmado no CSV.
    """
    estrategias = [
        ("nivel_1_ps2",           True,  None),
        ("nivel_2_era_ps2_geral", False, "1997-01-01,2012-12-31"),
        ("nivel_3_amplo",         False, None),
    ]

    melhor_global = None  # Guarda o melhor candidato encontrado caso nenhum passe de 0.85

    for nome_estrategia, usar_ps2, janela_datas in estrategias:
        for termo in aliases:
            resultados = consultar_rawg(termo, usar_ps2, janela_datas)
            time.sleep(0.2)

            for cand in resultados:
                cand_id = cand.get("id")
                # Regra anti-duplicata: pula IDs já usados por outros jogos do livro
                if cand_id in ids_bloqueados:
                    continue

                nome_cand = cand.get("name", "")
                # Compara tanto com o alias buscado quanto com o título original do livro
                nota = max(similaridade(termo, nome_cand), similaridade(titulo_livro, nome_cand))

                candidato_atual = {
                    "jogo": cand,
                    "similaridade": nota,
                    "termo_usado": termo,
                    "estrategia": nome_estrategia,
                }

                # Atualiza o melhor achado até agora
                if melhor_global is None or nota > melhor_global["similaridade"]:
                    melhor_global = candidato_atual

                # Se achou um match forte (>= 0.85), para imediatamente e devolve!
                if nota >= 0.85:
                    return candidato_atual

    return melhor_global


def main():
    if not API_KEY:
        raise ValueError("Chave RAWG_API_KEY não encontrada no arquivo .env.")
    if not os.path.exists(ARQUIVO_DASHBOARD):
        raise FileNotFoundError(
            f"Arquivo '{ARQUIVO_DASHBOARD}' não encontrado.\n"
            "Rode 'python scripts/limpar_dados.py' primeiro!"
        )

    df = pd.read_csv(ARQUIVO_DASHBOARD)

    # 1. Descobre quais rawg_id já estão confirmados na base (para não repetir)
    ids_bloqueados = set(df["rawg_id"].dropna().astype(int))

    # 2. Filtra apenas os 32 jogos marcados como falso_positivo_removido
    pendentes = df[df["status_match"] == "falso_positivo_removido"].copy()
    print(f"Iniciando resgate de {len(pendentes)} jogos ({len(ids_bloqueados)} IDs já confirmados serão protegidos).\n")

    candidatos = []

    for _, row in pendentes.iterrows():
        id_jogo = int(row["id"])
        titulo = str(row["titulo"])
        aliases = ALIASES_BUSCA.get(id_jogo, [titulo])

        print(f"[ID {id_jogo:3d}] {titulo} ... ", end="", flush=True)

        achado = buscar_em_cascata(titulo, aliases, ids_bloqueados)

        if not achado:
            print("NADA ENCONTRADO")
            candidatos.append({
                "id": id_jogo,
                "titulo": titulo,
                "estrategia": "nao_encontrado",
                "termo_usado": None,
                "similaridade_match": 0.0,
                "rawg_id": None,
                "titulo_rawg": None,
            })
            continue

        # Busca a ficha completa (desenvolvedora, publicadora, metacritic, etc.)
        rawg_id = achado["jogo"]["id"]
        detalhes = buscar_detalhes_jogo(rawg_id, API_KEY)
        time.sleep(0.2)

        # Adiciona o ID recém-encontrado aos bloqueados para o próximo jogo da fila não pegá-lo
        if achado["similaridade"] >= 0.85:
            ids_bloqueados.add(rawg_id)

        data_lanc = detalhes.get("released")
        ano_lanc = int(data_lanc[:4]) if data_lanc else None
        generos = [g["name"] for g in (detalhes.get("genres") or [])]
        devs = [d["name"] for d in (detalhes.get("developers") or [])]
        pubs = [p["name"] for p in (detalhes.get("publishers") or [])]
        plats = [p["platform"]["id"] for p in (detalhes.get("platforms") or [])]
        esrb = (detalhes.get("esrb_rating") or {}).get("name")
        nota_rawg = detalhes.get("rating")

        print(
            f"-> {detalhes.get('name')} "
            f"(ano={ano_lanc}, match={achado['similaridade']}, via={achado['estrategia']})"
        )

        candidatos.append({
            "id": id_jogo,
            "titulo": titulo,
            "estrategia": achado["estrategia"],
            "termo_usado": achado["termo_usado"],
            "similaridade_match": achado["similaridade"],
            "rawg_id": rawg_id,
            "titulo_rawg": detalhes.get("name"),
            "data_lancamento": data_lanc,
            "ano_lancamento": ano_lanc,
            "generos": "|".join(generos) if generos else None,
            "desenvolvedoras": "|".join(devs) if devs else None,
            "publicadoras": "|".join(pubs) if pubs else None,
            "nota_metacritic": detalhes.get("metacritic"),
            "nota_rawg": None if nota_rawg == 0 else nota_rawg,
            "votos_rawg": detalhes.get("ratings_count"),
            "classificacao_esrb": esrb,
            "exclusivo_ps2": (len(plats) == 1 and plats[0] == PS2_PLATFORM_ID) if plats else None,
            "url_capa": detalhes.get("background_image"),
        })

    df_cand = pd.DataFrame(candidatos)
    df_cand.to_csv(ARQUIVO_CANDIDATOS, index=False, encoding="utf-8-sig")
    print(f"\nCandidatos salvos em '{ARQUIVO_CANDIDATOS}'.")
    print("Revise esse arquivo antes de aplicarmos os confirmados no CSV final!")


if __name__ == "__main__":
    main()