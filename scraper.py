import asyncio
import argparse
import csv
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

from playwright.async_api import async_playwright


BASE_URL = "https://play.google.com/store/search?q={query}&c=apps&hl=pt_BR&gl=BR"


def clean(text):
    if not text:
        return None
    return re.sub(r"\s+", " ", text).strip()


async def extract_categories(app_page, max_categories: int = 2):
    categories = await app_page.evaluate(
        """() => {
            const normalize = (text) => (text || "").replace(/\\s+/g, " ").trim();
            const pushUnique = (list, value) => {
                const v = normalize(value);
                if (!v) return;
                const blocked = new Set([
                    "crianças",
                    "criancas",
                    "todos",
                    "todos 10+",
                    "adolescentes",
                    "adulto",
                    "mature 17+",
                    "everyone",
                    "everyone 10+",
                    "teen",
                ]);
                if (blocked.has(v.toLowerCase())) return;
                if (!list.some((item) => item.toLowerCase() === v.toLowerCase())) {
                    list.push(v);
                }
            };

            const found = [];

            // 1) Categorias visiveis no DOM
            const categoryLinks = document.querySelectorAll('a[href*="/store/apps/category/"]');
            for (const link of categoryLinks) {
                pushUnique(found, link.textContent);
            }

            // 2) JSON-LD (fallback)
            const jsonLd = Array.from(document.querySelectorAll('script[type="application/ld+json"]'));
            for (const script of jsonLd) {
                try {
                    const parsed = JSON.parse(script.textContent || "{}");
                    const items = Array.isArray(parsed) ? parsed : [parsed];
                    for (const item of items) {
                        if (!item || typeof item !== "object") continue;
                        const candidate = item.applicationCategory || item.genre;
                        if (Array.isArray(candidate)) {
                            for (const value of candidate) pushUnique(found, value);
                        } else {
                            pushUnique(found, candidate);
                        }
                    }
                } catch (_) {}
            }

            return found;
        }"""
    )

    if not categories:
        return []
    return [clean(category) for category in categories if clean(category)][:max_categories]


async def extract_downloads(app_page):
    # Tenta primeiro dados estruturados e contexto semantico antes de fallback textual.
    value = await app_page.evaluate(
        """() => {
            const normalize = (text) => (text || "").replace(/\\s+/g, " ").trim();
            const formatCount = (raw) => {
                const digits = String(raw || "").replace(/\\D/g, "");
                if (!digits) return null;
                return `${Number(digits).toLocaleString("pt-BR")}+`;
            };

            // 1) JSON-LD / scripts estruturados
            const jsonLd = Array.from(document.querySelectorAll('script[type="application/ld+json"]'));
            for (const script of jsonLd) {
                try {
                    const parsed = JSON.parse(script.textContent || "{}");
                    const items = Array.isArray(parsed) ? parsed : [parsed];
                    for (const item of items) {
                        if (!item || typeof item !== "object") continue;
                        if (item.numDownloads) {
                            const formatted = formatCount(item.numDownloads);
                            if (formatted) return formatted;
                        }
                        if (item.interactionCount && typeof item.interactionCount === "string") {
                            const matched = item.interactionCount.match(/Users:\\s*(\\d+)/i);
                            if (matched) {
                                const formatted = formatCount(matched[1]);
                                if (formatted) return formatted;
                            }
                        }
                    }
                } catch (_) {}
            }

            // 2) Procura rotulo "Downloads/Instalacoes" e valor proximo
            const labelRe = /^(Downloads|Instalações|Instalacoes|Installs)$/i;
            const valueRe = /(\\d{2,}[\\d.,]*\\+|\\d+\\s*(mil|mi|milhão|milhoes|milhões|bilhão|bilhoes|bilhões)\\+)/i;
            const all = Array.from(document.querySelectorAll("span, div"));

            for (const el of all) {
                const text = normalize(el.textContent);
                if (!labelRe.test(text)) continue;

                let current = el;
                for (let depth = 0; depth < 3 && current; depth++) {
                    const candidates = normalize(current.parentElement ? current.parentElement.innerText : "");
                    for (const line of candidates.split("\\n")) {
                        const lineText = normalize(line);
                        const matched = lineText.match(valueRe);
                        if (matched) return matched[1];
                    }
                    current = current.parentElement;
                }
            }

            return null;
        }"""
    )

    if value:
        return clean(value)

    # 3) Fallback geral (regex mais estrita para evitar valores como "4+" de faixa etaria)
    content = await app_page.content()
    match = re.search(
        r"(\\d{2,}[\\d.,]*\\+|\\d+\\s*(mil|mi|milhão|milhoes|milhões|bilhão|bilhoes|bilhões)\\+)",
        content,
        re.IGNORECASE,
    )
    if match:
        return clean(match.group(1))
    return None


async def scrape_playstore(query: str, max_apps: int = 10):
    url = BASE_URL.format(query=quote_plus(query))
    print(f"[INFO] Iniciando busca: '{query}' | max_apps={max_apps}", flush=True)

    async with async_playwright() as p:
        print("[INFO] Abrindo navegador Chromium...", flush=True)
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(locale="pt-BR")
        page = await context.new_page()

        print(f"[INFO] Acessando página de busca: {url}", flush=True)
        await page.goto(url, wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)

        # Scroll para carregar mais apps
        print("[INFO] Carregando resultados com scroll...", flush=True)
        for i in range(10):
            await page.mouse.wheel(0, 3000)
            await page.wait_for_timeout(800)
            if (i + 1) % 2 == 0:
                print(f"[INFO] Scroll {i + 1}/10 concluído", flush=True)

        links = await page.eval_on_selector_all(
            'a[href^="/store/apps/details?id="]',
            "elements => Array.from(new Set(elements.map(e => e.getAttribute('href'))))"
        )

        app_urls = []
        for link in links:
            if link and "details?id=" in link:
                full_url = "https://play.google.com" + link.split("&")[0]
                app_urls.append(full_url)
            if len(app_urls) >= max_apps:
                break

        print(f"[INFO] Apps encontrados para processamento: {len(app_urls)}", flush=True)
        results = []

        for idx, app_url in enumerate(app_urls, start=1):
            print(f"[INFO] Processando app {idx}/{len(app_urls)}: {app_url}", flush=True)
            app_page = await context.new_page()
            try:
                await app_page.goto(app_url + "&hl=pt_BR&gl=BR", wait_until="domcontentloaded")
                await app_page.wait_for_timeout(1000)

                # Nome
                name = clean(await app_page.locator("h1").first.text_content())

                # Empresa
                dev_locator = app_page.locator('a[href^="/store/apps/dev"], a[href*="developer?id="]').first
                developer = None
                if await dev_locator.count() > 0:
                    developer = clean(await dev_locator.text_content())

                # Avaliação
                rating = None
                rating_block = app_page.locator('div[aria-label*="estrelas"], div[aria-label*="stars"]').first
                if await rating_block.count() > 0:
                    aria = await rating_block.get_attribute("aria-label")
                    if aria:
                        match = re.search(r"([0-9]+[.,][0-9]+)", aria)
                        if match:
                            rating = float(match.group(1).replace(",", "."))

                # Downloads (faixa)
                downloads = await extract_downloads(app_page)
                categories = await extract_categories(app_page, max_categories=2)

                results.append({
                    "nome": name,
                    "empresa": developer,
                    "avaliacao": rating,
                    "downloads_faixa": downloads,
                    "categorias": categories,
                    "categoria_1": categories[0] if len(categories) > 0 else None,
                    "categoria_2": categories[1] if len(categories) > 1 else None,
                    "url": app_url
                })
                print(f"[INFO] App {idx}/{len(app_urls)} processado com sucesso", flush=True)

            except Exception as e:
                results.append({
                    "url": app_url,
                    "erro": str(e)
                })
                print(f"[WARN] Falha no app {idx}/{len(app_urls)}: {e}", flush=True)
            finally:
                await app_page.close()

        await browser.close()
        print("[INFO] Navegador encerrado", flush=True)

        return {
            "query": query,
            "timestamp": datetime.utcnow().isoformat(),
            "total_apps": len(results),
            "apps": results
        }


async def main():
    parser = argparse.ArgumentParser(description="Scraper da Play Store usando Playwright.")
    parser.add_argument(
        "query",
        nargs="?",
        default="playground de IA",
        help="Termo de busca na Play Store (padrão: 'playground de IA').",
    )
    parser.add_argument(
        "--max-apps",
        type=int,
        default=10,
        help="Quantidade máxima de apps para processar (padrão: 10).",
    )
    parser.add_argument(
        "--output",
        default="resultado_playstore.json",
        help="Arquivo de saída JSON (padrão: resultado_playstore.json).",
    )
    args = parser.parse_args()

    data = await scrape_playstore(query=args.query, max_apps=args.max_apps)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    output_csv = Path(args.output).with_suffix(".csv")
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
    with open(output_csv, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for index, app in enumerate(data.get("apps", []), start=1):
            app = app if isinstance(app, dict) else {}
            writer.writerow(
                {
                    "posicao": index,
                    "query": data.get("query"),
                    "timestamp": data.get("timestamp"),
                    "nome": app.get("nome"),
                    "empresa": app.get("empresa"),
                    "avaliacao": app.get("avaliacao"),
                    "downloads_faixa": app.get("downloads_faixa"),
                    "categoria_1": app.get("categoria_1"),
                    "categoria_2": app.get("categoria_2"),
                    "categorias": ", ".join(app.get("categorias", [])) if isinstance(app.get("categorias"), list) else app.get("categorias"),
                    "url": app.get("url"),
                    "erro": app.get("erro"),
                }
            )

    print(f"[INFO] Total de apps coletados: {data['total_apps']}", flush=True)
    print(f"Arquivo gerado: {args.output}")
    print(f"Tabela gerada: {output_csv}")


if __name__ == "__main__":
    asyncio.run(main())
