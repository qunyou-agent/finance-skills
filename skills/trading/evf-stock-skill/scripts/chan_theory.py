#!/usr/bin/env python3
"""
缠论（缠中说禅理论）技术分析脚本
输出: 分型、笔、线段、中枢、背驰、买卖点、凯利公式仓位建议

用法: python3 chan_theory.py '<JSON_KLINE_DATA>'

输入: JSON数组，每个元素需含 date, open, high, low, close, vol
输出: 缠论分析结果(JSON)
"""

import json
import sys
from typing import Optional


def contain_process(klines: list) -> list:
    """K线包含处理: 合并包含关系的K线，保留方向"""
    if not klines:
        return []
    result = [dict(klines[0])]
    direction = 0  # 0=未确定, 1=向上, -1=向下

    for i in range(1, len(klines)):
        prev = result[-1]
        curr = klines[i]

        # 判断包含关系
        prev_contains_curr = (prev['high'] >= curr['high'] and prev['low'] <= curr['low'])
        curr_contains_prev = (curr['high'] >= prev['high'] and curr['low'] <= prev['low'])

        if prev_contains_curr or curr_contains_prev:
            # 确定方向
            if direction == 0:
                if curr['high'] > prev['high'] or curr['low'] > prev['low']:
                    direction = 1
                else:
                    direction = -1

            if direction == 1:
                # 向上: 取高高
                new_k = dict(prev)
                new_k['high'] = max(prev['high'], curr['high'])
                new_k['low'] = max(prev['low'], curr['low'])
                new_k['date'] = curr['date']  # 保留后者的日期
                new_k['close'] = curr['close']
                new_k['vol'] = curr.get('vol', 0)
                result[-1] = new_k
            else:
                # 向下: 取低低
                new_k = dict(prev)
                new_k['high'] = min(prev['high'], curr['high'])
                new_k['low'] = min(prev['low'], curr['low'])
                new_k['date'] = curr['date']
                new_k['close'] = curr['close']
                new_k['vol'] = curr.get('vol', 0)
                result[-1] = new_k
        else:
            # 无包含关系，判断方向
            if curr['high'] > prev['high']:
                direction = 1
            else:
                direction = -1
            result.append(dict(curr))

    return result


def find_fractals(klines: list) -> list:
    """识别顶底分型"""
    fractals = []
    for i in range(1, len(klines) - 1):
        prev = klines[i - 1]
        curr = klines[i]
        next_k = klines[i + 1]

        if curr['high'] > prev['high'] and curr['high'] > next_k['high'] and \
           curr['low'] > prev['low'] and curr['low'] > next_k['low']:
            fractals.append({
                'index': i, 'type': 'top', 'date': curr['date'],
                'high': curr['high'], 'low': curr['low'],
                'value': curr['high']
            })
        elif curr['low'] < prev['low'] and curr['low'] < next_k['low'] and \
             curr['high'] < prev['high'] and curr['high'] < next_k['high']:
            fractals.append({
                'index': i, 'type': 'bottom', 'date': curr['date'],
                'high': curr['high'], 'low': curr['low'],
                'value': curr['low']
            })

    return fractals


def find_strokes(fractals: list, klines: list) -> list:
    """划分笔: 相邻顶底分型之间，至少5根(含处理后)K线"""
    if len(fractals) < 2:
        return []

    strokes = []
    # 合并相邻同类型分型
    merged = [fractals[0]]
    for f in fractals[1:]:
        last = merged[-1]
        if last['type'] == f['type']:
            # 同类型: 顶取最高，底取最低
            if f['type'] == 'top' and f['value'] > last['value']:
                merged[-1] = f
            elif f['type'] == 'bottom' and f['value'] < last['value']:
                merged[-1] = f
        else:
            merged.append(f)

    # 构建笔: 顶底交替
    for i in range(1, len(merged)):
        prev = merged[i - 1]
        curr = merged[i]
        kline_count = curr['index'] - prev['index'] + 1

        if kline_count >= 4:  # 包含处理后至少4根(3根分型+至少1根中间)
            strokes.append({
                'start_date': prev['date'], 'start_value': prev['value'],
                'start_type': prev['type'],
                'end_date': curr['date'], 'end_value': curr['value'],
                'end_type': curr['type'],
                'direction': 'up' if prev['type'] == 'bottom' else 'down',
                'kline_count': kline_count
            })

    return strokes


def find_segments(strokes: list) -> list:
    """划分线段: 至少3笔，被特征序列破坏"""
    if len(strokes) < 3:
        return []

    segments = []
    seg_start = 0

    for i in range(2, len(strokes)):
        # 简化判断: 3笔构成线段
        s1 = strokes[i - 2]
        s2 = strokes[i - 1]
        s3 = strokes[i]

        # 判断特征序列是否破坏
        if s3['end_value'] < s1['end_value'] if s1['direction'] == 'up' else s3['end_value'] > s1['end_value']:
            # 线段被破坏
            segments.append({
                'start_date': strokes[seg_start]['start_date'],
                'start_value': strokes[seg_start]['start_value'],
                'end_date': s2['end_date'],
                'end_value': s2['end_value'],
                'direction': 'up' if strokes[seg_start]['start_type'] == 'bottom' else 'down',
                'stroke_count': i - seg_start
            })
            seg_start = i - 1

    # 最后一段
    if seg_start < len(strokes) - 1:
        segments.append({
            'start_date': strokes[seg_start]['start_date'],
            'start_value': strokes[seg_start]['start_value'],
            'end_date': strokes[-1]['end_date'],
            'end_value': strokes[-1]['end_value'],
            'direction': 'up' if strokes[seg_start]['start_type'] == 'bottom' else 'down',
            'stroke_count': len(strokes) - seg_start
        })

    return segments


def find_pivots(strokes: list) -> list:
    """识别中枢: 至少3笔的价格重叠区间"""
    if len(strokes) < 3:
        return []

    pivots = []
    i = 0
    while i <= len(strokes) - 3:
        window = strokes[i:i + 3]
        # 计算重叠区间
        highs = [min(s['start_value'], s['end_value']) for s in window]  # 笔的低点
        lows = [max(s['start_value'], s['end_value']) for s in window]   # 笔的高点取低
        # 中枢: 3笔高点的最低值 ~ 3笔低点的最高值
        zz_high = max(min(s['start_value'], s['end_value']) for s in window)
        zz_low = min(max(s['start_value'], s['end_value']) for s in window)

        if zz_low < zz_high:  # 有重叠
            # 扩展中枢: 后续笔也进入重叠区
            j = i + 3
            while j < len(strokes):
                s = strokes[j]
                s_high = max(s['start_value'], s['end_value'])
                s_low = min(s['start_value'], s['end_value'])
                if s_low <= zz_high and s_high >= zz_low:
                    j += 1
                else:
                    break

            pivots.append({
                'start_date': strokes[i]['start_date'],
                'end_date': strokes[min(j - 1, len(strokes) - 1)]['end_date'],
                'high': zz_high,
                'low': zz_low,
                'stroke_count': j - i,
                'level': 'current'
            })
            i = j
        else:
            i += 1

    return pivots


def calc_macd(closes: list, fast: int = 12, slow: int = 26, signal: int = 9) -> dict:
    """计算MACD"""
    if len(closes) < slow + signal:
        return {'dif': [], 'dea': [], 'macd_bar': [], 'areas': []}

    # EMA
    def ema(data, period):
        result = [data[0]]
        k = 2 / (period + 1)
        for d in data[1:]:
            result.append(d * k + result[-1] * (1 - k))
        return result

    ema_fast = ema(closes, fast)
    ema_slow = ema(closes, slow)
    dif = [f - s for f, s in zip(ema_fast, ema_slow)]
    dea = ema(dif, signal)
    macd_bar = [2 * (d - e) for d, e in zip(dif, dea)]

    # 计算MACD面积段
    areas = []
    if macd_bar:
        start = 0
        sign = 1 if macd_bar[0] >= 0 else -1
        for i in range(1, len(macd_bar)):
            curr_sign = 1 if macd_bar[i] >= 0 else -1
            if curr_sign != sign:
                area = sum(abs(x) for x in macd_bar[start:i])
                areas.append({'start': start, 'end': i - 1, 'sign': sign, 'area': area})
                start = i
                sign = curr_sign
        area = sum(abs(x) for x in macd_bar[start:len(macd_bar)])
        areas.append({'start': start, 'end': len(macd_bar) - 1, 'sign': sign, 'area': area})

    return {'dif': dif, 'dea': dea, 'macd_bar': macd_bar, 'areas': areas}


def check_divergence(macd_data: dict, strokes: list, pivots: list) -> dict:
    """判断背驰"""
    areas = macd_data['areas']
    if len(areas) < 2:
        return {'top_div': False, 'bottom_div': False, 'reason': 'MACD面积段不足'}

    # 取最后两段同方向面积比较
    last_area = areas[-1]
    # 找前一段同方向面积
    prev_same = None
    for a in reversed(areas[:-1]):
        if a['sign'] == last_area['sign']:
            prev_same = a
            break

    result = {'top_div': False, 'bottom_div': False, 'reason': '', 'last_area': 0, 'prev_area': 0}

    if prev_same is None:
        result['reason'] = '无可比较的前段'
        return result

    result['last_area'] = last_area['area']
    result['prev_area'] = prev_same['area']

    # 背驰: 后段面积 < 前段面积 且 价格创新高/新低
    if last_area['sign'] == 1 and last_area['area'] < prev_same['area']:
        result['top_div'] = True
        result['reason'] = f'顶背驰: 末段MACD面积({last_area["area"]:.2f}) < 前段({prev_same["area"]:.2f})'
    elif last_area['sign'] == -1 and last_area['area'] < prev_same['area']:
        result['bottom_div'] = True
        result['reason'] = f'底背驰: 末段MACD面积({last_area["area"]:.2f}) < 前段({prev_same["area"]:.2f})'
    else:
        result['reason'] = f'无背驰: 末段({last_area["area"]:.2f}) vs 前段({prev_same["area"]:.2f})'

    return result


def identify_buy_sell_points(strokes: list, pivots: list, divergence: dict, last_close: float) -> dict:
    """识别买卖点"""
    result = {
        'buy_point': None,  # 'first', 'second', 'third'
        'sell_point': None,
        'reason': '',
        'target_up': 0,
        'target_down': 0,
        'stop_loss': 0
    }

    if not pivots or not strokes:
        result['reason'] = '数据不足，无法判断买卖点'
        return result

    last_pivot = pivots[-1]
    last_stroke = strokes[-1]
    prev_stroke = strokes[-2] if len(strokes) >= 2 else None

    pivot_mid = (last_pivot['high'] + last_pivot['low']) / 2

    # ---- 买点判断 ----
    if divergence['bottom_div']:
        # 底背驰 + 在中枢下方 → 一买
        if last_close < last_pivot['low']:
            result['buy_point'] = 'first'
            result['reason'] = (
                f'一买: 日线底背驰成立，价格({last_close:.2f})在中枢[{last_pivot["low"]:.2f}, '
                f'{last_pivot["high"]:.2f}]下方，空头力竭'
            )
            result['target_up'] = last_pivot['high']
            result['stop_loss'] = last_stroke['end_value'] * 0.97
        # 底背驰 + 在中枢内部 → 观望
        else:
            result['reason'] = '底背驰但价格在中枢内，等待明确方向'
    elif last_stroke['direction'] == 'up' and prev_stroke:
        # 向上笔 + 回调不破前低 → 二买
        if prev_stroke['direction'] == 'down' and last_stroke['end_value'] > prev_stroke['start_value']:
            if last_close > last_pivot['low']:
                result['buy_point'] = 'second'
                result['reason'] = (
                    f'二买: 向上笔回调不破前低({prev_stroke["start_value"]:.2f})，'
                    f'确认反转，价格在中枢上方'
                )
                result['target_up'] = last_pivot['high'] * 1.05
                result['stop_loss'] = prev_stroke['start_value']
        # 回调不进中枢 → 三买
        if last_close > last_pivot['high'] and last_stroke['direction'] == 'up':
            result['buy_point'] = 'third'
            result['reason'] = (
                f'三买: 价格({last_close:.2f})在中枢[{last_pivot["low"]:.2f}, '
                f'{last_pivot["high"]:.2f}]上方，回调不进中枢，趋势延续'
            )
            result['target_up'] = last_close * 1.10
            result['stop_loss'] = last_pivot['high']

    # ---- 卖点判断 ----
    if divergence['top_div']:
        if last_close > last_pivot['high']:
            result['sell_point'] = 'first'
            result['reason'] += (
                f' | 一卖: 日线顶背驰成立，价格({last_close:.2f})在中枢上方，多头力竭'
            )
            result['target_down'] = last_pivot['low']
            result['stop_loss'] = last_stroke['end_value'] * 1.03
    elif last_stroke['direction'] == 'down' and prev_stroke:
        if prev_stroke['direction'] == 'up' and last_stroke['end_value'] < prev_stroke['start_value']:
            if last_close < last_pivot['high']:
                result['sell_point'] = 'second'
                result['reason'] += f' | 二卖: 反弹不破前高，确认反转'
        if last_close < last_pivot['low']:
            result['sell_point'] = 'third'
            result['reason'] += f' | 三卖: 价格在中枢下方，趋势延续'

    if not result['reason']:
        result['reason'] = '当前无明确买卖点，处于盘整或趋势延续中'

    return result


def evaluate_probability(buy_sell: dict, divergence: dict, pivots: list,
                         strokes: list, last_close: float) -> dict:
    """评估多空概率"""
    bull_score = 50  # 基准50
    bear_score = 50

    factors_bull = []
    factors_bear = []

    # 底背驰 +25
    if divergence['bottom_div']:
        bull_score += 25
        factors_bull.append(('底背驰成立', 25))

    # 顶背驰 +25
    if divergence['top_div']:
        bear_score += 25
        factors_bear.append(('顶背驰成立', 25))

    # 买卖点
    if buy_sell['buy_point'] == 'first':
        bull_score += 20
        factors_bull.append(('一买(趋势底背驰)', 20))
    elif buy_sell['buy_point'] == 'second':
        bull_score += 15
        factors_bull.append(('二买(确认反转)', 15))
    elif buy_sell['buy_point'] == 'third':
        bull_score += 18
        factors_bull.append(('三买(趋势延续)', 18))

    if buy_sell['sell_point'] == 'first':
        bear_score += 20
        factors_bear.append(('一卖(趋势顶背驰)', 20))
    elif buy_sell['sell_point'] == 'second':
        bear_score += 15
        factors_bear.append(('二卖(确认反转)', 15))
    elif buy_sell['sell_point'] == 'third':
        bear_score += 18
        factors_bear.append(('三卖(趋势延续)', 18))

    # 中枢位置
    if pivots:
        last_pivot = pivots[-1]
        if last_close > last_pivot['high']:
            bull_score += 10
            factors_bull.append(('在中枢上方', 10))
        elif last_close < last_pivot['low']:
            bear_score += 10
            factors_bear.append(('在中枢下方', 10))

    # 趋势方向
    if len(strokes) >= 2:
        last_2 = [s['direction'] for s in strokes[-2:]]
        if last_2.count('up') == 2:
            bull_score += 10
            factors_bull.append(('连续向上笔', 10))
        elif last_2.count('down') == 2:
            bear_score += 10
            factors_bear.append(('连续向下笔', 10))

    # 归一化
    total = bull_score + bear_score
    bull_prob = bull_score / total
    bear_prob = bear_score / total

    # 限制范围
    bull_prob = max(0.15, min(0.85, bull_prob))
    bear_prob = 1 - bull_prob

    return {
        'bull_prob': round(bull_prob, 3),
        'bear_prob': round(bear_prob, 3),
        'bull_factors': factors_bull,
        'bear_factors': factors_bear
    }


def kelly_position(prob: dict, buy_sell: dict, last_close: float) -> dict:
    """凯利公式计算仓位"""
    p = prob['bull_prob']
    q = prob['bear_prob']

    # 计算盈亏比
    target_up = buy_sell.get('target_up', last_close * 1.05)
    stop_loss = buy_sell.get('stop_loss', last_close * 0.95)

    if stop_loss <= 0 or last_close <= 0:
        return {'f_star': 0, 'half_kelly': 0, 'b': 0, 'reason': '数据异常'}

    profit_pct = (target_up - last_close) / last_close
    loss_pct = (last_close - stop_loss) / last_close

    if loss_pct <= 0:
        return {'f_star': 0, 'half_kelly': 0, 'b': 0, 'reason': '止损位异常'}

    b = profit_pct / loss_pct  # 盈亏比

    # 凯利公式: f* = (p*b - q) / b
    f_star = (p * b - q) / b if b > 0 else 0
    f_star = max(0, min(1, f_star))

    # 半凯利
    half_kelly = f_star / 2

    return {
        'f_star': round(f_star, 4),
        'half_kelly': round(half_kelly, 4),
        'b': round(b, 3),
        'profit_pct': round(profit_pct * 100, 2),
        'loss_pct': round(loss_pct * 100, 2),
        'target_up': round(target_up, 2),
        'stop_loss': round(stop_loss, 2),
        'capital_20w': round(half_kelly * 200000, 0),  # 20万的建议仓位
        'reason': f'f* = ({p:.1%} × {b:.2f} - {q:.1%}) / {b:.2f} = {f_star:.1%}, 半凯利={half_kelly:.1%}'
    }


def run_analysis(klines: list) -> dict:
    """完整缠论分析"""
    if len(klines) < 10:
        return {'error': 'K线数据不足(至少需要10根)'}

    closes = [k['close'] for k in klines]
    last_close = closes[-1]
    last_date = klines[-1]['date']

    # 1. K线包含处理
    processed = contain_process(klines)

    # 2. 识别分型
    fractals = find_fractals(processed)

    # 3. 划分笔
    strokes = find_strokes(fractals, processed)

    # 4. 划分线段
    segments = find_segments(strokes)

    # 5. 识别中枢
    pivots = find_pivots(strokes)

    # 6. MACD计算
    macd_data = calc_macd(closes)

    # 7. 背驰判断
    divergence = check_divergence(macd_data, strokes, pivots)

    # 8. 买卖点识别
    buy_sell = identify_buy_sell_points(strokes, pivots, divergence, last_close)

    # 9. 多空概率
    probability = evaluate_probability(buy_sell, divergence, pivots, strokes, last_close)

    # 10. 凯利公式
    kelly = kelly_position(probability, buy_sell, last_close)

    return {
        'summary': {
            'last_date': last_date,
            'last_close': last_close,
            'processed_klines': len(processed),
            'fractal_count': len(fractals),
            'stroke_count': len(strokes),
            'segment_count': len(segments),
            'pivot_count': len(pivots),
        },
        'last_pivot': pivots[-1] if pivots else None,
        'last_stroke': strokes[-1] if strokes else None,
        'last_segment': segments[-1] if segments else None,
        'divergence': divergence,
        'buy_sell': buy_sell,
        'probability': probability,
        'kelly': kelly,
        'fractals_count': {'top': sum(1 for f in fractals if f['type'] == 'top'),
                           'bottom': sum(1 for f in fractals if f['type'] == 'bottom')},
        'all_pivots': pivots,
        'all_strokes': strokes,
    }


def main():
    if len(sys.argv) < 2:
        print(json.dumps({'error': '用法: python3 chan_theory.py "<JSON_KLINE_DATA>"'}))
        sys.exit(1)

    try:
        klines = json.loads(sys.argv[1])
    except json.JSONDecodeError as e:
        print(json.dumps({'error': f'JSON解析失败: {e}'}))
        sys.exit(1)

    # 验证数据
    required_keys = {'date', 'open', 'high', 'low', 'close'}
    for i, k in enumerate(klines):
        k['vol'] = k.get('vol', k.get('amount', 0))
        if not required_keys.issubset(k.keys()):
            print(json.dumps({'error': f'第{i}条数据缺少字段, 需要: {required_keys}'}))
            sys.exit(1)
        # 确保数值类型
        for key in ['open', 'high', 'low', 'close', 'vol']:
            k[key] = float(k[key])

    result = run_analysis(klines)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
