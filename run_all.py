
#!/usr/bin/env python3
"""
ふるさと納税スクレイピングスクリプト - 全サイト実行版
common.pyを使用して、すべてのサイトの検索を順番に実行します。
"""

import time
from datetime import datetime

def run_all_scripts():
    """すべてのスクリプトを順番に実行する"""
    print("=" * 60)
    print("ふるさと納税スクレイピングスクリプト - 全サイト実行版")
    print("=" * 60)
    print(f"開始時刻: {datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}")
    print()
    
    # 実行するスクリプトのリスト
    scripts = [
        ("楽天ランキング", "rakuten_ranking.py"),
        ("ANAランキング", "ana_ranking.py"),
        ("楽天", "rakuten.py"),
        ("チョイス", "choice.py"),
        ("JAL", "jal.py"),
        ("ANA", "ana.py"),
        ("まいふる", "maifuru.py"),
        ("Amazon", "amazon.py"),
    ]
    
    total_start_time = time.time()
    
    for i, (site_name, script_name) in enumerate(scripts, 1):
        print(f"\n{'='*20} {i}/{len(scripts)}: {site_name} {'='*20}")
        start_time = time.time()
        
        try:
            # 各スクリプトのメイン関数をインポートして実行
            if script_name == "rakuten_ranking.py":
                from rakuten_ranking import scrape_ranking_page
                scrape_ranking_page()
            elif script_name == "ana_ranking.py":
                from ana_ranking import scrape_ana_ranking
                scrape_ana_ranking()
            elif script_name == "rakuten.py":
                from rakuten import main as rakuten_main
                rakuten_main()
            elif script_name == "choice.py":
                from choice import main as choice_main
                choice_main()
            elif script_name == "jal.py":
                from jal import main as jal_main
                jal_main()
            elif script_name == "ana.py":
                from ana import main as ana_main
                ana_main()
            elif script_name == "maifuru.py":
                from maifuru import main as maifuru_main
                maifuru_main()
            elif script_name == "amazon.py":
                from amazon import main as amazon_main
                amazon_main()
            
            end_time = time.time()
            execution_time = end_time - start_time
            print(f"\n✅ {site_name} の処理が完了しました (実行時間: {execution_time:.1f}秒)")
            
        except Exception as e:
            print(f"\n❌ {site_name} の処理中にエラーが発生しました: {e}")
            print("次のスクリプトに進みます...")
            continue
        
        # 各スクリプトの間に少し待機
        if i < len(scripts):
            print(f"\n次のスクリプトまで5秒待機します...")
            time.sleep(5)
    
    total_end_time = time.time()
    total_execution_time = total_end_time - total_start_time
    
    print("\n" + "=" * 60)
    print("🎉 すべてのスクリプトの実行が完了しました！")
    print(f"総実行時間: {total_execution_time:.1f}秒")
    print(f"完了時刻: {datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}")
    print("=" * 60)

if __name__ == '__main__':
    run_all_scripts()
