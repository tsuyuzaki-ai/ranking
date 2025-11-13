# ふるさと納税スクレイピングスクリプト

## 概要
秋田県潟上市のふるさと納税商品の検索順位を複数のサイトで監視し、Google Sheetsに記録するスクリプト群です。

## ファイル構成

### 共通モジュール
- `common.py` - 共通の機能を集約したモジュール

### 個別スクリプト
- `rakuten_ranking.py` - 楽天ふるさと納税ランキングページ
- `amazon.py` - Amazonふるさと納税
- `ana.py` - ANAふるさと納税
- `choice.py` - チョイスふるさと納税
- `jal.py` - JALふるさと納税
- `maifuru.py` - まいふる（イオン）ふるさと納税
- `rakuten.py` - 楽天市場

### 実行スクリプト
- `run_all.py` - すべてのスクリプトを順番に実行
- `run_script.sh` - シェルスクリプト（既存）

## 共通機能（common.py）

### 設定
- 検索キーワード（米関連）
- スプレッドシートID
- 認証情報パス
- 共通ヘッダー

### 共通関数
- `get_google_sheet()` - Google Sheets接続
- `setup_locale()` - 日本語ロケール設定
- `get_date_formats()` - 日付フォーマット
- `determine_rice_type()` - 精米タイプ判定
- `determine_delivery_type()` - お届けタイプ判定
- `extract_kg_and_frequency()` - kg × 回数の抽出
- `clean_product_title()` - 商品タイトルクリーニング
- `extract_business_name()` - 事業者名抽出
- `insert_data_and_set_filter()` - データ挿入とフィルタ設定
- `take_screenshot_if_first_place()` - 1位時のスクリーンショット

## 使用方法

### 1. 個別実行
各スクリプトを個別に実行できます：

```bash
python rakuten_ranking.py  # 楽天ランキング
python amazon.py           # Amazon
python ana.py              # ANA
python choice.py           # チョイス
python jal.py              # JAL
python maifuru.py          # まいふる
python rakuten.py          # 楽天
```

### 2. 一括実行
すべてのスクリプトを順番に実行：

```bash
python run_all.py
```

### 3. シェルスクリプト実行
既存のシェルスクリプトを使用：

```bash
./run_script.sh
```

## 必要な依存関係

```bash
pip install requests beautifulsoup4 gspread oauth2client selenium webdriver-manager
```

## 設定ファイル

### credentials.json
Google Sheets APIの認証情報が必要です：
```json
{
  "type": "service_account",
  "project_id": "your-project-id",
  "private_key_id": "your-private-key-id",
  "private_key": "your-private-key",
  "client_email": "your-client-email",
  "client_id": "your-client-id",
  "auth_uri": "https://accounts.google.com/o/oauth2/auth",
  "token_uri": "https://oauth2.googleapis.com/token",
  "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
  "client_x509_cert_url": "your-cert-url"
}
```

## スプレッドシート構造

各シートには以下の列が含まれます：
1. 年月
2. 日付
3. 検索キーワード
4. 順位
5. 精米（白米/無洗米/玄米）
6. お届け（定期便/単品）
7. kg × 回数（例：5kg × 12ヶ月）
8. 事業者名
9. 商品番号
10. 商品名

## リファクタリングの利点

1. **コードの重複削除** - 共通部分を`common.py`に集約
2. **保守性向上** - 設定変更は`common.py`のみで対応
3. **一貫性確保** - 全スクリプトで同じロジックを使用
4. **拡張性向上** - 新しいサイトの追加が容易
5. **エラーハンドリング統一** - 共通のエラー処理

## 注意事項

- 各サイトの利用規約を遵守してください
- 過度なリクエストは避けてください
- 認証情報は適切に管理してください
- スクレイピング対象サイトの構造変更に注意してください

## トラブルシューティング

### よくある問題
1. **認証エラー** - `credentials.json`のパスと内容を確認
2. **インポートエラー** - 依存関係のインストールを確認
3. **セレクタエラー** - サイトのHTML構造変更を確認
4. **ネットワークエラー** - インターネット接続とタイムアウト設定を確認

### ログ確認
各スクリプトは詳細なログを出力するので、エラーの原因特定に役立ちます。
