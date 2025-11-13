import requests
from bs4 import BeautifulSoup
import time
import re
from urllib.parse import quote_plus
from common import (
    get_google_sheet, setup_locale, get_date_formats, 
    determine_rice_type, determine_delivery_type, clean_product_title,
    extract_business_name, extract_kg_and_frequency, insert_data_and_set_filter, COMMON_KEYWORDS, MAX_RANK, COMMON_HEADERS
)

# --- Configuration ---
ITEMS_PER_PAGE = 40  # JALふるさと納税は1ページ40件
TARGET_SHOP = "秋田県潟上市"
SHEET_NAME = "JAL" # シート名を変更

def search_jal(keyword, target_shop, date_formats):
    """JALで特定のキーワードを検索する"""
    rank = 1
    num_pages_to_scrape = (MAX_RANK + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
    current_keyword_data = []

    for page in range(1, num_pages_to_scrape + 1):
        if rank > MAX_RANK:
            print(f"キーワード '{keyword}': 目標順位 {MAX_RANK} に達したため、次のキーワードへ移行します。")
            break
        
        offset = (page - 1) * ITEMS_PER_PAGE
        url = f"https://furusato.jal.co.jp/goods/?w={quote_plus(keyword)}&limit={ITEMS_PER_PAGE}&start={offset}"
            
        print(f"  ページ {page} を取得中 ('{keyword}')")

        try:
            res = requests.get(url, headers=COMMON_HEADERS, timeout=10)
            res.raise_for_status()

            soup = BeautifulSoup(res.text, "html.parser")
            items = soup.select("ul.category_list.flex > li")
            filtered_items = [item for item in items if not item.select_one(".c-badge--pr")]

            if not filtered_items:
                print(f"  キーワード '{keyword}', ページ {page}: 商品が見つかりませんでした。次のキーワードへ。")
                break

            items_processed_on_page = 0
            for item in filtered_items:
                if rank > MAX_RANK:
                    break

                title_elem = item.select_one(".comBox01_text .name")
                city_name_elem = item.select_one(".comBox01_text .city")
                url_elem = item.select_one("a.comBox01")
                
                original_product_title = title_elem.get_text(strip=True) if title_elem else "不明"
                city_name = city_name_elem.get_text(strip=True) if city_name_elem else "不明"
                item_url = "N/A"
                product_number_text = "N/A"

                if url_elem:
                    onclick_attr = url_elem.get('onclick')
                    if onclick_attr:
                        match = re.search(r"setEventClickItem\(event, '(.+?)', '(.+?)', '(.+?)'\);", onclick_attr)
                        if match:
                            item_url = match.group(1).replace('https://furusato.jal.co.jp', 'https://furusato.jal.co.jp')
                            product_number_text = match.group(2)
                            original_product_title = match.group(3)

                if TARGET_SHOP == city_name:
                    
                    business_name_final = extract_business_name(original_product_title)
                    cleaned_product_title = clean_product_title(original_product_title)
                    
                    product_number_link_formula = f'=HYPERLINK("{item_url}", "{product_number_text}")'
                    
                    rice_type = determine_rice_type(cleaned_product_title)
                    delivery_type = determine_delivery_type(cleaned_product_title)
                    
                    keyword_link_formula = f'=HYPERLINK("https://furusato.jal.co.jp/goods/?w={quote_plus(keyword)}","{keyword}")'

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
                    print(f"  -> 見つかりました (順位 {rank}): '{cleaned_product_title}' (事業者: {business_name_final})")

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

    print(f"\n--- JALの検索を開始します ---")
    all_data = []

    for kw in COMMON_KEYWORDS:
        print(f"\n--- キーワード: '{kw}' の検索を開始します ---")
        keyword_data = search_jal(kw, TARGET_SHOP, date_formats)
        
        if keyword_data:
            all_data.extend(keyword_data)
            print(f"  キーワード '{kw}' の {len(keyword_data)} 件のデータを収集しました。")

    insert_data_and_set_filter(sheet, all_data, client, SHEET_NAME)
    print("\nすべての処理が完了しました。")

if __name__ == '__main__':
    main()