import streamlit as st
import pandas as pd
from modules.fetch_data import get_stock_data
from modules.charts import plot_candle_chart
from modules.ui_parts import render_sidebar, display_comprehensive_analysis
from modules.analysis import calculate_moving_averages, analyze_trend, perform_full_analysis

def main():
    # 画面設定をワイドモードにする (必ず一番最初に記述)
    st.set_page_config(page_title="株価分析アプリ", layout="wide")

    st.title("株価分析アプリ")

    # 1. サイドバーUIの描画と設定値の取得
    ticker, period, interval, stock_name, trend_mode = render_sidebar()

    # データの整合性チェック (期間より長い足種が選ばれた場合のエラー処理)
    if period == "5d" and interval in ["1wk", "1mo"]:
        st.error("期間「週(5d)」に対して足種が大きすぎます。日足以下を選択してください。")
        df = pd.DataFrame()
    else:
        df = get_stock_data(ticker, period=period, interval=interval)

    if not df.empty:
        # 2. 分析ロジック (移動平均線計算)
        df = calculate_moving_averages(df)

        # 最新の行（最後尾）を取得
        latest_data = df.iloc[-1]
        latest_close = latest_data['Close']
        latest_date = df.index[-1].strftime('%Y-%m-%d')
        
        # 3. 分析ロジック (トレンド判定)
        trend_text = analyze_trend(df)

        st.metric(label=f"終値 ({latest_date})", value=f"{latest_close:,.0f} 円")
        
        # 総合分析結果を表示
        analysis_results = perform_full_analysis(df)
        display_comprehensive_analysis(analysis_results)
        
        if trend_text:
            if "上昇" in trend_text:
                st.success(trend_text)
            elif "下落" in trend_text:
                st.error(trend_text)
            else:
                st.info(trend_text)

        # チャートを表示
        st.markdown("### 株価チャート")
        fig = plot_candle_chart(df, ticker, stock_name, trend_mode, period)
        
        # 画面幅の80%で表示 (左右に1:8:1の比率でカラムを作成)
        col1, col2, col3 = st.columns([1, 8, 1])
        with col2:
            st.plotly_chart(fig, use_container_width=True)
    else:
        # 期間不整合エラーが出ていない場合のみエラー表示
        if not (period == "5d" and interval in ["1wk", "1mo"]):
            st.error(f"{ticker} のデータを取得できませんでした。")

if __name__ == "__main__":
    main()