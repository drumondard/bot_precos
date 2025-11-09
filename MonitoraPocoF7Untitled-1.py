import requests
from bs4 import BeautifulSoup
from datetime import datetime
import cloudscraper
import time
import csv
import os
import matplotlib.pyplot as plt

# === CONFIGURAÇÕES ===
TELEGRAM_BOT_TOKEN = "8260757910:AAHVBoCdbGeHObG1ja_m1LH1E5WS4P-63jM"
TELEGRAM_CHAT_ID = "835299059"
LIMITE_PRECO = 3000.00
HISTORICO_CSV = "c:/Users/Alexandre/Downloads/prices_history_poco_f7.csv"
GRAFICO_PATH = "c:/Users/Alexandre/Downloads/precos_poco_f7.png"

URLS = {
    "Magalu": "https://www.magazineluiza.com.br/busca/poco+f7+512/?filters=armazenamento-interno---512gb",
    "Mercado Livre": "https://lista.mercadolivre.com.br/poco-f7",
    "Shopee": "https://shopee.com.br/search?keyword=Poco-F",
    "Kabum": "https://www.kabum.com.br/busca/Poco-F7-512gb",
    "Amazon": "https://www.amazon.com.br/s?k=poco+f7+512gb",
    "Ponto": "https://www.pontofrio.com.br/busca/poco-f7",
}

SELECTORS = {
    "magazineluiza.com.br": "p[data-testid='price-value']",
    "mercadolivre.com.br": "span.andes-money-amount__fraction, span.price-tag-fraction",
    "kabum.com.br": "span.sc-d79c9c3f-0",
    "amazon.com.br": "span.a-price-whole",
    "pontofrio.com.br": "span.price__SalesPrice-ej7lo9-2"
}

# === FUNÇÕES ===
def send_telegram_message(message: str):
    """Envia mensagem ao Telegram"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"}
    try:
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        print(f"Erro ao enviar mensagem ao Telegram: {e}")

def send_telegram_photo(image_path: str, caption: str = ""):
    """Envia imagem ao Telegram"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
    try:
        with open(image_path, "rb") as photo:
            files = {"photo": photo}
            data = {"chat_id": TELEGRAM_CHAT_ID, "caption": caption, "parse_mode": "HTML"}
            requests.post(url, files=files, data=data, timeout=10)
    except Exception as e:
        print(f"Erro ao enviar imagem ao Telegram: {e}")

def extract_price(text):
    try:
        clean = text.replace("R$", "").replace(".", "").replace(",", ".").strip()
        return float("".join([c for c in clean if c.isdigit() or c == "."]))
    except:
        return None

def fetch_price_generic(url: str):
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        r = requests.get(url, headers=headers, timeout=20)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")

        for domain, selector in SELECTORS.items():
            if domain in url:
                element = soup.select_one(selector)
                if element:
                    return extract_price(element.get_text())

        import re
        text = soup.get_text()
        matches = re.findall(r"R\$\s?\d{1,3}(?:\.\d{3})*,\d{2}", text)
        if matches:
            return extract_price(matches[0])
        return None
    except Exception as e:
        print(f"⚠️ Erro ao buscar {url}: {e}")
        return None

def fetch_price_shopee(keyword="poco f7 512"):
    try:
        scraper = cloudscraper.create_scraper(browser={"browser": "chrome", "platform": "windows", "mobile": False})
        api_url = f"https://shopee.com.br/api/v4/search/search_items?by=relevancy&keyword={keyword}&limit=20&newest=0&order=desc&page_type=search"
        r = scraper.get(api_url, timeout=20)
        r.raise_for_status()
        data = r.json()

        items = data.get("items", [])
        if not items:
            return None

        prices = [i["item_basic"]["price"] / 100000 for i in items if i["item_basic"]["price"] > 0]
        return min(prices) if prices else None
    except Exception as e:
        print(f"⚠️ Erro Shopee: {e}")
        return None

def carregar_historico():
    historico = {}
    if os.path.exists(HISTORICO_CSV):
        with open(HISTORICO_CSV, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                historico[row["loja"]] = float(row["preco"])
    return historico

def salvar_historico_completo(registros):
    """Acrescenta linha no CSV com data, loja e preço"""
    existe = os.path.exists(HISTORICO_CSV)
    with open(HISTORICO_CSV, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["data", "loja", "preco"])
        if not existe:
            writer.writeheader()
        for loja, preco in registros.items():
            writer.writerow({"data": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "loja": loja, "preco": preco})

def gerar_grafico_tendencia(csv_path=HISTORICO_CSV, output_path=GRAFICO_PATH):
    """Gera gráfico com histórico de preços"""
    if not os.path.exists(csv_path):
        return
    lojas = {}
    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            loja = row["loja"]
            if loja not in lojas:
                lojas[loja] = {"x": [], "y": []}
            lojas[loja]["x"].append(datetime.strptime(row["data"], "%Y-%m-%d %H:%M:%S"))
            lojas[loja]["y"].append(float(row["preco"]))

    plt.figure(figsize=(10, 6))
    for loja, dados in lojas.items():
        plt.plot(dados["x"], dados["y"], marker="o", label=loja)

    plt.title("Tendência de Preços - Poco F7 512GB")
    plt.xlabel("Data/Hora")
    plt.ylabel("Preço (R$)")
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()

# === EXECUÇÃO PRINCIPAL ===
print("=== MONITOR DE PREÇOS POCO F7 ===")

agora = datetime.now().strftime("%H:%M %d/%m/%Y")
msg_inicio = f"📅 <b>Nova leitura</b>\n🕒 {agora}"
print(msg_inicio)
send_telegram_message(msg_inicio)

historico_antigo = carregar_historico()
historico_novo = {}

for loja, url in URLS.items():
    print(f"\n🔎 Verificando: {loja} -> {url}")

    if "shopee.com.br" in url:
        preco = fetch_price_shopee()
    else:
        preco = fetch_price_generic(url)

    if preco:
        historico_novo[loja] = preco
        preco_antigo = historico_antigo.get(loja)

        if preco_antigo is None:
            print(f"💰 {loja}: R$ {preco:.2f} (primeiro registro)")
            send_telegram_message(f"💰 <b>{loja}</b>: R$ {preco:.2f}\n🔗 {url}")
        elif preco < preco_antigo:
            diferenca = preco_antigo - preco
            print(f"🔻 {loja}: caiu de R$ {preco_antigo:.2f} → R$ {preco:.2f}")
            send_telegram_message(
                f"🔻 <b>Preço caiu!</b>\n<b>{loja}</b>: R$ {preco:.2f} (↓ {diferenca:.2f})\n🔗 {url}"
            )
        elif preco > preco_antigo:
            diferenca = preco - preco_antigo
            print(f"🔺 {loja}: subiu de R$ {preco_antigo:.2f} → R$ {preco:.2f}")
            send_telegram_message(
                f"🔺 <b>Preço subiu</b>\n<b>{loja}</b>: R$ {preco:.2f} (↑ {diferenca:.2f})\n🔗 {url}"
            )
        else:
            print(f"🟡 {loja}: preço estável em R$ {preco:.2f}")
    else:
        print(f"❌ Preço não encontrado na {loja}.")

    time.sleep(3)

# Salvar histórico completo
salvar_historico_completo(historico_novo)

# Gerar gráfico
gerar_grafico_tendencia()
send_telegram_photo(GRAFICO_PATH, caption="📈 Tendência de preços atualizada")

print("\n✅ Execução finalizada.")
send_telegram_message("✅ Execução finalizada.")
