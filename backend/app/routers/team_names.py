"""球队中文映射 - 支持多联赛"""

# ==================== 瑞典超球队 ====================
SWE_TEAM_MAP = {
    "AFC Eskilstuna": "AFC埃斯基尔斯蒂纳",
    "AIK": "AIK索尔纳",
    "Atvidabergs": "阿特维达堡",
    "Brage": "IFK布罗姆",
    "Brommapojkarna": "布洛马波卡纳",
    "Dalkurd": "达尔库尔德",
    "Degerfors": "德格福斯",
    "Djurgarden": "迪格弗斯",
    "Elfsborg": "埃尔夫斯堡",
    "Falkenbergs": "法尔肯贝里",
    "GAIS": "GAIS哥德堡",
    "Gefle": "盖夫勒",
    "Goteborg": "IFK哥德堡",
    "Hacken": "哈肯",
    "Halmstad": "哈尔姆斯塔德",
    "Hammarby": "哈马比",
    "Helsingborg": "赫尔辛堡",
    "Jonkopings": "延雪平",
    "Kalmar": "卡尔马",
    "Landskrona": "兰斯科罗纳",
    "Ljungskile": "永斯基勒",
    "Malmo FF": "马尔默",
    "Mjallby": "米亚尔比",
    "Norrkoping": "北雪平",
    "Orebro": "厄勒布鲁",
    "Orgryte": "奥基夫",
    "Oster": "奥斯特",
    "Osters": "奥斯特斯",
    "Ostersunds": "奥斯特松德",
    "Sirius": "天狼星",
    "Sundsvall": "松兹瓦尔",
    "Syrianska": "叙利亚人",
    "Trelleborgs": "特雷勒堡",
    "Varberg": "瓦贝里",
    "Varnamo": "瓦纳莫",
    "Vasteras SK": "瓦斯特拉斯",
}

# ==================== 挪超球队 ====================
NOR_TEAM_MAP = {
    "Aalesund": "奥勒松",
    "Bodo/Glimt": "博德闪耀",
    "Brann": "布兰",
    "Bryne": "布兰尼",
    "Fredrikstad": "腓特烈斯塔",
    "Ham-Kam": "哈姆坎",
    "HamKam": "哈姆坎",
    "Hammerfest": "哈默菲斯特",
    "Haugesund": "海于格松",
    "Honefoss": "霍尼福斯",
    "Jerv": "耶尔夫",
    "KFUM Oslo": "KFUM奥斯陆",
    "Kongsvinger": "孔斯温厄尔",
    "Kristiansund": "克里斯蒂安松",
    "Lillestrom": "利勒斯特罗姆",
    "Mjondalen": "姆延达伦",
    "Molde": "莫尔德",
    "Moss": "莫斯",
    "Odd": "奥德",
    "Ranheim": "兰海姆",
    "Rosenborg": "罗森博格",
    "Sandefjord": "桑德菲奥德",
    "Sandnes": "桑尼斯",
    "Sarpsborg 08": "萨普斯堡",
    "Sogndal": "松达尔",
    "Stabaek": "斯达贝巴克",
    "Start": "斯塔特",
    "Stromsgodset": "斯特罗姆斯戈塞",
    "Tromso": "特罗姆瑟",
    "Ull/Kisa": "乌尔肯萨",
    "Valerenga": "瓦勒伦加",
    "Viking": "维京",
}

# ==================== 合并所有映射 ====================
TEAM_NAME_MAP = {}
TEAM_NAME_MAP.update(SWE_TEAM_MAP)
TEAM_NAME_MAP.update(NOR_TEAM_MAP)


def get_team_name_cn(en_name: str) -> str:
    """获取球队中文名"""
    return TEAM_NAME_MAP.get(en_name, en_name)


def translate_match(match: dict) -> dict:
    """翻译比赛记录中的球队名称"""
    result = dict(match)
    result["home_team"] = get_team_name_cn(result.get("home_team", ""))
    result["away_team"] = get_team_name_cn(result.get("away_team", ""))
    return result


def translate_matches(matches: list) -> list:
    """批量翻译比赛记录"""
    return [translate_match(m) for m in matches]


# 反向映射：中文名 -> 英文名
CN_TO_EN_MAP = {v: k for k, v in TEAM_NAME_MAP.items()}


def get_team_name_en(cn_name: str) -> str:
    """获取球队英文名（用于数据库查询）"""
    return CN_TO_EN_MAP.get(cn_name, cn_name)
