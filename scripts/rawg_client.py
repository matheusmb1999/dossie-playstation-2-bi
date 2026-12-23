import os
import re
import unicodedata
from difflib import SequenceMatcher

import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("RAWG_API_KEY")

BASE_URL = "https://api.rawg.io/api/games"
PS2_PLATFORM_ID = 15  # ID oficial do PlayStation 2 descoberto na Etapa 2


def normalizar_texto(texto: str) -> str:
    """
    Limpa um título para facilitar a comparação entre textos.
    Exemplo: 'Ōkami' -> 'okami' | 'Grand Theft Auto: San Andreas' -> 'grand theft auto san andreas'
    """
    # Remove acentos e caracteres especiais (como Ō -> O)
    sem_acentos = unicodedata.normalize("NFKD", texto)
    sem_acentos = "".join(c for c in sem_acentos if not unicodedata.combining(c))
    # Converte para minúsculas e remove pontuação
    limpo = re.sub(r"[^a-z0-9\s]", " ", sem_acentos.lower())
    # Remove espaços duplicados
    return " ".join(limpo.split())


def calcular_similaridade(titulo_a: str, titulo_b: str) -> float:
    """
    Retorna um número entre 0.0 (nada parecido) e 1.0 (idêntico).
    """
    a = normalizar_texto(titulo_a)
    b = normalizar_texto(titulo_b)
    return round(SequenceMatcher(None, a, b).ratio(), 3)


def buscar_melhor_correspondencia_ps2(titulo_livro: str, api_key: str) -> tuple[dict | None, float]:
    """
    Pesquisa o jogo filtrado para PS2 e escolhe o resultado com nome mais parecido.
    Retorna (dicionario_do_jogo, pontuacao_de_similaridade).
    """
    parametros = {
        "key": api_key,
        "search": titulo_livro,
        "platforms": PS2_PLATFORM_ID,  # Filtra apenas jogos lançados para PS2
        "page_size": 5,                # Analisa os 5 primeiros resultados
    }

    resposta = requests.get(BASE_URL, params=parametros, timeout=15)
    resposta.raise_for_status()  # Lança erro explícito se o status não for 200
    resultados = resposta.json().get("results") or []

    if not resultados:
        return None, 0.0

    # Escolhe o candidato com maior similaridade em relação ao título do livro
    melhor_jogo = None
    melhor_nota = -1.0

    for candidato in resultados:
        nota = calcular_similaridade(titulo_livro, candidato.get("name", ""))
        if nota > melhor_nota:
            melhor_nota = nota
            melhor_jogo = candidato

    return melhor_jogo, melhor_nota


def buscar_detalhes_jogo(rawg_id: int, api_key: str) -> dict:
    """
    Consulta o endpoint de detalhes (/api/games/{id}) para obter
    desenvolvedoras, publicadoras e outros campos completos.
    """
    url_detalhes = f"{BASE_URL}/{rawg_id}"
    resposta = requests.get(url_detalhes, params={"key": api_key}, timeout=15)
    resposta.raise_for_status()
    return resposta.json()


def extrair_dados_jogo(titulo_livro: str, api_key: str = API_KEY) -> dict:
    """
    Função principal: pesquisa o jogo no PS2, busca os detalhes completos
    e retorna um dicionário limpo pronto para virar uma linha do CSV.
    """
    if not api_key:
        raise ValueError("Chave RAWG_API_KEY não encontrada no arquivo .env.")

    # 1. Pesquisa o jogo filtrado para PS2
    jogo_encontrado, similaridade = buscar_melhor_correspondencia_ps2(titulo_livro, api_key)

    if not jogo_encontrado:
        return {
            "rawg_id": None,
            "titulo_rawg": None,
            "similaridade_match": 0.0,
            "data_lancamento": None,
            "ano_lancamento": None,
            "generos": None,
            "desenvolvedoras": None,
            "publicadoras": None,
            "nota_metacritic": None,
            "nota_rawg": None,
            "votos_rawg": None,
            "tempo_medio_horas": None,
            "classificacao_esrb": None,
            "exclusivo_ps2": None,
            "url_capa": None,
        }

    # 2. Vai buscar a ficha completa usando o ID retornado na pesquisa
    detalhes = buscar_detalhes_jogo(jogo_encontrado["id"], api_key)

    # 3. Extrai e limpa cada campo de forma segura
    data_lancamento = detalhes.get("released")
    ano_lancamento = int(data_lancamento[:4]) if data_lancamento else None

    generos = [g["name"] for g in (detalhes.get("genres") or [])]
    desenvolvedoras = [d["name"] for d in (detalhes.get("developers") or [])]
    publicadoras = [p["name"] for p in (detalhes.get("publishers") or [])]
    plataformas = [p["platform"]["id"] for p in (detalhes.get("platforms") or [])]

    esrb = (detalhes.get("esrb_rating") or {}).get("name")
    exclusivo_ps2 = (len(plataformas) == 1 and plataformas[0] == PS2_PLATFORM_ID) if plataformas else None

    return {
        "rawg_id": detalhes.get("id"),
        "titulo_rawg": detalhes.get("name"),
        "similaridade_match": similaridade,
        "data_lancamento": data_lancamento,
        "ano_lancamento": ano_lancamento,
        # Usamos "|" como separador interno para não entrar em conflito com as vírgulas do CSV
        "generos": "|".join(generos) if generos else None,
        "desenvolvedoras": "|".join(desenvolvedoras) if desenvolvedoras else None,
        "publicadoras": "|".join(publicadoras) if publicadoras else None,
        "nota_metacritic": detalhes.get("metacritic"),
        "nota_rawg": detalhes.get("rating"),
        "votos_rawg": detalhes.get("ratings_count"),
        "tempo_medio_horas": detalhes.get("playtime"),
        "classificacao_esrb": esrb,
        "exclusivo_ps2": exclusivo_ps2,
        "url_capa": detalhes.get("background_image"),
    }


# Este bloco só é executado quando roda esse arquivo diretamente.
# Quando o importarmos na Etapa 4, este teste não vai rodar sozinho.
if __name__ == "__main__":
    jogos_teste = [
        "Shadow of the Colossus",
        "Ōkami",
        "Grand Theft Auto: San Andreas",
        ".hack//Infection",
    ]

    for titulo in jogos_teste:
        print(f"=== Testando...: {titulo} ===")
        resultado = extrair_dados_jogo(titulo)
        for chave, valor in resultado.items():
            print(f"  {chave:20}: {valor}")
        print()