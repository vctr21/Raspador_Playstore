import argparse
import csv
import json
from pathlib import Path


def load_data(input_path: Path) -> dict:
    with input_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("JSON invalido: o conteudo raiz precisa ser um objeto.")
    if "apps" not in data or not isinstance(data["apps"], list):
        raise ValueError("JSON invalido: campo 'apps' ausente ou nao e lista.")
    return data


def to_rows(data: dict) -> list[dict]:
    query = data.get("query")
    timestamp = data.get("timestamp")
    rows = []
    for index, app in enumerate(data["apps"], start=1):
        app = app if isinstance(app, dict) else {}
        rows.append(
            {
                "posicao": index,
                "query": query,
                "timestamp": timestamp,
                "nome": app.get("nome"),
                "empresa": app.get("empresa"),
                "avaliacao": app.get("avaliacao"),
                "downloads_faixa": app.get("downloads_faixa"),
                "categoria_1": app.get("categoria_1"),
                "categoria_2": app.get("categoria_2"),
                "categorias": ", ".join(app.get("categorias", []))
                if isinstance(app.get("categorias"), list)
                else app.get("categorias"),
                "url": app.get("url"),
                "erro": app.get("erro"),
            }
        )
    return rows


def export_csv(rows: list[dict], output_path: Path) -> None:
    fieldnames = [
        "posicao",
        "query",
        "timestamp",
        "nome",
        "empresa",
        "avaliacao",
        "downloads_faixa",
        "categoria_1",
        "categoria_2",
        "categorias",
        "url",
        "erro",
    ]
    with output_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Converte o JSON do scraper em tabela CSV exportavel."
    )
    parser.add_argument(
        "input",
        help="Arquivo JSON de entrada (ex.: resultado_playstore.json).",
    )
    parser.add_argument(
        "--output",
        help="Arquivo CSV de saida (padrao: mesmo nome do JSON com .csv).",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        raise FileNotFoundError(f"Arquivo nao encontrado: {input_path}")

    output_path = Path(args.output) if args.output else input_path.with_suffix(".csv")

    data = load_data(input_path)
    rows = to_rows(data)
    export_csv(rows, output_path)

    print(f"[INFO] Linhas exportadas: {len(rows)}")
    print(f"Tabela gerada: {output_path}")


if __name__ == "__main__":
    main()
