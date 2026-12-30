# Data Pilot

O Data Pilot é um painel de vendas em Python. O Streamlit mostra receita, pedidos concluídos, ticket médio, clientes únicos e receita por cliente, com filtro por categoria e gráfico mensal. Na segunda tela, você pergunta sobre os dados em português. O modelo do OpenRouter escolhe uma ferramenta; o cálculo é feito pelas funções Python em `data_pilot/metrics.py`.

## Dados

O arquivo `data/raw/sales.csv` é uma pequena base demonstrativa fictícia, criada para este projeto porque a planilha do repositório usado nas aulas não foi fornecida neste workspace. Ela contém vendas de janeiro a março de 2025, algumas situações de pedido e uma linha duplicada para demonstrar a limpeza. Não representa uma loja real.

O arquivo de entrada usa uma linha por pedido e estas colunas:

| Coluna | Descrição |
| --- | --- |
| `order_id` | Identificador do pedido |
| `order_date` | Data do pedido, preferencialmente `AAAA-MM-DD` |
| `customer_id` | Identificador do cliente |
| `city` | Cidade do cliente (opcional para os cálculos atuais) |
| `category` | Categoria do pedido |
| `quantity` | Quantidade de itens |
| `unit_price` | Preço unitário |
| `status` | Situação, como concluído, cancelado ou pendente |

Para usar seus dados, substitua `data/raw/sales.csv` mantendo as colunas obrigatórias. O pipeline padroniza status conhecidos em português e inglês, remove linhas exatamente duplicadas, descarta linhas inválidas, cria `revenue = quantity * unit_price` e grava `data/processed/sales_clean.csv` com `;` como separador e vírgula decimal. O CSV limpo é gerado automaticamente quando necessário e está ignorado pelo Git.

## Instalação e execução

Use Python 3.10 ou superior. Os comandos abaixo usam PowerShell no Windows. Em macOS ou Linux, ative o ambiente virtual com `source .venv/bin/activate`.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copie `.env.example` para `.env` e informe sua chave do OpenRouter:

```env
OPENROUTER_API_KEY=sua_chave_aqui
OPENROUTER_MODEL=openrouter/free
```

No PowerShell, a cópia pode ser feita com `Copy-Item .env.example .env`.

O `.env` está no `.gitignore`; somente o modelo sem segredo, `.env.example`, deve ser versionado. O painel pode abrir sem chave, mas o chat depende de uma chave válida e de um modelo disponível que aceite chamadas de ferramentas.

Para gerar o CSV limpo manualmente e iniciar a aplicação:

```powershell
python -m data_pilot.data_pipeline
streamlit run app.py
```

O primeiro comando é opcional: o app também prepara os dados automaticamente. Abra o endereço local que o Streamlit mostrar no terminal.

## Métricas e ferramentas do chat

As funções de `data_pilot/metrics.py` são usadas tanto pelo painel como pelo chat:

| Ferramenta | O que calcula |
| --- | --- |
| `get_total_revenue` | Receita dos pedidos concluídos |
| `get_completed_orders` | Contagem de pedidos concluídos únicos |
| `get_average_order_value` | Receita concluída dividida por pedidos concluídos |
| `get_unique_customers` | Clientes únicos com pedidos concluídos |
| `get_cancellation_rate` | Pedidos cancelados divididos pelo total de pedidos |
| `get_monthly_revenue` | Receita concluída agrupada por mês |
| `get_revenue_per_customer` | Receita concluída dividida por clientes únicos |

Todas as ferramentas aceitam `category` para filtrar uma categoria ou `null` para considerar todas. A melhoria escolhida foi **receita média por cliente**: ela aparece como um card no painel e como uma ferramenta que o modelo pode escolher no chat. O modelo recebe a descrição e os parâmetros das ferramentas, e a aplicação executa somente funções registradas em `data_pilot/assistant.py`.

## Estrutura

```text
.
├── app.py             # Entrada do Streamlit
├── data_pilot/        # Pacote Python da aplicação
│   ├── __init__.py
│   ├── assistant.py   # Integração OpenRouter e ferramentas permitidas
│   ├── data_pipeline.py  # Leitura, limpeza e gravação dos dados
│   └── metrics.py     # Cálculos compartilhados
├── data/
│   ├── raw/
│   │   └── sales.csv  # Base demonstrativa fictícia
│   └── processed/     # CSV limpo gerado pelo pipeline
├── .env.example       # Modelo local de configuração
├── README.md
├── .gitignore
└── requirements.txt
```

## Publicação no GitHub

O repositório é público. Antes de publicar alterações, confira com `git status` que `.env` e `data/processed/sales_clean.csv` não aparecem entre os arquivos para adicionar. O `.env.example` pode ser versionado, desde que não contenha uma chave real.
