
import pandas as pd
import numpy as np
from pytdx.hq import TdxHq_API
import warnings
warnings.filterwarnings('ignore')

api = TdxHq_API()
servers = [
    ('180.153.18.170', 7709),
    ('119.147.212.81', 7709),
    ('47.103.48.45', 7709),
    ('218.75.126.9', 7709),
    ('115.238.56.198', 7709),
    ('124.160.88.183', 7709),
]

for host, port in servers:
    try:
        if api.connect(host, port, time_out=5):
            break
    except:
        continue

# Hardcoded active A-share codes (get_security_list returns None on most servers)
known_codes = [
    # SH main board blue chips
    (1,'600519'),(1,'600036'),(1,'600276'),(1,'600900'),(1,'601318'),
    (1,'600030'),(1,'601166'),(1,'600000'),(1,'600585'),(1,'600887'),
    (1,'601888'),(1,'600809'),(1,'601012'),(1,'600016'),(1,'601398'),
    (1,'600309'),(1,'601857'),(1,'600050'),(1,'601601'),(1,'601628'),
    (1,'601988'),(1,'600104'),(1,'600436'),(1,'601899'),(1,'600346'),
    (1,'600690'),(1,'601668'),(1,'601939'),(1,'601288'),(1,'600048'),
    # SH tech/manufacturing
    (1,'600487'),(1,'600522'),(1,'603501'),(1,'603986'),(1,'600183'),
    (1,'603259'),(1,'600745'),(1,'603160'),(1,'600584'),(1,'601138'),
    (1,'600100'),(1,'603043'),(1,'603290'),(1,'600845'),(1,'603005'),
    (1,'603085'),(1,'600588'),(1,'601799'),(1,'603416'),(1,'603833'),
    (1,'601127'),(1,'603185'),(1,'600031'),(1,'600089'),(1,'601236'),
    (1,'600941'),(1,'601088'),(1,'600018'),(1,'601006'),(1,'601211'),
    (1,'601766'),(1,'601633'),(1,'601985'),
    # SH 688 KCB
    (1,'688256'),(1,'688981'),(1,'688041'),(1,'688008'),(1,'688012'),
    (1,'688036'),(1,'688111'),(1,'688396'),(1,'688561'),(1,'688187'),
    (1,'688022'),(1,'688200'),(1,'688188'),(1,'688122'),(1,'688268'),
    (1,'688082'),(1,'688019'),(1,'688180'),(1,'688303'),(1,'688327'),
    # SZ 300 growth board
    (0,'300308'),(0,'300502'),(0,'300750'),(0,'300059'),(0,'300476'),
    (0,'300394'),(0,'300015'),(0,'300124'),(0,'300014'),(0,'300033'),
    (0,'300024'),(0,'300496'),(0,'300782'),(0,'300408'),(0,'300413'),
    (0,'300316'),(0,'300142'),(0,'300136'),(0,'300034'),(0,'300070'),
    (0,'300274'),(0,'300223'),(0,'300450'),(0,'300498'),(0,'300315'),
    (0,'300377'),(0,'300433'),(0,'300285'),(0,'300458'),(0,'300529'),
    (0,'300146'),(0,'300207'),(0,'300010'),(0,'300017'),(0,'300327'),
    (0,'300265'),(0,'300959'),(0,'300736'),(0,'301197'),(0,'300449'),
    (0,'300661'),(0,'300788'),(0,'300598'),(0,'300628'),(0,'300501'),
    (0,'300699'),(0,'300676'),(0,'300655'),(0,'300516'),(0,'300554'),
    # SZ 002 SME
    (0,'002475'),(0,'002384'),(0,'002281'),(0,'000988'),(0,'002371'),
    (0,'002230'),(0,'002241'),(0,'002415'),(0,'002352'),(0,'002460'),
    (0,'002466'),(0,'002470'),(0,'002493'),(0,'002555'),(0,'002594'),
    (0,'002601'),(0,'002602'),(0,'002714'),(0,'002812'),(0,'002916'),
    (0,'002945'),(0,'002120'),(0,'002129'),(0,'002156'),(0,'002179'),
    (0,'002185'),(0,'002202'),(0,'002372'),(0,'002405'),(0,'002456'),
    (0,'002459'),(0,'002463'),(0,'002508'),(0,'002512'),(0,'002531'),
    (0,'002557'),(0,'002607'),(0,'002709'),(0,'002756'),(0,'002841'),
    (0,'002920'),(0,'002926'),(0,'002938'),(0,'002989'),(0,'002991'),
    (0,'002993'),
    # SZ 000/001 main board
    (0,'000001'),(0,'000002'),(0,'000063'),(0,'000100'),(0,'000157'),
    (0,'000333'),(0,'000338'),(0,'000425'),(0,'000538'),(0,'000568'),
    (0,'000625'),(0,'000651'),(0,'000661'),(0,'000725'),(0,'000768'),
    (0,'000776'),(0,'000786'),(0,'000800'),(0,'000858'),(0,'000876'),
    (0,'000895'),(0,'000938'),(0,'000963'),(0,'000977'),(0,'001289'),
    (0,'001309'),(0,'001696'),(0,'001979'),(0,'002007'),(0,'003816'),
    # More active 301xxx
    (0,'301269'),(0,'301236'),(0,'301308'),(0,'301318'),(0,'301369'),
]

# Deduplicate
seen = set()
unique_codes = []
for m, c in known_codes:
    key = (m, c)
    if key not in seen:
        seen.add(key)
        unique_codes.append(key)

# Batch query
all_dfs = []
for i in range(0, len(unique_codes), 80):
    batch = unique_codes[i:i+80]
    try:
        df = api.to_df(api.get_security_quotes(batch))
        if df is not None and len(df) > 0 and 'price' in df.columns:
            all_dfs.append(df)
    except:
        pass

df_all = pd.concat(all_dfs, ignore_index=True)
df_all = df_all[(df_all['price'] > 0) & (df_all['last_close'] > 0) & (df_all['amount'] > 0)].copy()
df_all['change_pct'] = (df_all['price'] - df_all['last_close']) / df_all['last_close'] * 100
df_top = df_all.sort_values('amount', ascending=False).head(30)

# Signal detection
SN = {
    1: '底部放量突破', 2: '布林破底', 3: '低量运行', 4: '缺口不补',
    5: '连阴梯量反包', 6: '青龙戏水', 7: '七阳上阵', 8: '重锤落地',
    9: '阳穿多线', 10: '巨阳入海',
}

results = []
for _, row in df_top.iterrows():
    code = str(int(row['code'])).zfill(6)
    price = row['price']
    chg = row['change_pct']
    amt = row['amount'] / 100000
    mkt = 1 if code.startswith('6') else 0

    try:
        df_k = api.to_df(api.get_security_bars(9, mkt, code, 0, 30))
        if df_k is None or len(df_k) < 15:
            continue
    except:
        continue

    df_k = df_k.copy().reset_index(drop=True)
    df_k['ma5'] = df_k['close'].rolling(5).mean()
    df_k['ma10'] = df_k['close'].rolling(10).mean()
    df_k['ma20'] = df_k['close'].rolling(20).mean()
    df_k['vol_ma5'] = df_k['vol'].rolling(5).mean()
    df_k['vol_ma10'] = df_k['vol'].rolling(10).mean()
    df_k['boll_mid'] = df_k['close'].rolling(20).mean()
    std20 = df_k['close'].rolling(20).std()
    df_k['boll_up'] = df_k['boll_mid'] + 2 * std20
    df_k['boll_dn'] = df_k['boll_mid'] - 2 * std20
    ema12 = df_k['close'].ewm(span=12).mean()
    ema26 = df_k['close'].ewm(span=26).mean()
    df_k['dif'] = ema12 - ema26
    df_k['dea'] = df_k['dif'].ewm(span=9).mean()
    df_k['macd_bar'] = (df_k['dif'] - df_k['dea']) * 2

    n = len(df_k)
    L = df_k.iloc[-1]
    P = df_k.iloc[-2]
    matched = []

    # 1: bottom breakout
    if n >= 20 and not pd.isna(df_k['vol_ma5'].iloc[-1]) and df_k['vol_ma5'].iloc[-1] > 0:
        low_20 = df_k['low'].iloc[-20:].min()
        vr = L['vol'] / df_k['vol_ma5'].iloc[-1]
        if L['close'] < low_20 * 1.12 and vr > 1.8 and L['close'] > L['open'] and L['close'] > L['ma5']:
            matched.append(1)

    # 2: bollinger touch lower
    if not pd.isna(L['boll_dn']):
        if L['low'] <= L['boll_dn'] and L['close'] > L['boll_dn']:
            matched.append(2)

    # 3: low volume trend continuation
    if n >= 10 and not pd.isna(df_k['vol_ma10'].iloc[-1]) and df_k['vol_ma10'].iloc[-1] > 0:
        vr = df_k['vol_ma5'].iloc[-1] / df_k['vol_ma10'].iloc[-1]
        if vr < 0.7 and L['close'] > df_k['close'].iloc[-5]:
            matched.append(3)

    # 4: unfilled gap up (>1%)
    if n >= 5:
        for i in range(n-5, n-1):
            if i > 0:
                prev_close = df_k['close'].iloc[i-1]
                gap = df_k['open'].iloc[i] - prev_close
                if gap > prev_close * 0.01:
                    support = prev_close
                    filled = any(df_k['low'].iloc[j] <= support for j in range(i+1, n))
                    if not filled:
                        matched.append(4)
                        break

    # 5: declining volume down days + reversal
    if n >= 5:
        consec = 0
        for i in range(n-1, 0, -1):
            if df_k['close'].iloc[i] < df_k['open'].iloc[i]:
                consec += 1
            else:
                break
        if consec >= 3:
            vols = [df_k['vol'].iloc[n-i] for i in range(1, consec+1)]
            decr = all(vols[i] >= vols[i+1] for i in range(len(vols)-1))
            if decr and L['close'] > L['open'] and L['close'] > P['open']:
                matched.append(5)

    # 6: MACD dragon in water
    if n >= 20:
        dif_arr = df_k['dif'].values
        mb_arr = df_k['macd_bar'].values
        crossed = False
        for i in range(max(0,n-15), n-2):
            if i > 0 and dif_arr[i] > 0 and dif_arr[i-1] <= 0:
                crossed = True
                break
        if crossed and L['dif'] > -0.5 and L['dif'] < 2:
            if mb_arr[-1] > 0 and mb_arr[-2] <= 0:
                matched.append(6)

    # 7: 7+ consecutive bullish candles
    if n >= 7:
        cu = 0
        for i in range(n-1, 0, -1):
            if df_k['close'].iloc[i] > df_k['open'].iloc[i]:
                cu += 1
            else:
                break
        if cu >= 7:
            matched.append(7)

    # 8: hammer after decline - gap down then fill
    if n >= 10:
        for i in range(max(0,n-5), n):
            if i >= 2:
                gap_dn = df_k['open'].iloc[i] < df_k['close'].iloc[i-1] * 0.99
                if gap_dn and df_k['close'].iloc[i-1] < df_k['close'].iloc[i-3]:
                    gtop = df_k['close'].iloc[i-1]
                    filled = any(df_k['high'].iloc[j] >= gtop for j in range(i+1, n))
                    if filled:
                        matched.append(8)
                        break

    # 9: bullish candle crossing 2+ MAs
    if n >= 20 and not pd.isna(P['ma20']):
        if L['close'] > L['open']:
            cr = 0
            if P['close'] < P['ma5'] and L['close'] > L['ma5']: cr += 1
            if P['close'] < P['ma10'] and L['close'] > L['ma10']: cr += 1
            if P['close'] < P['ma20'] and L['close'] > L['ma20']: cr += 1
            if cr >= 2:
                matched.append(9)

    # 10: big bullish after gap down decline
    if n >= 6 and L['close'] > L['open'] and L['open'] < P['close']:
        body = L['close'] - L['open']
        rng = L['high'] - L['low']
        if rng > 0 and body/rng > 0.6:
            drops = 0
            for i in range(2, 5):
                if n-i >= 0 and df_k['close'].iloc[-i] < df_k['close'].iloc[-i-1]:
                    drops += 1
            if drops >= 2:
                matched.append(10)

    if matched:
        sig_str = ' | '.join([f"({s}){SN[s]}" for s in matched])
        results.append({
            'code': code, 'price': price, 'change_pct': chg,
            'amount': amt, 'signals': sig_str, 'count': len(matched),
        })

results.sort(key=lambda x: (-x['count'], -x['amount']))

print("="*60)
print("十全十美信号筛选结果")
print("="*60)
if not results:
    print("无触发信号")
else:
    for r in results:
        print(f"\n{r['code']} 现价:{r['price']:.2f} 涨跌:{r['change_pct']:+.2f}% 成交:{r['amount']:.0f}亿")
        print(f"  {r['count']}个信号: {r['signals']}")

api.disconnect()
