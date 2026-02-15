import plotly.graph_objects as go
import pandas as pd
from modules.trend_utils import find_trend_line, prepare_trend_line_data, calculate_zigzag
from modules.analysis import find_cross_points

def _add_candlestick(fig: go.Figure, df: pd.DataFrame):
    """ローソク足の追加"""
    fig.add_trace(go.Candlestick(
        x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'],
        name='株価'
    ))

def _add_moving_averages(fig: go.Figure, df: pd.DataFrame):
    """移動平均線の追加"""
    colors = {'SMA5': 'yellow', 'SMA25': 'cyan', 'SMA75': 'magenta'}
    names = {'SMA5': '5日移動平均', 'SMA25': '25日移動平均', 'SMA75': '75日移動平均'}
    
    for col, color in colors.items():
        if col not in df.columns:
            # 簡易計算 (main.pyで計算されているはずだが念のため)
            window = int(col.replace('SMA', ''))
            df[col] = df['Close'].rolling(window=window).mean()
        
        fig.add_trace(go.Scatter(
            x=df.index, y=df[col], mode='lines', name=names[col],
            line=dict(color=color, width=1)
        ))

def _add_trend_lines(fig: go.Figure, df: pd.DataFrame, trend_mode: str):
    """トレンドラインの追加"""
    lookback = 30 if trend_mode == "短期" else 150
    
    # レジスタンス (High)
    res_params = find_trend_line(df, is_high=True, lookback=lookback)
    if res_params:
        x, y = prepare_trend_line_data(df, res_params)
        fig.add_trace(go.Scatter(
            x=x, y=y, mode='lines', name='レジスタンスライン',
            line=dict(color='magenta', width=2, dash='dot')
        ))

    # サポート (Low)
    sup_params = find_trend_line(df, is_high=False, lookback=lookback)
    if sup_params:
        x, y = prepare_trend_line_data(df, sup_params)
        fig.add_trace(go.Scatter(
            x=x, y=y, mode='lines', name='サポートライン',
            line=dict(color='cyan', width=2, dash='dot')
        ))

def _add_cross_points(fig: go.Figure, df: pd.DataFrame):
    """ゴールデンクロス・デッドクロスのサインを追加"""
    gc_df, dc_df = find_cross_points(df)
    
    # マーカー設定（サイズアップと縁取り）
    marker_size = 16
    line_props = dict(width=2, color='black')

    if not gc_df.empty:
        fig.add_trace(go.Scatter(
            x=gc_df.index,
            y=gc_df['SMA25'], # 長期移動平均線の上に固定
            mode='markers', name='Golden Cross',
            marker=dict(symbol='triangle-up', size=marker_size, color='#FFD700', line=line_props),
            hovertemplate='Golden Cross<br>Date: %{x|%Y-%m-%d}<br>SMA25: %{y:.1f}<extra></extra>'
        ))

    if not dc_df.empty:
        fig.add_trace(go.Scatter(
            x=dc_df.index,
            y=dc_df['SMA25'], # 長期移動平均線の上に固定
            mode='markers', name='Dead Cross',
            marker=dict(symbol='triangle-down', size=marker_size, color='#00FFFF', line=line_props),
            hovertemplate='Dead Cross<br>Date: %{x|%Y-%m-%d}<br>SMA25: %{y:.1f}<extra></extra>'
        ))

def _add_zigzag(fig: go.Figure, df: pd.DataFrame):
    """ZigZagライン（波形）を追加"""
    points = calculate_zigzag(df, lookback=5)
    if not points:
        return
        
    x = [p['date'] for p in points]
    y = [p['value'] for p in points]
    
    fig.add_trace(go.Scatter(
        x=x, y=y, mode='lines', name='波形(ZigZag)',
        line=dict(color='white', width=1, dash='dot'),
        opacity=0.5, # 半透明
        hoverinfo='skip' # ホバー時は邪魔にならないようにスキップ
    ))

def _configure_layout(fig: go.Figure, df: pd.DataFrame, title: str, period: str):
    """レイアウト設定"""
    # X軸範囲の決定
    if period == "1d":
        range_end = df.index[-1] + pd.Timedelta(minutes=30)
    elif period == "5d":
        # 5日間のときは余白を数時間程度に抑える
        range_end = df.index[-1] + pd.Timedelta(hours=4)
    elif period == "1mo":
        # 1ヶ月のときは余白を1日程度にする
        range_end = df.index[-1] + pd.Timedelta(days=1)
    else:
        # それ以上の長期は、トレンドラインが見えやすいよう従来通りの余白を確保
        time_step = (df.index[-1] - df.index[0]) / (len(df) - 1) if len(df) > 1 else pd.Timedelta(days=1)
        range_end = df.index[-1] + time_step * 12

    fig.update_layout(
        template='plotly_dark',
        title=dict(text=title, font=dict(color='white')),
        yaxis_title='株価',
        xaxis_rangeslider_visible=False,
        margin=dict(l=20, r=20, t=30, b=20),
        plot_bgcolor='#000000',
        paper_bgcolor='#000000',
        xaxis=dict(gridcolor='#333333', range=[df.index[0], range_end]),
        yaxis=dict(gridcolor='#333333'),
        font=dict(color='#FFFFFF'),
        legend=dict(font=dict(color='white'))
    )

def plot_candle_chart(df: pd.DataFrame, ticker: str, stock_name: str, trend_mode: str = "短期", period: str = "1mo") -> go.Figure:
    if df.empty:
        return go.Figure()

    fig = go.Figure()
    _add_candlestick(fig, df)

    # 1日表示以外ならテクニカル指標を追加
    if period != "1d":
        _add_moving_averages(fig, df)
        if len(df) >= 20:
            _add_trend_lines(fig, df, trend_mode)
        _add_cross_points(fig, df)
        _add_zigzag(fig, df)

    _configure_layout(fig, df, f"{stock_name} ({ticker}) の株価推移", period)
    return fig