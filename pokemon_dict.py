# pokemon_dict.py

# 官方圖鑑字典 (強制全大寫)
SERIES_DICTIONARY = {
    "SV11BF": "漆黑伏特", "SV11WF": "純白閃焰", "SV10F": "火箭隊的榮耀", "SV9AF": "熱風競技場", "SV9F": "對戰搭檔",
    "SV8AF": "太晶慶典ex", "SV8F": "超電突圍", "SV7AF": "樂園騰龍", "SV7F": "星晶奇跡", "SV6AF": "黑夜漫遊者",
    "SV6F": "變幻假面", "SV5MF": "異度審判", "SV5KF": "狂野之力", "SV5AF": "緋紅薄霧", "SV4MF": "未來閃光",
    "SV4KF": "古代咆哮", "SV4AF": "閃色寶藏ex", "SV3F": "黯焰支配者", "SV3AF": "激狂駭浪", "SV2PF": "冰雪險境",
    "SV2DF": "螺旋暴擊", "SV2AF": "寶可夢卡牌151", "SV1VF": "紫ex", "SV1SF": "朱ex", "SV1AF": "三連音爆",
    "S12AF": "天地萬物VSTAR", "S12F": "思維激盪", "S11F": "迷途深淵", "S11AF": "白熱奧祕", "S10PF": "空間魔術師",
    "S10DF": "時間觀察者", "S10BF": "Pokémon GO", "S10AF": "黑暗亡靈", "S9AF": "對戰地區", "S9F": "星星誕生",
    "S8BF": "VMAX絕群壓軸", "S8AF": "25th Anniversary Collection", "S8F": "匯流藝術", "S7RF": "蒼空烈流", 
    "S7DF": "摩天巔峰", "S6KF": "漆黑幽魂", "S6HF": "銀白戰槍", "S6AF": "伊布英雄", "S5RF": "連擊大師", 
    "S5IF": "一擊大師", "S5AF": "雙璧戰士", "S4AF": "閃色明星V", "S4F": "驚天伏特攻擊",
    "SC2B": "無極力量", "SC2A": "無極力量", "SC1B": "劍&盾", "SC1A": "劍&盾",
    "AS6B": "傳說交鋒 SET B", "AS6A": "傳說交鋒 SET A", "AS5B": "雙倍爆擊 SET B", "AS5A": "雙倍爆擊 SET A",
    "AC2B": "美夢成真組合篇 SET B", "AC2A": "美夢成真組合篇 SET A", "AC1B": "眾星雲集組合篇 SET B", "AC1A": "眾星雲集組合篇 SET A",
    "M3F": "虛無歸零", "M2AF": "超級進化夢想ex", "M2F": "烈獄狂火X", "M1LF": "超級勇氣", "M1SF": "超級交響樂", "MCF": "初階牌組100對戰收藏"
}

def get_series_name(code):
    """智慧查表邏輯：提供給其他檔案呼叫"""
    code_clean = str(code).replace(" ", "").upper()
    if code_clean in SERIES_DICTIONARY:
        return SERIES_DICTIONARY[code_clean], code_clean
    if f"{code_clean}F" in SERIES_DICTIONARY:
        return SERIES_DICTIONARY[f"{code_clean}F"], f"{code_clean}F"
    return "未知系列", code_clean