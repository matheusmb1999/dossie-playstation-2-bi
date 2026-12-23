import os
import requests
from dotenv import load_dotenv

# 1. Carrega as variáveis do arquivo .env para a memória do programa
load_dotenv()

# 2. Lê o valor da variável RAWG_API_KEY que você salvou no .env
API_KEY = os.getenv("RAWG_API_KEY")

# Verificação de segurança: avisa logo de cara se a chave não foi encontrada
if not API_KEY:
    raise ValueError("Chave RAWG_API_KEY não encontrada! Verifique o arquivo .env.")

# 3. Endereço (endpoint) da API da RAWG para buscar jogos
URL = "https://api.rawg.io/api/games"

# 4. Parâmetros da busca (o que vamos enviar junto na requisição)
parametros = {
    "key": API_KEY,
    "search": "Shadow of the Colossus",
    "page_size": 3,  # pede apenas os 3 primeiros resultados
}

# 5. Faz a requisição GET (como "acessar o endereço" pedindo dados)
print("Consultando a API da RAWG...")
resposta = requests.get(URL, params=parametros, timeout=15)

# 6. Mostra o código de status HTTP (200 = deu certo!)
print(f"Status HTTP: {resposta.status_code}")

# Se não for 200, mostra o erro e para o script
if resposta.status_code != 200:
    print("Erro na resposta:", resposta.text)
    raise SystemExit()

# 7. Converte a resposta de texto JSON para um dicionário Python
dados = resposta.json()

print(f"\nTotal de resultados encontrados na base: {dados['count']}")
print(f"Mostrando os {len(dados['results'])} primeiros:\n")

# 8. Percorre cada jogo retornado na lista 'results'
for i, jogo in enumerate(dados["results"], start=1):
    # Pega os nomes e IDs das plataformas onde o jogo foi lançado
    plataformas = [
        f"{p['platform']['name']} (id={p['platform']['id']})"
        for p in (jogo.get("platforms") or [])
    ]
    # Pega os nomes dos gêneros
    generos = [g["name"] for g in (jogo.get("genres") or [])]

    print(f"--- Resultado {i} ---")
    print(f"ID RAWG:     {jogo.get('id')}")
    print(f"Nome:        {jogo.get('name')}")
    print(f"Lançamento:  {jogo.get('released')}")
    print(f"Metacritic:  {jogo.get('metacritic')}")
    print(f"Nota RAWG:   {jogo.get('rating')} ({jogo.get('ratings_count')} votos)")
    print(f"Gêneros:     {', '.join(generos)}")
    print(f"Plataformas: {', '.join(plataformas)}")
    print()