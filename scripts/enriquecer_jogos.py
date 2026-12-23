import os
import time
import pandas as pd
import requests

# Reutilizamos a função que você criou na Etapa 3!
from rawg_client import extrair_dados_jogo

# Caminhos dos arquivos (usando os.path.join para funcionar bem no Windows)
ARQUIVO_ENTRADA = os.path.join("dados", "jogos_ps2_indice_remissivo-v5.csv")
ARQUIVO_SAIDA = os.path.join("dados", "jogos_ps2_enriquecido_bruto.csv")

# Configurações de segurança
PAUSA_SEGUNDOS = 0.25   # Pequena pausa entre cada jogo para respeitar a API
SALVAR_A_CADA = 20      # Frequência do checkpoint (salva a cada 20 jogos)

# DICA DE OURO: comece com 10 para testar rápido.
# Quando confirmar que salvou certinho, mude para None para rodar todos os 645!
LIMITE_TESTE = None


def salvar_progresso(lista_resultados: list[dict]) -> None:
    """Grava a lista atual de resultados no arquivo CSV de saída."""
    if not lista_resultados:
        return
    df_saida = pd.DataFrame(lista_resultados)
    df_saida.to_csv(ARQUIVO_SAIDA, index=False, encoding="utf-8-sig")


def main():
    # 1. Lê o CSV original com os 645 jogos do livro
    if not os.path.exists(ARQUIVO_ENTRADA):
        raise FileNotFoundError(
            f"Arquivo não encontrado: {ARQUIVO_ENTRADA}\n"
            "Confirme se o CSV do índice está dentro da pasta 'dados/'."
        )

    df_entrada = pd.read_csv(ARQUIVO_ENTRADA)
    total_jogos = len(df_entrada)
    print(f"CSV carregado com {total_jogos} jogos.")

    # 2. Verifica se já existe um checkpoint salvo para continuar de onde parou
    resultados = []
    ja_processados = set()

    if os.path.exists(ARQUIVO_SAIDA):
        df_salvo = pd.read_csv(ARQUIVO_SAIDA)
        # Mantém tudo que deu "ok" ou "nao_encontrado"; se houve "erro" de rede, tenta de novo
        df_valido = df_salvo[df_salvo["status_busca"] != "erro"]
        resultados = df_valido.to_dict(orient="records")
        ja_processados = set(df_valido["titulo"])
        print(f"Checkpoint encontrado! {len(ja_processados)} jogos já estão salvos e serão pulados.\n")

    # 3. Percorre o CSV linha por linha
    novos_nesta_execucao = 0

    try:
        for idx, linha in df_entrada.iterrows():
            id_jogo = idx + 1
            titulo = str(linha["Título"]).strip()
            pagina = int(linha["Página"])

            # Pula o jogo se ele já estiver salvo no checkpoint
            if titulo in ja_processados:
                continue

            # Para se atingir o LIMITE_TESTE (quando estiver em modo de teste)
            if LIMITE_TESTE is not None and novos_nesta_execucao >= LIMITE_TESTE:
                print(f"\nLimite de teste ({LIMITE_TESTE} jogos) atingido! Salvando progresso...")
                break

            print(f"[{id_jogo}/{total_jogos}] Buscando: {titulo} ... ", end="", flush=True)

            try:
                dados_api = extrair_dados_jogo(titulo)
                status = "ok" if dados_api["rawg_id"] is not None else "nao_encontrado"

                if status == "ok":
                    print(
                        f"OK -> {dados_api['titulo_rawg']} "
                        f"(ano={dados_api['ano_lancamento']}, match={dados_api['similaridade_match']})"
                    )
                else:
                    print("NÃO ENCONTRADO na RAWG (PS2)")

                registro = {
                    "id": id_jogo,
                    "titulo": titulo,
                    "pagina": pagina,
                    "status_busca": status,
                    **dados_api,  # Desempacota todas as chaves do dicionário da API aqui dentro
                }

            except requests.exceptions.HTTPError as e:
                print(f"ERRO HTTP ({e})")
                registro = {
                    "id": id_jogo,
                    "titulo": titulo,
                    "pagina": pagina,
                    "status_busca": "erro",
                }
                # Se a API pedir calma (429 = Too Many Requests), espera um pouco mais
                if e.response is not None and e.response.status_code == 429:
                    print("  -> Limite de velocidade atingido. Aguardando 10 segundos...")
                    time.sleep(10)

            except requests.exceptions.RequestException as e:
                print(f"ERRO DE CONEXÃO ({e})")
                registro = {
                    "id": id_jogo,
                    "titulo": titulo,
                    "pagina": pagina,
                    "status_busca": "erro",
                }
                time.sleep(3)

            resultados.append(registro)
            ja_processados.add(titulo)
            novos_nesta_execucao += 1

            # Salva o checkpoint periodicamente
            if novos_nesta_execucao % SALVAR_A_CADA == 0:
                salvar_progresso(resultados)
                print(f"  [Checkpoint salvo: {len(resultados)} jogos gravados no CSV]")

            time.sleep(PAUSA_SEGUNDOS)

    except KeyboardInterrupt:
        print("\n\nExecução interrompida por você (Ctrl+C). Salvando o que já foi coletado...")

    finally:
        # O bloco 'finally' SEMPRE roda no final (terminando tudo, batendo no limite ou dando Ctrl+C)
        salvar_progresso(resultados)
        print(f"\nArquivo salvo em: {ARQUIVO_SAIDA}")
        print(f"Total de registros no arquivo: {len(resultados)}")


if __name__ == "__main__":
    main()