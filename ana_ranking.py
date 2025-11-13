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
TARGET_SHOP = "秋田県 潟上市"  # スペースを追加
SHEET_NAME = "ANAランキング"

# ANAのランキングURL
RANKING_URLS = {
    "米・雑穀ランキング": "https://furusato.ana.co.jp/donation/goods/ranking.aspx?search=x&m_tree=20&term=w&s=-count",
    "定期便ランキング": "https://furusato.ana.co.jp/donation/goods/ranking.aspx?search=x&m_tree=22&term=w&s=-count"
}

def scrape_ana_ranking():
    """ANAランキングページのスクレイピングを実行する"""
    sheet, client = get_google_sheet(SHEET_NAME)
    setup_locale()
    date_formats = get_date_formats()

    print(f"\n--- ANAランキングページの検索を開始します ---")
    all_ranking_data = []

    for ranking_name, ranking_url in RANKING_URLS.items():
        print(f"\n--- {ranking_name}の検索を開始します ---")
        current_ranking_data = []

        try:
            res = requests.get(ranking_url, headers=COMMON_HEADERS, timeout=10)
            res.raise_for_status()
            soup = BeautifulSoup(res.text, "html.parser")
            
            # ランキングアイテムを取得
            items = soup.select("ul.block-ranking-r--items li dl")
            
            if not items:
                print(f"  {ranking_name}に商品が見つかりませんでした。")
                continue

            # 1位のショップ名を取得
            first_item = items[0] if items else None
            first_shop_name = "不明"
            if first_item:
                shop_name_elem = first_item.select_one("div.block-ranking-r--category-infos-name")
                if shop_name_elem:
                    first_shop_name = shop_name_elem.get_text(strip=True)

            # スクリーンショットを撮るロジック（ANAランキングでは無効化）
            # take_screenshot_if_first_place(first_shop_name, TARGET_SHOP, ranking_url)

            for item in items:
                # 順位を取得
                rank_elem = item.select_one("div.block-ranking-r--rank")
                rank = 0
                if rank_elem:
                    rank_text = rank_elem.get_text(strip=True)
                    try:
                        rank = int(rank_text)
                    except ValueError:
                        continue

                if rank > MAX_RANK or rank == 0:
                    continue

                # ショップ名を取得
                shop_name_elem = item.select_one("div.block-ranking-r--category-infos-name")
                extracted_shop_name = shop_name_elem.get_text(strip=True) if shop_name_elem else "不明"
                
                if TARGET_SHOP in extracted_shop_name:
                    # 商品名を取得
                    title_elem = item.select_one("a.js-enhanced-ecommerce-goods-name")
                    original_product_title = title_elem.get_text(strip=True) if title_elem else "不明"

                    business_name_final = extract_business_name(original_product_title, extracted_shop_name)

                    # 商品URLを取得
                    product_number_link_formula = "N/A"
                    if title_elem and title_elem.get('href'):
                        item_url_suffix = title_elem.get('href')
                        full_item_url = urljoin(res.url, item_url_suffix)
                        # URLから商品番号を抽出
                        url_parts = full_item_url.strip('/').split('/')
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

        all_ranking_data.extend(current_ranking_data)
        print(f"  {ranking_name}で {len(current_ranking_data)} 件のデータを収集しました。")

    insert_data_and_set_filter(sheet, all_ranking_data, client, SHEET_NAME)
    print(f"\nANAランキングページのスクレイピングが完了しました。合計 {len(all_ranking_data)} 件のデータを収集しました。")

# --- Main script entry point ---
if __name__ == '__main__':
    scrape_ana_ranking()
    print("\nすべてのスクリプト処理が完了しました。")
