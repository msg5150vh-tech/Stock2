import pandas as pd
import os
import json

def get_stock_dict(file_path: str) -> dict:
    """
    Excelファイルから銘柄データを読み込み、{表示名: 銘柄コード} の辞書を返します。
    想定フォーマット: 1列目が銘柄コード、2列目が銘柄名
    """
    if not os.path.exists(file_path):
        print(f"ファイルが見つかりません: {file_path}")
        return {}

    try:
        # Excelファイルを読み込む (コードが数値として扱われないよう全て文字列として読み込む)
        df = pd.read_excel(file_path, dtype=str)
        
        stock_dict = {}
        for _, row in df.iterrows():
            # B列(index 1): コード, C列(index 2): 銘柄名 を取得
            code = row.iloc[1]
            name = row.iloc[2]
            
            # 日本株対応: 数字のみの場合は .T を付与
            ticker = f"{code}.T" if code.isdigit() else code
            
            # 表示用ラベル: "コード 銘柄名"
            stock_dict[f"{code} {name}"] = ticker
            
        return stock_dict

    except Exception as e:
        print(f"Excel読み込みエラー: {e}")
        return {}

HISTORY_FILE = "search_history.json"

def load_search_history() -> list[str]:
    """検索履歴を読み込む"""
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return []

def save_search_history(ticker: str):
    """検索履歴を保存する（重複排除・最大5件）"""
    if not ticker:
        return
        
    # 数字のみの場合は .T を付与して統一
    if ticker.isdigit():
        ticker = f"{ticker}.T"

    history = load_search_history()
    
    # 既に先頭にある場合は保存処理をスキップ
    if history and history[0] == ticker:
        return

    # 既存の同一銘柄を削除して先頭に移動
    if ticker in history:
        history.remove(ticker)
    
    history.insert(0, ticker)
    
    # 最大5件に制限
    history = history[:5]
    
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(history, f)
    except Exception as e:
        print(f"履歴保存エラー: {e}")

LAST_TICKER_FILE = "last_ticker.txt"

def load_last_ticker() -> str | None:
    """最後に表示した銘柄を読み込む"""
    if not os.path.exists(LAST_TICKER_FILE):
        return None
    try:
        with open(LAST_TICKER_FILE, 'r', encoding='utf-8') as f:
            ticker = f.read().strip()
            # 数字のみの場合は .T を付与
            if ticker.isdigit():
                ticker = f"{ticker}.T"
            return ticker
    except:
        return None

def save_last_ticker(ticker: str):
    """最後に表示した銘柄を保存する"""
    # 数字のみの場合は .T を付与して統一
    if ticker and ticker.isdigit():
        ticker = f"{ticker}.T"

    try:
        with open(LAST_TICKER_FILE, 'w', encoding='utf-8') as f:
            f.write(ticker)
    except Exception as e:
        print(f"Last Ticker保存エラー: {e}")
