import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import time
from common import (
    get_google_sheet, setup_locale, get_date_formats, 
    determine_rice_type, determine_delivery_type, clean_product_title,
    extract_business_name, extract_kg_and_frequency, insert_data_and_set_filter,
    take_screenshot_if_first_place, COMMON_KEYWORDS,
    MAX_RANK, SPREADSHEET_ID, COMMON_HEADERS
)

# --- Configuration ---
ITEMS_PER_PAGE = 45
TARGET_SHOP = "秋田県潟上市"
SHEET_NAME = "楽天ランキング"
RANKING_PAGE_URLS = {
    "総合ランキング": "https://event.rakuten.co.jp/furusato/ranking/",
    "米・雑穀ランキング": "https://event.rakuten.co.jp/furusato/ranking/rice/"
}

def scrape_single_ranking_page(ranking_name, ranking_url, current_ranking_data, date_formats):
    """単一のランキングページのスクレイピングを実行する"""
    try:
        print(f"\n--- {ranking_name}の検索を開始します ---")
        res = requests.get(ranking_url, headers=COMMON_HEADERS, timeout=10)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")
        items = soup.select("li.ri-item")

        if not items:
            print(f"  {ranking_name}に商品が見つかりませんでした。")
            return

        first_item_shop_name = items[0].select_one("div.ri-item__shopName").get_text(strip=True) if items else "不明"

        # スクリーンショットを撮るロジック（両方のランキングで1位の場合）
        take_screenshot_if_first_place(first_item_shop_name, TARGET_SHOP, ranking_url)

        for item in items:
            rank_elem = item.select_one("p.ri-item__rank span.ru-ff-roboto")
            rank = int(rank_elem.get_text(strip=True)) if rank_elem else 0

            if rank > MAX_RANK:
                break

            shop_name_elem = item.select_one("div.ri-item__shopName")
            extracted_shop_name = shop_name_elem.get_text(strip=True) if shop_name_elem else "不明"
            
            if TARGET_SHOP in extracted_shop_name:
                title_elem = item.select_one("p.ri-item__name")
                original_product_title = title_elem.get_text(strip=True) if title_elem else "不明"

                business_name_final = extract_business_name(original_product_title, extracted_shop_name)

                product_number_link_formula = "N/A"
                item_url_elem = item.select_one("a.ri-item__nameLink")
                if item_url_elem:
                    item_url_suffix = item_url_elem.get('href')
                    full_item_url = urljoin(res.url, item_url_suffix)
                    url_path = full_item_url.split('?')[0]
                    url_parts = url_path.strip('/').split('/')
                    if len(url_parts) >= 2:
                        product_number_text = url_parts[-1]
                        product_number_link_formula = f'=HYPERLINK("{full_item_url}", "{product_number_text}")'
                
                cleaned_product_title = clean_product_title(original_product_title, ["【不明】"])

                rice_type = determine_rice_type(cleaned_product_title)
                delivery_type = determine_delivery_type(cleaned_product_title)
                
                ranking_link_formula = f'=HYPERLINK("{ranking_url}", "{ranking_name}")'

                kg_frequency = extract_kg_and_frequency(cleaned_product_title)
                current_ranking_data.append([
                    date_formats['year_month'], date_formats['day'], ranking_link_formula, rank,
                    rice_type,
                    delivery_type,
                    kg_frequency,
                    business_name_final,
                    product_number_link_formula,
                    cleaned_product_title
                ])
                print(f"  -> 見つかりました (順位 {rank}): '{cleaned_product_title}' (ショップ: {business_name_final})")
    
    except requests.exceptions.RequestException as e:
        print(f"  {ranking_name}でネットワークエラーまたはHTTPリクエストエラーが発生しました: {e}")
    except Exception as e:
        print(f"  {ranking_name}で予期せぬエラーが発生しました: {e}")

def scrape_ranking_page():
    """複数のランキングページのスクレイピングを実行する"""
    sheet, client = get_google_sheet(SHEET_NAME)
    setup_locale()
    date_formats = get_date_formats()

    print(f"\n--- 楽天ランキングページの検索を開始します ---")
    current_ranking_data = []

    # 各ランキングページを処理
    for ranking_name, ranking_url in RANKING_PAGE_URLS.items():
        scrape_single_ranking_page(ranking_name, ranking_url, current_ranking_data, date_formats)

    insert_data_and_set_filter(sheet, current_ranking_data, client, SHEET_NAME)
    print("ランキングページのスクレイピングが完了しました。")

# --- Main script entry point ---
if __name__ == '__main__':
    scrape_ranking_page()
    print("\nすべてのスクリプト処理が完了しました。")