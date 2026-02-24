# Play Store Scraper (Python + Playwright)

Script para coletar apps da busca da Google Play Store e salvar os dados em JSON e CSV.

## Transparencia sobre uso de IA

- Este projeto **nao usa IA para fazer scraping**. A coleta e feita por automacao de navegador com Playwright e regras no codigo.
- Os campos extraidos (`nome`, `empresa`, `avaliacao`, `downloads_faixa`, `categorias`) sao obtidos da pagina da Play Store e podem mudar se o layout mudar.
- Este projeto pode ter sido **desenvolvido com apoio de assistente de IA** para acelerar implementacao e documentacao.
- Sempre valide os resultados antes de uso em analise, tomada de decisao ou publicacao.

## Requisitos

- Python 3.12+
- Requirements.txt

## O que e Playwright

Playwright e uma biblioteca de automacao de navegadores. Neste projeto, ele abre o Chromium em modo headless, navega pela Play Store, faz scroll na listagem e coleta os dados de cada app.

Por isso, alem de instalar a dependencia Python, tambem e necessario instalar o browser com:

```bash
python -m playwright install chromium
```

Esse comando baixa os binarios do Chromium usados pelo Playwright no seu ambiente.

## 1. Baixar o projeto

```bash
git clone <URL_DO_REPOSITORIO>
cd playstore_scraper
```

Se voce ja estiver com os arquivos locais, apenas entre na pasta do projeto.

## 2. Criar e ativar ambiente virtual (.venv)

### Linux/macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Windows (PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

## 3. Instalar dependencias

```bash
pip install -r requirements.txt
python -m playwright install chromium
```

## Uso no VS Code

## 1. Abrir a pasta

- Abra o VS Code
- Va em `File` > `Open Folder...`
- Selecione a pasta `playstore_scraper`

## 2. Selecionar o interpretador Python

- Pressione `Ctrl+Shift+P` (ou `Cmd+Shift+P` no macOS)
- Execute `Python: Select Interpreter`
- Escolha o Python da `.venv`:
  - Linux/macOS: `.venv/bin/python`
  - Windows: `.venv\\Scripts\\python.exe`

## 3. Rodar no terminal integrado

- Abra `Terminal` > `New Terminal`
- Execute:

```bash
python scraper.py "Playground de IA" --max-apps 10 --output resultado_playground_ia.json
```

Saidas geradas automaticamente:
- `resultado_playground_ia.json`
- `resultado_playground_ia.csv`

Se a venv nao estiver ativa no terminal:

### Linux/macOS

```bash
source .venv/bin/activate
```

### Windows (PowerShell)

```powershell
.venv\Scripts\Activate.ps1
```

## 4. Rodar com Debug (opcional)

- Abra `scraper.py`
- Clique em `Run and Debug`
- Selecione `Python File`

## Uso via terminal

### Sem parametros (padrao)

```bash
python scraper.py
```

Padroes:
- `query`: `playground de IA`
- `max_apps`: `10`
- `output`: `resultado_playstore.json`
- arquivos gerados: `resultado_playstore.json` e `resultado_playstore.csv`

### Com parametros

```bash
python scraper.py "Playground de IA" --max-apps 30 --output resultado_playground_ia.json
```

Exemplo para coleta maior (100 apps):

```bash
python scraper.py "Playground de IA" --max-apps 100 --output resultado_playground_ia_100.json
```

Parametros:
- `query` (posicional): termo de busca (padrao: `playground de IA`)
- `--max-apps`: maximo de apps (padrao: `10`)
- `--output`: arquivo JSON de saida (padrao: `resultado_playstore.json`)

Observacao:
- o CSV e gerado automaticamente com o mesmo nome-base do JSON
- exemplo: `--output resultado_100.json` gera `resultado_100.csv`

## Como saber se esta rodando

O script imprime logs de progresso em tempo real no terminal.

Para verificar processo em execucao:

```bash
ps aux | rg "python scraper.py|playwright"
```

Para verificar se os arquivos foram criados:

```bash
ls -lh resultado_playstore.json resultado_playstore.csv
```

## Estrutura do JSON de saida

- `query`
- `timestamp`
- `total_apps`
- `apps` (com `nome`, `empresa`, `avaliacao`, `downloads_faixa`, `categoria_1`, `categoria_2`, `categorias`, `url` ou `erro`)

Sobre categorias:
- se o app tiver mais de uma categoria, as duas primeiras sao preenchidas em `categoria_1` e `categoria_2`
- o campo `categorias` traz a lista das categorias encontradas (limitada a 2)

## Estrutura do CSV de saida

Colunas geradas:
- `posicao`
- `query`
- `timestamp`
- `nome`
- `empresa`
- `avaliacao`
- `downloads_faixa`
- `categoria_1`
- `categoria_2`
- `categorias`
- `url`
- `erro`

## Conversao manual JSON -> CSV (opcional)

O scraper ja gera CSV automaticamente. Use `json_to_table.py` apenas se quiser reconverter um JSON existente ou gerar um CSV com nome diferente.

Exemplo:

```bash
python json_to_table.py resultado_playstore.json
```

Isso gera automaticamente:

- `resultado_playstore.csv`

Para escolher o nome do CSV:

```bash
python json_to_table.py resultado_playstore.json --output tabela_apps.csv
```

O CSV pode ser aberto/importado no Excel, Google Sheets ou LibreOffice.

## Troubleshooting

### `ModuleNotFoundError: No module named 'playwright'`

Ative a venv e reinstale dependencias:

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### `argument --output: expected one argument`

Passe o valor de `--output` na mesma linha:

```bash
python scraper.py "Playground de IA" --max-apps 30 --output resultado_playground_ia.json
```

Opcionalmente, use com `=`:

```bash
python scraper.py "Playground de IA" --max-apps=30 --output=resultado_playground_ia.json
```

### `resultado_playground_ia.json: comando nao encontrado`

O comando foi quebrado em duas linhas sem continuidade. Execute em uma unica linha.

### `EACCES: permission denied, mkdir ~/.cache/ms-playwright`

O Playwright precisa gravar em `~/.cache/ms-playwright`. Rode a instalacao com as permissoes corretas no seu ambiente.
