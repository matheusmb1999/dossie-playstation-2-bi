# 🎮 Dossiê PlayStation 2 — Análise de Dados em Power BI e Excel

![Power BI](https://img.shields.io/badge/Power_BI-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)
![Microsoft Excel](https://img.shields.io/badge/Microsoft_Excel-217346?style=for-the-badge&logo=microsoftexcel&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Power Query](https://img.shields.io/badge/Power_Query-0070D1?style=for-the-badge&logo=microsoft&logoColor=white)
![RAWG API](https://img.shields.io/badge/RAWG_API-0F172A?style=for-the-badge&logo=playstation&logoColor=white)

Projeto completo de análise de dados e Business Intelligence desenvolvido de ponta a ponta: desde a extração de um catálogo físico de **645 jogos de PlayStation 2**, passando pelo enriquecimento automatizado e auditoria de qualidade via **Python + API RAWG**, até a entrega de **dois dashboards interativos equivalentes** — um no **Power BI** e outro no **Microsoft Excel** — com a mesma regra de negócio e identidade visual autoral (**PS2 Dark**).

---

## 📚 Fonte Primária dos Dados (Livro Base)

Toda a relação de títulos, paginação e nível de destaque editorial utilizada neste projeto foi extraída do livro:

<table>
  <tr>
    <td width="220" align="center">
      <img src="assets/capa_livro_ps2.jpg" alt="Capa do livro Dossiê OLD!Gamer Volume 17 - PlayStation 2" width="190" />
    </td>
    <td valign="middle">
      <h3>Dossiê OLD!Gamer — Coleção Consoles (Volume 17): PlayStation 2</h3>
      <p><em>"A história completa do videogame mais vendido da história"</em></p>
      <ul>
        <li><strong>Coleção:</strong> OLD!Gamer — Coleção Consoles</li>
        <li><strong>Volume:</strong> 17 (PlayStation 2)</li>
        <li><strong>Editora:</strong> Editora Europa</li>
        <li><strong>Escopo catalogado:</strong> 645 jogos analisados no livro</li>
        <li><strong>Dados extraídos da obra:</strong> título do jogo, página, quantidade de jogos por página e categoria de destaque editorial (<em>Página Inteira</em>, <em>Meia Página</em> e <em>Padrão 3–4 jogos</em>)</li>
      </ul>
      <p><strong>Enriquecimento externo:</strong> os 645 registros extraídos do livro foram cruzados via scripts em Python com a <strong>API RAWG</strong> para obtenção de datas de lançamento, gêneros, desenvolvedoras, publicadoras, notas da crítica (Metacritic), avaliações de usuários, classificação indicativa, exclusividade no PS2 e URLs oficiais das capas.</p>
    </td>
  </tr>
</table>

---

## 📊 Prévia dos Dashboards

Os dois painéis foram desenhados para entregar a mesma experiência visual e analítica, permitindo comparar lado a lado as soluções no Power BI e no Excel:

### Versão Power BI Desktop
![Dashboard PlayStation 2 no Power BI](assets/dashboard_powerbi.png)

### Versão Microsoft Excel
![Dashboard PlayStation 2 no Excel](assets/dashboard_excel.png)

---



## ⚙️ Arquitetura e Pipeline de Dados (`scripts/`)

```text
Livro Físico: Dossiê OLD!Gamer — Vol. 17: PlayStation 2 (Editora Europa)
       │
       ▼
Pipeline Python + API RAWG (scripts/)
  1. teste_api.py                   → Validação de conexão e chave da API RAWG
  2. rawg_client.py                 → Cliente reutilizável para consultas na API
  3. enriquecer_jogos.py            → Enriquecimento em lote dos 645 jogos
  4. limpar_dados.py                → Padronização, limpeza e auditoria inicial
  5. recuperar_falsos_positivos.py  → Detecção e nova busca de matches incorretos
  6. aplicar_resgate.py             → Consolidação das correções na base final
       │
       ▼
Dataset Tratado (dados/jogos_ps2_dashboard.csv — 645 linhas × 25 colunas)
       │
       ├──► Power BI (Power Query + Medidas DAX + Tema JSON + Catálogo completo)
       │
       └──► Microsoft Excel (Power Query + 6 Tabelas Dinâmicas + Segmentações PS2 Dark + IMAGEM/PROCX)
```

> **Desenvolvimento dos scripts:** a camada de automação em Python (`scripts/`) foi desenvolvida em fluxo assistido por IA utilizando o **agente modelo Neon do Gemini** para acelerar a integração com a API RAWG e o tratamento em lote. As demais atividades foram conduzidas e validadas manualmente.

### Indicadores Principais (KPIs)
| Indicador | Valor Global | Definição |
| :--- | :---: | :--- |
| **Total Jogos** | `645` | Total de títulos catalogados no Volume 17 do Dossiê |
| **Média Metacritic** | `74,48` | Média das notas da crítica especializada (escala 0–100) |
| **Média Nota Usuários** | `3,83` | Média das avaliações da comunidade na RAWG (escala 0–5) |
| **Jogos Página Inteira** | `18` | Quantidade de jogos destacados em página inteira no livro |
| **% Exclusivos PS2** | `32,7%` | Percentual de exclusivos considerando os jogos com dado preenchido |

### Estrutura da Base Final (`jogos_ps2_dashboard.csv`)
| Camada | Principais Colunas | Origem |
| :--- | :--- | :--- |
| **Editorial (Livro)** | `id`, `titulo`, `letra_inicial`, `pagina`, `jogos_na_pagina`, `destaque_livro` | Extração do índice + regras de agrupamento por página |
| **Qualidade / Auditoria** | `status_match`, `similaridade_match`, `alerta_ano_fora_ps2` | Validação automatizada e auditoria manual |
| **Metadados e Notas** | `rawg_id`, `ano_lancamento`, `genero_principal`, `publicadora_principal`, `nota_metacritic`, `nota_rawg`, `votos_rawg`, `exclusivo_ps2`, `url_capa` | Enriquecimento via API RAWG |
---

## ⚖️ Comparativo Técnico: Power BI vs. Excel

| Critério | Power BI (`dossie_ps2.pbix`) | Microsoft Excel (`dossie_ps2.xlsx`) |
| :--- | :--- | :--- |
| **Catálogo e Capas** | **Catálogo completo rolável** dos 645 jogos com renderização nativa de *URL da Imagem* | **Ranking Top 10 dinâmico** espelhado com fórmulas `IMAGEM()` + `PROCX()` |
| **Design Dark Mode** | Tema JSON customizado (`tema_ps2_dark.json`) + ajustes finos de borda, espaçamento e tipografia | Paleta aplicada em formas, gráficos dinâmicos, células da tabela e estilo próprio de segmentação |
| **Organização Interna** | Página única (`Visão Geral`) | 3 abas separadas: `Base`, `Auxiliar` e `Dashboard` |

---

## 🎨 Identidade Visual (`PS2 Dark`)

Paleta unificada nas duas ferramentas, inspirada na estética clássica do PlayStation 2 com alto contraste para leitura em modo escuro:

| Elemento | HEX | Uso no Dashboard |
| :--- | :---: | :--- |
| **Fundo da Tela** | `#070B14` | Plano de fundo geral e respiro entre os cartões |
| **Superfície dos Blocos** | `#0F172A` | Cartões de KPI, banner, gráficos, tabela e painéis de filtro |
| **Bordas e Grades** | `#1E293B` | Contornos arredondados sutis e linhas de grade discretas |
| **Azul PlayStation** | `#0070D1` | Colunas, barras horizontais e botões de segmentação |
| **Dourado Destaque** | `#FACC15` | Título principal, linha de usuários (RAWG) e coluna `Meta` na tabela |
| **Tipografia** | `#F8FAFC` / `#CBD5E1` | Títulos, valores dos KPIs e rótulos de eixos |

---

## 📁 Estrutura do Repositório

```text
dossie-playstation-2-bi/
├── assets/
│   ├── capa_livro_ps2.jpg                  # Capa do livro Dossiê OLD!Gamer Vol. 17
│   ├── dashboard_powerbi.png               # Captura final do dashboard em Power BI
│   └── dashboard_excel.png                 # Captura final do dashboard em Excel
├── dados/
│   ├── jogos_ps2_indice_remissivo-v5.csv   # Índice original extraído do livro (645 jogos)
│   └── jogos_ps2_dashboard.csv             # Base final tratada e enriquecida (25 colunas)
├── excel/
│   └── dossie_ps2.xlsx                     # Planilha interativa (Base, Auxiliar e Dashboard)
├── powerbi/
│   ├── dossie_ps2.pbix                     # Relatório completo em Power BI Desktop
│   └── tema_ps2_dark.json                  # Tema escuro customizado
├── scripts/
│   ├── teste_api.py                        # Teste inicial de autenticação na API RAWG
│   ├── rawg_client.py                      # Cliente HTTP e cálculo de similaridade de títulos
│   ├── enriquecer_jogos.py                 # Coleta em lote com checkpoint dos 645 jogos
│   ├── limpar_dados.py                     # Auditoria, limpeza e criação de colunas derivadas
│   ├── recuperar_falsos_positivos.py       # Busca em cascata com aliases e trava anti-duplicata
│   └── aplicar_resgate.py                  # Consolidação final das correções no dataset
├── .env.example                            # Modelo de variável de ambiente da API RAWG
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 🚀 Como Executar Localmente

### Power BI Desktop
1. Instale o [Power BI Desktop](https://powerbi.microsoft.com/pt-br/desktop/).
2. Abra o arquivo `powerbi/dossie_ps2.pbix`.
3. Se desejar atualizar os dados a partir do CSV local, aponte o caminho da fonte em **Transformar dados → Configurações da fonte de dados** para `dados/jogos_ps2_dashboard.csv`.

### Microsoft Excel
1. Abra `excel/dossie_ps2.xlsx` no **Microsoft Excel** (recomendado **Microsoft 365** para exibição dinâmica das capas via `IMAGEM()` e `PROCX()`).
2. Utilize diretamente a aba **`Dashboard`** e clique nos botões da barra lateral direita para filtrar todo o painel.

### Scripts Python (Opcional — Reprodução do Pipeline)
Execute os comandos abaixo a partir da **pasta raiz do repositório**:

1. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
2. Gere uma chave gratuita na [RAWG API](https://rawg.io/apidocs), copie o arquivo `.env.example` para `.env` na raiz do projeto e preencha sua chave:
   ```env
   RAWG_API_KEY=sua_chave_aqui
   ```
3. Execute o pipeline na ordem abaixo:
   ```bash
   python scripts/teste_api.py
   python scripts/enriquecer_jogos.py
   python scripts/limpar_dados.py
   python scripts/recuperar_falsos_positivos.py
   python scripts/aplicar_resgate.py
   ```

---



## 👤 Autor

**Matheus Marques Bueno**  

- **GitHub:** [github.com/matheusmb1999](https://github.com/matheusmb1999)
- **LinkedIn:** [linkedin.com/in/matheus-m-bueno](https://www.linkedin.com/in/matheus-m-bueno/)