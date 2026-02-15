import pandas as pd
from modules.trend_utils import calculate_zigzag

def calculate_moving_averages(df: pd.DataFrame) -> pd.DataFrame:
    """
    データフレームに移動平均線（5日, 25日, 75日）の列を追加します。
    """
    df['SMA5'] = df['Close'].rolling(window=5, min_periods=1).mean()
    df['SMA25'] = df['Close'].rolling(window=25, min_periods=1).mean()
    df['SMA75'] = df['Close'].rolling(window=75, min_periods=1).mean()
    return df

def find_cross_points(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    5日移動平均線と25日移動平均線のゴールデンクロス・デッドクロスを検出します。
    """
    if 'SMA5' not in df.columns or 'SMA25' not in df.columns:
        df = calculate_moving_averages(df)

    prev_sma5 = df['SMA5'].shift(1)
    prev_sma25 = df['SMA25'].shift(1)

    # ゴールデンクロス: 前日は 短期 < 長期、当日は 短期 > 長期
    gc_mask = (prev_sma5 < prev_sma25) & (df['SMA5'] >= df['SMA25'])
    
    # デッドクロス: 前日は 短期 > 長期、当日は 短期 < 長期
    dc_mask = (prev_sma5 > prev_sma25) & (df['SMA5'] <= df['SMA25'])

    return df[gc_mask], df[dc_mask]

def analyze_trend(df: pd.DataFrame) -> str:
    """
    最新の株価と移動平均線からトレンドを判定し、メッセージを返します。
    """
    if df.empty:
        return ""

    latest_data = df.iloc[-1]
    latest_close = latest_data['Close']
    
    sma5 = latest_data.get('SMA5')
    sma25 = latest_data.get('SMA25')
    sma75 = latest_data.get('SMA75')
    
    trend_text = ""

    if pd.notna(sma5) and pd.notna(sma25) and pd.notna(sma75):
        if latest_close > sma5 and latest_close > sma25 and latest_close > sma75:
            trend_text = "🚀 強力な上昇トレンド (パーフェクトオーダー)"
        elif latest_close < sma5 and latest_close < sma25 and latest_close < sma75:
            trend_text = "☔ 強力な下落トレンド"
        elif latest_close > sma25:
            trend_text = "📈 上昇トレンド (現在値 > 25日線)"
        else:
            trend_text = "📉 下落トレンド (現在値 < 25日線)"
            
    return trend_text

def analyze_granville(df: pd.DataFrame) -> dict | None:
    """
    グランビルの法則に基づき、現在の売買シグナルを判定します。
    基準: 25日移動平均線 (SMA25)
    """
    if df.empty or len(df) < 2:
        return None
        
    if 'SMA25' not in df.columns:
        df = calculate_moving_averages(df)
        
    # 最新データと前日データ
    curr = df.iloc[-1]
    prev = df.iloc[-2]
    
    # SMA25の傾き判定 (5日前との比較で判定)
    if len(df) >= 30:
        sma25_prev5 = df['SMA25'].iloc[-6]
        sma25_slope = curr['SMA25'] - sma25_prev5
    else:
        sma25_slope = curr['SMA25'] - prev['SMA25']
        
    is_sma25_up = sma25_slope > 0
    is_sma25_down = sma25_slope < 0
    
    # 乖離率 (%)
    divergence = (curr['Close'] - curr['SMA25']) / curr['SMA25'] * 100
    
    # クロス判定
    gc = (prev['Close'] < prev['SMA25']) and (curr['Close'] >= curr['SMA25'])
    dc = (prev['Close'] > prev['SMA25']) and (curr['Close'] <= curr['SMA25'])
    
    result = {
        "signal": "neutral",
        "message": "",
        "reason": "",
        "divergence": divergence,
        "slope_status": "上昇" if is_sma25_up else "下落" if is_sma25_down else "横ばい"
    }

    # --- 買いの法則 ---
    if is_sma25_up and gc:
        result.update({"signal": "buy", "message": "【買い法則1】SMA25が上向きで、株価が上抜けました", "reason": "移動平均線の上昇転換と株価の勢いが一致する、最も信頼度の高い買いシグナルです。"})
        return result
    if is_sma25_up and curr['Close'] < curr['SMA25'] and divergence > -5:
         result.update({"signal": "buy", "message": "【買い法則2】上昇中のSMA25に価格が接近・一時割り込んでいます", "reason": "上昇トレンド中の一時的な調整（押し目）であり、安く買えるチャンスと判断されます。"})
         return result
    if divergence < -10:
         result.update({"signal": "buy", "message": f"【買い法則4】SMA25から大きく下方乖離しています（乖離率: {divergence:.1f}%）", "reason": "売られすぎによる自律反発（リバウンド）が期待できる局面です。逆張りとなるため注意が必要です。"})
         return result

    # --- 売りの法則 ---
    if is_sma25_down and dc:
        result.update({"signal": "sell", "message": "【売り法則1】SMA25が下向きで、株価が下抜けました", "reason": "移動平均線の下落転換と株価の急落が重なる、本格的な下落トレンド入りのサインです。"})
        return result
    if is_sma25_down and curr['Close'] > curr['SMA25'] and divergence < 5:
        result.update({"signal": "sell", "message": "【売り法則2】下降中のSMA25に価格が接近・一時上回っています", "reason": "下落トレンド中の一時的な反発（戻り）であり、再度下落に転じる可能性が高い売り場です。"})
        return result
    if divergence > 10:
        result.update({"signal": "sell", "message": f"【売り法則4】SMA25から大きく上方乖離しています（乖離率: {divergence:.1f}%）", "reason": "買われすぎによる過熱感があります。利益確定売りによる反落に警戒が必要です。"})
        return result
        
    # どの法則にも当てはまらなかった場合（ニュートラル）
    slope_ratio = sma25_slope / curr['SMA25']
    
    if abs(divergence) < 3:
        result["message"] = "25日線に沿って推移中。明確なサイン待ちです。"
        result["reason"] = "株価と移動平均線が近く、方向感が定まっていません。"
    elif abs(slope_ratio) < 0.001:
        result["message"] = "25日線が横ばい。レンジ相場の可能性があります。"
        result["reason"] = "トレンドが発生していないため、ブレイク（上下への放れ）を待つのがセオリーです。"
    elif is_sma25_up:
        result["message"] = "25日線は上昇トレンドを維持しています。"
        result["reason"] = "トレンドは継続中ですが、エントリーのタイミング（押し目など）を待つ状態です。"
    else:
        result["message"] = "25日線は下落トレンド継続中です。"
        result["reason"] = "下落基調です。不用意な買いは避け、底打ちを確認する必要があります。"
        
    return result

def analyze_chart_shape(df: pd.DataFrame) -> dict | None:
    """
    ZigZagデータを用いてチャートの形状（トレンド・パターン）を判定します。
    """
    # 形状判定用に少し敏感な設定でZigZagを取得
    points = calculate_zigzag(df, lookback=3)
    if len(points) < 5:
        return {
            "trend": "neutral",
            "message": "形状を分析中...",
            "reason": "明確な波形（山・谷）がまだ形成されていません。データの蓄積を待っています。",
            "pattern": None,
            "pattern_msg": ""
        }
    
    # 直近の山(High)と谷(Low)を抽出
    highs = [p for p in points if p['type'] == 'high']
    lows = [p for p in points if p['type'] == 'low']
    
    result = {
        "trend": "neutral",
        "message": "明確なトレンドは見当たりません",
        "reason": "高値・安値の更新が不規則、またはレンジ内で推移しています。",
        "pattern": None,
        "pattern_msg": ""
    }
    
    # トレンド判定
    if len(highs) >= 2 and len(lows) >= 2:
        h_curr, h_prev = highs[-1]['value'], highs[-2]['value']
        l_curr, l_prev = lows[-1]['value'], lows[-2]['value']
        
        # ボックス（レンジ）判定: 高値・安値がそれぞれ近い価格帯（誤差3%以内）
        h_diff = abs(h_curr - h_prev) / h_curr
        l_diff = abs(l_curr - l_prev) / l_curr
        
        if h_diff < 0.03 and l_diff < 0.03:
            result["trend"] = "box"
            result["message"] = "高値・安値が一定の範囲内（ボックス圏）"
            result["reason"] = "売りと買いの力が特定の価格帯で拮抗しています。"
            result["pattern"] = "ボックス（レンジ相場）"
            result["pattern_msg"] = "売りと買いの力が拮抗し、エネルギーを溜めている状態です。ブレイクした方向に大きく動く傾向があります。"
        elif h_curr > h_prev and l_curr > l_prev:
            result["trend"] = "up"
            result["message"] = "高値・安値を切り上げる「上昇トレンド」の波形"
            result["reason"] = "高値更新＝買い圧力の強さ、安値切り上げ＝押し目買い意欲の強さを示唆します。"
        elif h_curr < h_prev and l_curr < l_prev:
            result["trend"] = "down"
            result["message"] = "高値・安値を切り下げる「下落トレンド」の波形"
            result["reason"] = "高値切り下げ＝戻り売りの強さ、安値更新＝買い支えの弱さを示唆します。"
        elif h_curr < h_prev and l_curr > l_prev:
            result["trend"] = "triangle"
            result["message"] = "高値切り下げ・安値切り上げ（三角保ち合い）"
            result["reason"] = "売りと買いの力が拮抗している状態です。"
            result["pattern"] = "三角保ち合い（パワー蓄積中）"
            result["pattern_msg"] = "売り買いが拮抗し、次の大きな動き（ブレイク）を待っている状態です"
    
    # 三尊判定 (Highが3つ以上: H3 -> H2 -> H1(最新))
    if len(highs) >= 3:
        h1 = highs[-1]['value'] # 最新の山
        h2 = highs[-2]['value'] # 真ん中の山
        h3 = highs[-3]['value'] # 古い山
        
        # 真ん中が一番高い
        if h2 > h1 and h2 > h3:
            if result["trend"] != "triangle":
                result["pattern"] = "三尊型（天井示唆）"
                result["pattern_msg"] = "三尊（ヘッドアンドショルダー）の形状。天井形成に警戒が必要です。"
                
    # 逆三尊判定 (Lowが3つ以上: L3 -> L2 -> L1(最新))
    if len(lows) >= 3:
        l1 = lows[-1]['value']
        l2 = lows[-2]['value']
        l3 = lows[-3]['value']
        
        # 真ん中が一番低い
        if l2 < l1 and l2 < l3:
            if result["trend"] != "triangle":
                result["pattern"] = "逆三尊型（底打ち示唆）"
                result["pattern_msg"] = "逆三尊（逆ヘッドアンドショルダー）の形状。底打ち反転の可能性があります。"

    # カップウィズハンドル判定 (L_cup -> H_rim -> L_handle)
    # 条件: カップの底(L2) < 取っ手の底(L1) < リム(H)
    if len(lows) >= 2:
        l_cup = lows[-2]
        l_handle = lows[-1]
        # 2つの安値の間にある高値を探す
        rim_candidates = [h for h in highs if l_cup['date'] < h['date'] < l_handle['date']]
        
        if rim_candidates:
            h_rim = max(rim_candidates, key=lambda x: x['value'])
            
            # カップの方が深く、取っ手は浅い & リムより低い & ある程度の深さ(5%以上)がある
            cup_depth = (h_rim['value'] - l_cup['value']) / h_rim['value']
            if l_cup['value'] < l_handle['value'] < h_rim['value'] and cup_depth > 0.05:
                result["trend"] = "cup_handle"
                result["message"] = "カップウィズハンドル（上昇示唆）"
                result["reason"] = "大きな下落からの回復（カップ）と、軽い調整（取っ手）を経て上昇する強い形です。"
                result["pattern"] = "カップウィズハンドル形成中"
                result["pattern_msg"] = "機関投資家の買い集め（カップ）と、個人のふるい落とし（取っ手）が完了した、上昇直前のサインと言われています。"

    return result

def evaluate_comprehensive_strategy(g_res: dict, s_res: dict) -> dict:
    """
    グランビルと形状分析を統合して総合判断を下します。
    """
    judgment = "様子見"
    color = "gray"
    advice = "相反するサインが出ているか、方向感が乏しい状態です。無理にエントリーせず、次の明確な動きを待ちましょう。"
    
    g_signal = g_res.get("signal")
    s_trend = s_res.get("trend")
    s_pattern = s_res.get("pattern")
    
    # ボックス（レンジ）
    if s_trend == "box":
        judgment = "レンジ取引 / ブレイク待ち"
        color = "orange"
        advice = "ボックス圏内での往来相場です。上限での売り、下限での買いが基本戦略です。"
        return {"judgment": judgment, "color": color, "advice": advice}

    # カップウィズハンドル
    if s_trend == "cup_handle":
        judgment = "買い好機（ブレイク注目）"
        color = "blue"
        advice = "最強の買いパターンの一つです。取っ手を上抜ければ大きな上昇が期待できます。"
        return {"judgment": judgment, "color": color, "advice": advice}

    # 三角保ち合い（拮抗状態）
    if s_trend == "triangle":
        judgment = "様子見（ブレイク待ち）"
        color = "orange"
        advice = "現在はブレイク待ち（様子見）の局面です。上下どちらかに抜けた方向についていくのがスイングトレードの定石です。"
        return {"judgment": judgment, "color": color, "advice": advice}

    # 強い買い
    if g_signal == "buy" and (s_trend == "up" or "逆三尊" in str(s_pattern)):
        judgment = "買い推奨"
        color = "blue"
        advice = "移動平均線の好転に加え、チャート形状も上昇を示唆しています。自信を持ってエントリーを検討できる局面です。"
    # 弱い買い / 押し目
    elif g_signal == "buy":
        judgment = "買い検討"
        color = "blue"
        advice = "グランビルの法則は買いを示唆していますが、波形はまだ完全な上昇トレンドではありません。打診買いや、直近安値を割らないか確認してからのエントリーが安全です。"
    # 強い売り
    elif g_signal == "sell" and (s_trend == "down" or "三尊" in str(s_pattern)):
        judgment = "売り推奨"
        color = "red"
        advice = "移動平均線の悪化に加え、チャート形状も崩れています。保有株は手仕舞いし、空売りも検討できる局面です。"
    # 弱い売り / 戻り
    elif g_signal == "sell":
        judgment = "売り検討"
        color = "red"
        advice = "グランビルの法則は売りを示唆しています。波形が粘っていても、移動平均線に頭を抑えられる可能性が高いため警戒が必要です。"
    # トレンド一致（シグナルなし）
    elif g_res.get("slope_status") == "上昇" and s_trend == "up":
        judgment = "トレンド継続（買い目線）"
        color = "green"
        advice = "明確な売買シグナルは出ていませんが、トレンドは上昇で一致しています。押し目を待つか、トレンドに乗る方針が有効です。"
    elif g_res.get("slope_status") == "下落" and s_trend == "down":
        judgment = "トレンド継続（売り目線）"
        color = "orange"
        advice = "トレンドは下落で一致しています。リバウンド狙いの買いは危険です。"
        
    return {"judgment": judgment, "color": color, "advice": advice}

def perform_full_analysis(df: pd.DataFrame) -> dict | None:
    """
    グランビル、形状、総合判断を一括で行い、結果を辞書で返します。
    """
    g_result = analyze_granville(df)
    s_result = analyze_chart_shape(df)
    
    if not g_result or not s_result:
        return None

    comp = evaluate_comprehensive_strategy(g_result, s_result)
    
    return {
        "granville": g_result,
        "shape": s_result,
        "comprehensive": comp
    }