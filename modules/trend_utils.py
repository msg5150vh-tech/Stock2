import pandas as pd

def _get_target_data(df: pd.DataFrame, lookback: int) -> tuple[pd.DataFrame, int]:
    """探索対象のデータとオフセットを取得"""
    if len(df) > lookback:
        return df.iloc[-lookback:], len(df) - lookback
    return df, 0

def _get_pivots(series: pd.Series, offset: int, is_high: bool) -> list[tuple[int, float]]:
    """ローカルな極値（ピボット）を抽出"""
    pivots = []
    vals = series.values
    for i in range(1, len(vals) - 1):
        if is_high:
            if vals[i] > vals[i-1] and vals[i] > vals[i+1]:
                pivots.append((offset + i, vals[i]))
        else:
            if vals[i] < vals[i-1] and vals[i] < vals[i+1]:
                pivots.append((offset + i, vals[i]))
    return pivots

def _is_valid_line(df: pd.DataFrame, m: float, c: float, start_idx: int, is_high: bool) -> bool:
    """ラインが価格を突き抜けていないか検証"""
    # レジスタンスは厳格(0.0)、サポートは柔軟(0.005)
    tolerance = 0.0 if is_high else 0.005
    
    check_start = start_idx + 1
    check_end = len(df)
    
    if check_start >= check_end:
        return True

    if is_high:
        check_vals = df['High'].iloc[check_start:check_end].values
        # レジスタンス: 1円でも超えたらアウト (tolerance=0.0 effectively)
        for k, val in enumerate(check_vals):
            idx = check_start + k
            line_val = m * idx + c
            if val > line_val * (1 + tolerance):
                return False
    else:
        check_vals = df['Low'].iloc[check_start:check_end].values
        for k, val in enumerate(check_vals):
            idx = check_start + k
            line_val = m * idx + c
            if val < line_val * (1 - tolerance):
                return False
    return True

def find_trend_line(df: pd.DataFrame, is_high: bool, lookback: int) -> tuple | None:
    """最適なトレンドラインのパラメータを計算"""
    target_df, offset = _get_target_data(df, lookback)
    if len(target_df) < 5:
        return None

    series = target_df['High'] if is_high else target_df['Low']
    pivots = _get_pivots(series, offset, is_high)

    if len(pivots) < 2:
        return None

    # p2: 終点 (新しい順), p1: 始点 (古い順)
    for j in range(len(pivots) - 1, 0, -1):
        p2_idx, p2_val = pivots[j]

        # 直近の山(谷)を必ず含む (直近30本以内)
        if p2_idx < len(df) - 30:
            continue

        for i in range(j):
            p1_idx, p1_val = pivots[i]
            
            dx = p2_idx - p1_idx
            if dx < 3: continue # 近すぎる点は除外
            
            m = (p2_val - p1_val) / dx
            
            # 異常な角度の排除
            if abs(m / p1_val) > 0.02:
                continue

            c = p1_val - m * p1_idx
            
            if _is_valid_line(df, m, c, p1_idx, is_high):
                return (p1_idx, m, c)
    
    return None

def prepare_trend_line_data(df: pd.DataFrame, line_params: tuple) -> tuple[list, list]:
    """
    トレンドライン描画用のX軸とY軸のデータを生成します。
    未来方向への延長処理もここで行います。
    """
    start_idx, m, c = line_params
    
    # 2. ラインの未来方向への延長 (約10日分)
    extension_bars = 10
    end_idx = len(df) - 1 + extension_bars
    
    # Y軸の計算
    start_y = m * start_idx + c
    end_y = m * end_idx + c
    
    # X軸の計算 (日付) - データの足間隔に合わせて延長幅を自動調整
    start_date = df.index[start_idx]
    
    # データ間隔の推定と延長
    if len(df) > 1:
        time_step = (df.index[-1] - df.index[0]) / (len(df) - 1)
    else:
        time_step = pd.Timedelta(days=1) # デフォルト
        
    # 未来方向への延長 (約10日分)
    extended_date = df.index[-1] + time_step * (extension_bars * 1.4)
    
    return [start_date, extended_date], [start_y, end_y]

def calculate_zigzag(df: pd.DataFrame, lookback: int = 5) -> list[dict]:
    """
    高値と安値を交互に結ぶZigZag（波形）データを計算します。
    lookback: 前後何日間で最高/最安か (局所的な山谷の判定基準)
    """
    if len(df) < lookback * 2:
        return []
    
    points = []
    # 1. 局所的な極値を抽出
    for i in range(lookback, len(df) - lookback):
        # High判定 (前後lookback期間で最大)
        if df['High'].iloc[i] == df['High'].iloc[i-lookback:i+lookback+1].max():
            points.append({'date': df.index[i], 'value': df['High'].iloc[i], 'type': 'high'})
        # Low判定 (前後lookback期間で最小)
        elif df['Low'].iloc[i] == df['Low'].iloc[i-lookback:i+lookback+1].min():
            points.append({'date': df.index[i], 'value': df['Low'].iloc[i], 'type': 'low'})
            
    if not points:
        return []
        
    # 2. 連続する同種ポイントを整理して High -> Low -> High の順にする
    filtered_points = []
    temp_points = [points[0]]
    
    for i in range(1, len(points)):
        current = points[i]
        prev = temp_points[-1]
        
        if current['type'] == prev['type']:
            # 同じタイプが続いたら、より極端な方を残す
            if current['type'] == 'high':
                if current['value'] > prev['value']:
                    temp_points[-1] = current
            else: # low
                if current['value'] < prev['value']:
                    temp_points[-1] = current
        else:
            # タイプが変わったら確定して次へ
            filtered_points.append(temp_points[-1])
            temp_points = [current]
            
    filtered_points.append(temp_points[-1])
    
    # 3. 最新の価格を暫定ポイントとして追加（形状判定のため）
    last_row = df.iloc[-1]
    last_type = 'low' if filtered_points[-1]['type'] == 'high' else 'high'
    # 最新値はCloseを使う
    filtered_points.append({'date': df.index[-1], 'value': last_row['Close'], 'type': last_type})

    return filtered_points