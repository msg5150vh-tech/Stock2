import yfinance as yf
import pandas as pd

def get_stock_data(ticker: str, period: str = "1mo", interval: str = "1d") -> pd.DataFrame:
    """
    yfinanceを使用して指定した銘柄の株価データを取得します。

    Args:
        ticker (str): 銘柄コード (例: 米国株なら "AAPL", 日本株なら "7203.T")
        period (str): 取得期間 (有効な値: "1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max")
        interval (str): データの足の間隔 (例: "1m", "5m", "1h", "1d", "1wk", "1mo")

    Returns:
        pd.DataFrame: 株価データ (Open, High, Low, Close, Volume などを含む)。
                      データ取得に失敗した場合やデータがない場合は空のDataFrameを返します。
    """
    try:
        # Tickerオブジェクトを作成
        stock = yf.Ticker(ticker)

        # 履歴データを取得
        # auto_adjust=True にすると、株式分割や配当を考慮した修正株価が取得されやすくなります
        df = stock.history(period=period, interval=interval)

        # データが空の場合のチェック
        if df.empty:
            print(f"警告: 銘柄コード '{ticker}' のデータが見つかりませんでした。コードや期間を確認してください。")
            return pd.DataFrame()

        return df

    except Exception as e:
        print(f"データ取得中にエラーが発生しました: {e}")
        return pd.DataFrame()
