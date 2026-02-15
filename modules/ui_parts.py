import streamlit as st
from modules.utils import get_stock_dict, load_search_history, save_search_history, load_last_ticker, save_last_ticker

def _init_session_state(stock_dict: dict):
    """セッション状態の初期化"""
    if "initialized" not in st.session_state:
        st.session_state.initialized = True
        st.session_state.manual_input = ""
        
        # 前回終了時の銘柄を復元（リスト外の銘柄の場合のみ手入力欄にセット）
        last_ticker = load_last_ticker()
        if last_ticker:
            is_in_dict = False
            if stock_dict and last_ticker in stock_dict.values():
                is_in_dict = True
            
            if not is_in_dict:
                # .T を除去して入力欄にセット
                code = last_ticker.replace(".T", "") if last_ticker.endswith(".T") else last_ticker
                st.session_state.manual_input = code

    if "manual_input" not in st.session_state:
        st.session_state.manual_input = ""

def _get_default_index(options: list[str]) -> int:
    """デフォルト銘柄(9432)のインデックスを取得"""
    for i, option in enumerate(options):
        if option.startswith("9432"):
            return i
    return 0

def _resolve_ticker(manual_input: str, selected_label: str, stock_dict: dict) -> tuple[str, str]:
    """入力値から銘柄コードと名称を解決"""
    # 1. 自由入力の確認
    if manual_input:
        code = manual_input.strip()
        if code:
            # アルファベット対応: 末尾に .T がなければ付与
            ticker = code.upper() if "." in code else f"{code.upper()}.T"
            return ticker, ticker
            
    # 2. プルダウン選択の確認
    if stock_dict and selected_label:
        ticker = stock_dict[selected_label]
        stock_name = selected_label.split(' ', 1)[1] if ' ' in selected_label else selected_label
        return ticker, stock_name
        
    # 3. デフォルト
    return "9432.T", "9432.T"

def render_sidebar() -> tuple[str, str, str, str, str]:
    """サイドバーのUIを描画"""
    st.sidebar.header("検索設定")
    
    stock_dict = get_stock_dict("data/Stock_data_j.xlsx")
    _init_session_state(stock_dict)
    
    # --- 履歴機能とオプション構築 ---
    options = []
    history_tickers = []
    
    if stock_dict:
        # 1. 履歴読み込み
        history_tickers = load_search_history()
        
        # 2. 逆引き辞書 (Ticker -> Label) と履歴ラベルの作成
        ticker_to_label = {v: k for k, v in stock_dict.items()}
        history_labels = [ticker_to_label[t] for t in history_tickers if t in ticker_to_label]
        
        # 3. 全銘柄ラベルと結合（履歴を先頭に、重複は除外）
        all_labels = list(stock_dict.keys())
        other_labels = [x for x in all_labels if x not in history_labels]
        options = history_labels + other_labels
    
    # コールバック
    def on_change_selectbox():
        st.session_state.manual_input = ""

    # セレクトボックス
    # 優先順位: 1.前回終了時の銘柄(リスト内) -> 2.履歴の先頭 -> 3.デフォルト(9432)
    default_index = 0
    last_ticker = load_last_ticker()
    target_index = -1

    if last_ticker and stock_dict:
        # last_ticker に対応するラベルを探す
        for label, ticker in stock_dict.items():
            if ticker == last_ticker and label in options:
                target_index = options.index(label)
                break
    
    if target_index != -1:
        default_index = target_index
    elif history_tickers:
        default_index = 0
    else:
        default_index = _get_default_index(options)
    
    selected_label = st.sidebar.selectbox(
        "銘柄を選択", options=options, index=default_index,
        key="stock_selector", on_change=on_change_selectbox
    ) if stock_dict else None

    # 自由入力
    st.sidebar.markdown("---")
    manual_input = st.sidebar.text_input(
        "コード直接入力", placeholder="例: 9984 (リスト外も可)",
        key="manual_input"
    )

    # 銘柄決定
    ticker, stock_name = _resolve_ticker(manual_input, selected_label, stock_dict)
    
    # 履歴保存
    if ticker:
        save_search_history(ticker)
        save_last_ticker(ticker)
        
    st.subheader(f"{stock_name} ({ticker}) の最新株価情報")

    # 期間・足種・トレンド設定
    period_options = ['日(1d)', '週(5d)', '1ヶ月(1mo)', '3ヶ月(3mo)', '6ヶ月(6mo)', '1年(1y)', '2年(2y)', '5年(5y)']
    selected_period = st.sidebar.selectbox("期間を選択", options=period_options, index=5)
    period = selected_period.split('(')[1].replace(')', '')

    interval_options = ['5分足(5m)', '日足(1d)', '週足(1wk)', '月足(1mo)']
    if period == "1d":
        st.sidebar.selectbox("足種を選択", options=['5分足(5m)'], disabled=True)
        interval = "5m"
        st.sidebar.caption("※期間「日」は5分足に固定されます。")
    else:
        selected_interval = st.sidebar.selectbox("足種を選択", options=interval_options, index=1)
        interval = selected_interval.split('(')[1].replace(')', '')

    st.sidebar.subheader("チャート設定")
    trend_mode = st.sidebar.radio("トレンドライン期間", ["短期", "長期"], index=0)
        
    return ticker, period, interval, stock_name, trend_mode

def display_comprehensive_analysis(analysis_data: dict | None):
    """総合的な分析結果（グランビル＋形状判定）を表示"""
    # analysis_data が None の場合でも処理を続行するためのデフォルト値
    if not analysis_data:
        analysis_data = {}

    # 辞書から結果を展開（キーがない場合は None になるように get を使用）
    g_result = analysis_data.get("granville")
    s_result = analysis_data.get("shape")
    comp = analysis_data.get("comprehensive")
    
    # レイアウト: 2カラム + 総合判断
    with st.container():
        st.markdown("### 📊 総合テクニカル分析")
        
        col1, col2 = st.columns(2)
        
        # ① 移動平均線 (グランビル)
        with col1:
            st.markdown("#### ① 移動平均線 (グランビル)")
            
            # 安全に値を取得
            g_res = g_result if g_result else {
                "slope_status": "-", "divergence": 0, 
                "signal": "neutral", "message": "分析待機中", "reason": "データを読み込んでいます..."
            }
            
            # ステータス
            slope = g_res.get('slope_status', '-')
            div = g_res.get('divergence', 0)
            st.markdown(f"**25日線**: {slope} | **乖離率**: {div:.1f}%")
            
            # メッセージと理由
            msg = g_res.get('message', "")
            reason = g_res.get('reason', "")
            signal = g_res.get('signal', 'neutral')
            
            if signal == 'buy':
                st.info(f"**{msg}**\n\n💡 {reason}")
            elif signal == 'sell':
                st.warning(f"**{msg}**\n\n💡 {reason}")
            else:
                st.markdown(f"ℹ️ {msg}\n\n<small style='color:gray'>{reason}</small>", unsafe_allow_html=True)

        # ② チャート形状 (ZigZag)
        with col2:
            st.markdown("#### ② チャート形状 (ZigZag)")
            
            # 安全に値を取得 (s_resultがNoneの場合はデフォルト値を設定)
            s_res = s_result if s_result else {"message": "分析待機中", "reason": "データを読み込んでいます..."}
            trend_msg = s_res.get('message', "分析待機中")
            pattern = s_res.get('pattern')
            reason = s_res.get('reason', "")
            
            st.markdown(f"**トレンド**: {trend_msg}")
            if pattern:
                if "カップ" in pattern or "逆三尊" in pattern:
                    st.success(f"📈 **パターン検出**: {pattern}")
                elif "三尊" in pattern:
                    st.error(f"📉 **パターン検出**: {pattern}")
                else:
                    st.info(f"👀 **パターン検出**: {pattern}")
                st.markdown(f"💡 {s_res.get('pattern_msg', '')}")
            else:
                st.markdown(f"💡 {reason}")

        st.markdown("---")
        
        # ③ 総合判断
        st.markdown("#### ③ 総合判断 & 学習アドバイス")
        
        # 安全に値を取得
        comp_res = comp if comp else {
            "judgment": "分析中", "advice": "データが不足しているか、分析を実行中です。", "color": "gray"
        }
        
        judgment = comp_res.get('judgment', '分析中')
        advice = comp_res.get('advice', '')
        color = comp_res.get('color', 'gray')
        
        # 色に応じた表示
        if color == 'blue':
            st.success(f"### 判定: {judgment}\n{advice}")
        elif color == 'red':
            st.error(f"### 判定: {judgment}\n{advice}")
        elif color == 'green':
            st.info(f"### 判定: {judgment}\n{advice}")
        else:
            st.markdown(f"### 判定: {judgment}\n{advice}")