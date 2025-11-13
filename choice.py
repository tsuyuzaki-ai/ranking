import requests
from bs4 import BeautifulSoup
import time
import re
from urllib.parse import quote_plus, urljoin
from common import (
    get_google_sheet, setup_locale, get_date_formats, 
    determine_rice_type, determine_delivery_type, clean_product_title,
    extract_business_name, extract_kg_and_frequency, insert_data_and_set_filter, COMMON_KEYWORDS, MAX_RANK, COMMON_HEADERS
)

# --- Configuration ---
ITEMS_PER_PAGE = 30
TARGET_SHOP = "秋田県 潟上市"
SHEET_NAME = "チョイス"
BASE_SEARCH_URL = "https://www.furusato-tax.jp/search?q={}&header=1&target=1&sst=B&page={}"

def search_choice(keyword, target_shop, date_formats):
    """チョイスで特定のキーワードを検索する"""
    rank = 1
    num_pages_to_scrape = (MAX_RANK + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
    current_keyword_data = []

    for page in range(1, num_pages_to_scrape + 1):
        if rank > MAX_RANK:
            print(f"キーワード '{keyword}': 目標順位 {MAX_RANK} に達したため、次のキーワードへ移行します。")
            break
        
        url = BASE_SEARCH_URL.format(quote_plus(keyword), page)
        print(f"  ページ {page} を取得中 ('{keyword}')")

        try:
            res = requests.get(url, headers=COMMON_HEADERS, timeout=10)
            res.raise_for_status()

            soup = BeautifulSoup(res.text, "html.parser")
            items = soup.select("li.grid__block.normal-product.search-result-card")

            if not items:
                print(f"  キーワード '{keyword}', ページ {page}: 商品が見つかりませんでした。次のキーワードへ。")
                break

            items_processed_on_page = 0
            for item in items:
                if rank > MAX_RANK:
                    break
                
                title_elem = item.select_one(".card-product__title")
                original_product_title = title_elem.get_text(strip=True) if title_elem else "不明"

                business_name_final = extract_business_name(original_product_title)

                city_name_elem = item.select_one(".card-product__city span")
                city_name = city_name_elem.get_text(strip=True) if city_name_elem else "不明"

                if TARGET_SHOP in city_name:
                    
                    product_number_elem = item.select_one(".card-product__code")
                    product_number_text = product_number_elem.get_text(strip=True).replace("【管理番号】", "").strip() if product_number_elem else "N/A"
                    
                    item_url_elem = item.select_one(".card-product__link")
                    item_url = urljoin(url, item_url_elem.get('href')) if item_url_elem and item_url_elem.get('href') else "N/A"
                    product_number_link_formula = f'=HYPERLINK("{item_url}", "{product_number_text}")'
                    
                    cleaned_product_title = clean_product_title(original_product_title, ["　/ …"])
                    
                    rice_type = determine_rice_type(original_product_title)
                    delivery_type = determine_delivery_type(original_product_title)
                    
                    keyword_link_formula = f'=HYPERLINK("https://www.furusato-tax.jp/search?q={quote_plus(keyword)}","{keyword}")'

                    kg_frequency = extract_kg_and_frequency(cleaned_product_title)
                    current_keyword_data.append([
                        date_formats['year_month'], date_formats['day'], keyword_link_formula, rank,
                        rice_type,
                        delivery_type,
                        kg_frequency,
                        business_name_final,
                        product_number_link_formula,
                        cleaned_product_title
                    ])
                    print(f"  -> 見つかりました (順位 {rank}): '{cleaned_product_title}' (自治体: {city_name}, 事業者: {business_name_final})")

                rank += 1
                items_processed_on_page += 1

            if items_processed_on_page == 0 and page > 1:
                print(f"  キーワード '{keyword}', ページ {page}: HTMLは取得できませんでしたが、商品アイテムが解析できませんでした。セレクタが古くなっている可能性があります。")
                break

        except requests.exceptions.RequestException as e:
            print(f"  ネットワークエラーまたはHTTPリクエストエラー（キーワード: '{keyword}', ページ: {page}）: {e}")
            break
        except Exception as e:
            print(f"  予期せぬエラー（キーワード: '{keyword}', ページ: {page}）: {e}")
            break

        time.sleep(1.5)

    return current_keyword_data

def main():
    """メイン処理"""
    sheet, client = get_google_sheet(SHEET_NAME)
    setup_locale()
    date_formats = get_date_formats()

    print(f"\n--- チョイスの検索を開始します ---")
    all_data = []

    for kw in COMMON_KEYWORDS:
        print(f"\n--- キーワード: '{kw}' の検索を開始します ---")
        keyword_data = search_choice(kw, TARGET_SHOP, date_formats)
        
        if keyword_data:
            all_data.extend(keyword_data)
            print(f"  キーワード '{kw}' の {len(keyword_data)} 件のデータを収集しました。")

    insert_data_and_set_filter(sheet, all_data, client, SHEET_NAME)
    print("\nすべての処理が完了しました。")

if __name__ == '__main__':
    main()