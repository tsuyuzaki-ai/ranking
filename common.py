import requests
from bs4 import BeautifulSoup
import time
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime
from urllib.parse import quote_plus, urljoin
import locale
import re
import os

# --- 共通設定 ---

# 共通の検索キーワード
COMMON_KEYWORDS = [
    "米",
    "無洗米",
    "米 定期便",
    "無洗米 定期便"
]

# 共通の設定
MAX_RANK = 100
SPREADSHEET_ID = "1-taEugyhbEwneKps1pepB432BaWCKDYmmM_EwWn_dZo"
CREDENTIALS_PATH = "/Users/nj-cmd11/furusato_scripts/credentials.json"

# 共通のヘッダー
COMMON_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

# ヘッダー行の定義
HEADER_ROW = ["年月", "日付", "検索キーワード", "順位",
              "精米", "お届け", "kg × 回数", "事業者名", "商品番号", "商品名"]

# --- Google Sheets認証 ---
def get_google_sheet(sheet_name):
    """指定されたシート名でスプレッドシートに接続する"""
    try:
        scope = ["https://spreadsheets.google.com/feeds",
                 "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_PATH, scope)
        client = gspread.authorize(creds)
        sheet = client.open_by_key(SPREADSHEET_ID).worksheet(sheet_name)
        
        if not sheet.row_values(1):
            # ヘッダー行を追加
            sheet.append_row(HEADER_ROW)
            sheet.format('A1:I1', {'backgroundColor': {
                             'red': 200/255, 'green': 218/255, 'blue': 248/255}})
            print(f"シート '{sheet_name}' にヘッダー行を追加し、書式設定しました。")
        else:
            print(f"シート '{sheet_name}' の既存ヘッダー行を検出しました。")        

        print(f"シート '{sheet_name}' に接続しました。")
        return sheet, client
    except Exception as e:
        print(f"Google Sheetsへの接続に失敗しました: {e}")
        print("credentials.jsonが正しいか、スプレッドシートへの共有設定がされているか確認してください。")
        exit()

# --- ロケール設定 ---
def setup_locale():
    """日本語ロケールを設定する"""
    try:
        locale.setlocale(locale.LC_TIME, 'ja_JP.UTF-8')
    except locale.Error:
        try:
            locale.setlocale(locale.LC_TIME, 'ja_JP')
        except locale.Error:
            print("警告: 日本語ロケールの設定に失敗しました。曜日が英語になる可能性があります。")

# --- 日付フォーマット ---
def get_date_formats():
    """現在の日付をフォーマットして返す"""
    now = datetime.now()
    return {
        'year_month': now.strftime("%Y年%m月"),
        'day': now.strftime("%d日(%a)")
    }

# --- 商品タイプ判定 ---
def determine_rice_type(product_title):
    """商品タイトルから精米タイプを判定する"""
    if "無洗" in product_title:
        return "無洗米"
    elif "玄米" in product_title:
        return "玄米"
    else:
        return "白米"

def determine_delivery_type(product_title):
    """商品タイトルからお届けタイプを判定する"""
    return "定期便" if "定期" in product_title else "単品"

# --- 商品タイトルのクリーニング ---
def clean_product_title(title, remove_patterns=None):
    """商品タイトルをクリーニングする"""
    if remove_patterns is None:
        remove_patterns = ["【不明】", "　/ …"]
    
    cleaned = title
    for pattern in remove_patterns:
        cleaned = cleaned.replace(pattern, "")
    
    # 【】で囲まれた部分を削除
    cleaned = re.sub(r'【.*?】', '', cleaned)
    
    return cleaned.strip()

# --- 事業者名の抽出 ---
def extract_business_name(title, default_name="不明"):
    """商品タイトルから事業者名を抽出する"""
    # 最後の【】から事業者名を抽出
    last_open_bracket = title.rfind("【")
    last_close_bracket = title.rfind("】")
    
    if last_open_bracket != -1 and last_close_bracket != -1 and last_open_bracket < last_close_bracket:
        extracted_name = title[last_open_bracket + 1: last_close_bracket]
        if extracted_name:
            return extracted_name
    
    return default_name

# --- kg × 回数の抽出 ---
def extract_kg_and_frequency(product_title):
    """商品タイトルからkgと回数の情報を抽出する"""
    import re
    
    # kgの抽出
    kg_pattern = r'(\d+)kg'
    kg_matches = re.findall(kg_pattern, product_title)
    
    # 括弧内や「袋」の後ろにあるkgは除外
    filtered_kg = []
    for kg in kg_matches:
        # 括弧内のkgを除外
        if f'({kg}kg' in product_title or f'{kg}kg)' in product_title:
            continue
        # 「袋」の後ろにあるkgを除外
        if f'{kg}kg袋' in product_title:
            continue
        filtered_kg.append(kg)
    
    # 複数のkgがある場合は「不明」
    if len(filtered_kg) != 1:
        kg_value = "不明"
    else:
        kg_value = f"{filtered_kg[0]}kg"
    
    # 回数の抽出（ヶ月、か月、回など）
    frequency_patterns = [
        r'(\d+)ヶ月',
        r'(\d+)か月',
        r'(\d+)回',
        r'(\d+)回分'
    ]
    
    frequency_matches = []
    for pattern in frequency_patterns:
        matches = re.findall(pattern, product_title)
        frequency_matches.extend(matches)
    
    # 複数の回数がある場合は「不明」
    if len(frequency_matches) != 1:
        frequency_value = "不明"
    else:
        # 「か月」を「ヶ月」に変換
        freq = frequency_matches[0]
        if 'か月' in product_title:
            frequency_value = f"{freq}ヶ月"
        elif '回分' in product_title:
            frequency_value = f"{freq}回"
        else:
            frequency_value = f"{freq}ヶ月"
    
    return f"{kg_value} × {frequency_value}"

# --- データ挿入とフィルタ設定 ---
def insert_data_and_set_filter(sheet, data, client, sheet_name):
    """データを挿入し、フィルタを設定する"""
    if data:
        sheet.insert_rows(data, 2, value_input_option='USER_ENTERED')
        print(f"{len(data)} 件のデータをシートに挿入しました。")
    else:
        print("条件に合うデータが見つかりませんでした。")

# --- スクリーンショット機能（楽天ランキング用） ---
def take_screenshot_if_first_place(shop_name, target_shop, ranking_url, screenshot_dir="screenshots"):
    """1位の場合にスクリーンショットを撮影する"""
    if target_shop in shop_name:
        print(f"\n🎉 祝！{target_shop}が1位です！スクリーンショットを撮ります。")
        
        if not os.path.exists(screenshot_dir):
            os.makedirs(screenshot_dir)
        
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.service import Service
            from webdriver_manager.chrome import ChromeDriverManager
            from selenium.webdriver.chrome.options import Options
            
            chrome_options = Options()
            chrome_options.add_argument('--headless')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--disable-gpu')
            
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            
            try:
                driver.get(ranking_url)
                time.sleep(3)
                filename = f"{screenshot_dir}/ranking_1st_akita_katagami_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                driver.save_screenshot(filename)
                print(f"  -> スクリーンショットを保存しました: {filename}")
            except Exception as e:
                print(f"  スクリーンショットの撮影中にエラーが発生しました: {e}")
            finally:
                driver.quit()
        except ImportError:
            print("  スクリーンショット機能に必要なライブラリがインストールされていません。")
        except Exception as e:
            print(f"  スクリーンショット機能の初期化に失敗しました: {e}")

# --- 共通の検索処理テンプレート ---
def search_template(sheet_name, target_shop, search_function, keywords=None):
    """共通の検索処理テンプレート"""
    if keywords is None:
        keywords = COMMON_KEYWORDS
    
    sheet, client = get_google_sheet(sheet_name)
    setup_locale()
    date_formats = get_date_formats()
    
    print(f"\n--- {sheet_name}の検索を開始します ---")
    
    all_data = []
    
    for kw in keywords:
        print(f"\n--- キーワード: '{kw}' の検索を開始します ---")
        keyword_data = search_function(kw, target_shop, date_formats)
        
        if keyword_data:
            all_data.extend(keyword_data)
            print(f"  キーワード '{kw}' の {len(keyword_data)} 件のデータを収集しました。")
    
    insert_data_and_set_filter(sheet, all_data, client, sheet_name)
    print(f"\n{sheet_name}の検索処理が完了しました。")
    
    return all_data
