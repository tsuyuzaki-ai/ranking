import requests
from bs4 import BeautifulSoup
import time
from urllib.parse import quote_plus, urljoin
from common import (
    get_google_sheet, setup_locale, get_date_formats, 
    determine_rice_type, determine_delivery_type, clean_product_title,
    extract_business_name, extract_kg_and_frequency, insert_data_and_set_filter, COMMON_KEYWORDS, MAX_RANK, COMMON_HEADERS
)

# --- Configuration ---
ITEMS_PER_PAGE = 45
TARGET_SHOP = "秋田県潟上市"
SHEET_NAME = "楽天"

def search_rakuten(keyword, target_shop, date_formats):
    """楽天で特定のキーワードを検索する"""
    rank = 1
    num_pages_to_scrape = (MAX_RANK + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
    current_keyword_data = []

    full_search_keyword = f"ふるさと納税 {keyword}"

    for page in range(1, num_pages_to_scrape + 1):
        if rank > MAX_RANK:
            print(f"キーワード '{keyword}': 目標順位 {MAX_RANK} に達したため、次のキーワードへ移行します。")
            break

        base_url = f"https://search.rakuten.co.jp/search/mall/{quote_plus(full_search_keyword)}/?p={page}"
        print(f"  ページ {page} を取得中 ('{keyword}')")

        try:
            res = requests.get(base_url, headers=COMMON_HEADERS, timeout=10)
            res.raise_for_status()

            soup = BeautifulSoup(res.text, "html.parser")
            items = soup.select("div.searchresultitem:not([data-card-type='cpc'])")

            if not items:
                print(f"  キーワード '{keyword}', ページ {page}: 'searchresultitem' クラスを持つ商品が見つかりませんでした。次のキーワードへ。")
                break

            items_processed_on_page = 0
            for item in items:
                if rank > MAX_RANK:
                    break

                title_elem = item.select_one("div.title--2KRhr a.title-link--3Yuev")
                shop_name_elem = item.select_one("div.content.merchant a._ellipsis")

                if not title_elem or not shop_name_elem:
                    rank += 1
                    continue

                original_product_title = title_elem.get_text(strip=True)
                extracted_shop_name_from_page = shop_name_elem.get_text(strip=True)

                if TARGET_SHOP in extracted_shop_name_from_page:
                    business_name_final = extract_business_name(original_product_title, extracted_shop_name_from_page)
                    cleaned_product_title = clean_product_title(original_product_title, ["【ふるさと納税】"])

                    product_number_link_formula = "N/A"
                    try:
                        item_url_suffix = title_elem.get('href')
                        if item_url_suffix:
                            full_item_url = urljoin(res.url, item_url_suffix)
                            
                            url_path = full_item_url.split('?')[0]
                            url_parts = url_path.strip('/').split('/')
                            
                            if url_parts:
                                product_number_text = url_parts[-1]
                                product_number_link_formula = f'=HYPERLINK("{full_item_url}", "{product_number_text}")'
                    except Exception as e:
                        print(f"    - 警告: 商品番号の取得に失敗しました ({e})")

                    keyword_link_formula = f'=HYPERLINK("https://search.rakuten.co.jp/search/mall/{quote_plus(full_search_keyword)}/","{keyword}")'

                    rice_type = determine_rice_type(cleaned_product_title)
                    delivery_type = determine_delivery_type(cleaned_product_title)

                    kg_frequency = extract_kg_and_frequency(cleaned_product_title)
                    current_keyword_data.append([
                        date_formats['year_month'],
                        date_formats['day'],
                        keyword_link_formula,
                        rank,
                        rice_type,
                        delivery_type,
                        kg_frequency,
                        business_name_final,
                        product_number_link_formula,
                        cleaned_product_title
                    ])
                    print(f"  -> 見つかりました (順位 {rank}): '{cleaned_product_title}' (ショップ: {business_name_final})")

                rank += 1
                items_processed_on_page += 1

            if items_processed_on_page == 0 and page > 1:
                print(f"  キーワード '{keyword}', ページ {page}: HTMLは取得できましたが、商品アイテムが解析できませんでした。セレクタが古くなっている可能性があります。")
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

    print(f"\n--- 楽天の検索を開始します ---")
    all_data = []

    for kw in COMMON_KEYWORDS:
        print(f"\n--- キーワード: '{kw}' の検索を開始します ---")
        keyword_data = search_rakuten(kw, TARGET_SHOP, date_formats)
        
        if keyword_data:
            all_data.extend(keyword_data)
            print(f"  キーワード '{kw}' の {len(keyword_data)} 件のデータを収集しました。")

    insert_data_and_set_filter(sheet, all_data, client, SHEET_NAME)
    print("\nすべての処理が完了しました。")

if __name__ == '__main__':
    main()