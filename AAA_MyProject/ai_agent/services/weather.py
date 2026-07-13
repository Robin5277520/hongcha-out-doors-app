import httpx
from ai_agent.config import get_settings

settings = get_settings()

# 和风天气主要城市 ID 对照表（免费版 GeoAPI 不可用时使用）
# ID 格式: 101XXYYZZ，完整列表参考 https://github.com/qwd/LocationList
CITY_IDS: dict[str, str] = {
    "北京": "101010100", "北京市": "101010100",
    "上海": "101020100", "上海市": "101020100",
    "广州": "101280101", "广州市": "101280101",
    "深圳": "101280601", "深圳市": "101280601",
    "成都": "101270101", "成都市": "101270101",
    "杭州": "101210101", "杭州市": "101210101",
    "武汉": "101200101", "武汉市": "101200101",
    "西安": "101110101", "西安市": "101110101",
    "重庆": "101040100", "重庆市": "101040100",
    "南京": "101190101", "南京市": "101190101",
    "天津": "101030100", "天津市": "101030100",
    "苏州": "101190401", "苏州市": "101190401",
    "长沙": "101250101", "长沙市": "101250101",
    "郑州": "101180101", "郑州市": "101180101",
    "东莞": "101281601", "东莞市": "101281601",
    "青岛": "101120201", "青岛市": "101120201",
    "沈阳": "101070101", "沈阳市": "101070101",
    "宁波": "101210401", "宁波市": "101210401",
    "昆明": "101290101", "昆明市": "101290101",
    "大连": "101070201", "大连市": "101070201",
    "厦门": "101230201", "厦门市": "101230201",
    "合肥": "101220101", "合肥市": "101220101",
    "佛山": "101280800", "佛山市": "101280800",
    "福州": "101230101", "福州市": "101230101",
    "哈尔滨": "101050101", "哈尔滨市": "101050101",
    "济南": "101120101", "济南市": "101120101",
    "温州": "101210701", "温州市": "101210701",
    "长春": "101060101", "长春市": "101060101",
    "石家庄": "101090101", "石家庄市": "101090101",
    "常州": "101191101", "常州市": "101191101",
    "泉州": "101230501", "泉州市": "101230501",
    "南宁": "101300101", "南宁市": "101300101",
    "贵阳": "101260101", "贵阳市": "101260101",
    "南昌": "101240101", "南昌市": "101240101",
    "太原": "101100101", "太原市": "101100101",
    "烟台": "101120501", "烟台市": "101120501",
    "嘉兴": "101210301", "嘉兴市": "101210301",
    "南通": "101190501", "南通市": "101190501",
    "金华": "101210901", "金华市": "101210901",
    "珠海": "101280701", "珠海市": "101280701",
    "惠州": "101280301", "惠州市": "101280301",
    "徐州": "101190801", "徐州市": "101190801",
    "海口": "101310101", "海口市": "101310101",
    "乌鲁木齐": "101130101", "乌鲁木齐市": "101130101",
    "兰州": "101160101", "兰州市": "101160101",
    "呼和浩特": "101080101", "呼和浩特市": "101080101",
    "银川": "101170101", "银川市": "101170101",
    "西宁": "101150101", "西宁市": "101150101",
    "拉萨": "101140101", "拉萨市": "101140101",
    "三亚": "101310201", "三亚市": "101310201",
    "桂林": "101300501", "桂林市": "101300501",
    "洛阳": "101180901", "洛阳市": "101180901",
    "威海": "101121301", "威海市": "101121301",
    "中山": "101281701", "中山市": "101281701",
    "无锡": "101190201", "无锡市": "101190201",
}

def _find_city_id_local(location: str) -> str | None:
    """根据城市名查找本地城市 ID 对照表，支持模糊匹配"""
    if location in CITY_IDS:
        return CITY_IDS[location]
    for name, cid in CITY_IDS.items():
        if name.rstrip("市") == location:
            return cid
    for name, cid in CITY_IDS.items():
        if name.rstrip("市") in location or location in name:
            return cid
    return None

async def _find_city_id_geo(location: str) -> str | None:
    """通过和风天气 GeoAPI 查找城市 ID"""
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            host = _host()
            resp = await client.get(
                f"{host}/geo/v2/city/lookup",
                params={"location": location, "key": settings.weather_api_key},
            )
            if resp.status_code == 200:
                data = resp.json()
                if data.get("code") == "200" and data.get("location"):
                    return data["location"][0]["id"]
    except Exception:
        pass
    return None

async def _find_city_id(location: str) -> str | None:
    """查找城市 ID：优先本地表，查不到则走 GeoAPI"""
    cid = _find_city_id_local(location)
    if cid:
        return cid
    return await _find_city_id_geo(location)

def _host() -> str:
    """获取和风天气API域名，优先使用用户配置的专属Host"""
    host = settings.weather_api_host
    if not host or host == "your_api_host_here.qweatherapi.com":
        return "https://devapi.qweather.com"
    return f"https://{host}"

async def get_weather(location: str) -> dict:
    """获取天气信息（使用和风天气免费版API）"""
    if not settings.weather_api_key or settings.weather_api_key == "your_weather_api_key_here":
        return {"code": "error", "error": "未配置和风天气API Key，请在 .env 中设置 WEATHER_API_KEY"}

    city_id = await _find_city_id(location)
    if not city_id:
        return {"code": "error", "error": f"未找到城市: {location}，请尝试只输入城市名，如'北京'而非'北京市朝阳区'"}

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            host = _host()
            resp = await client.get(
                f"{host}/v7/weather/now",
                params={"location": city_id, "key": settings.weather_api_key},
            )
            if resp.status_code != 200:
                return {"code": "error", "error": f"天气查询HTTP错误: {resp.status_code}"}

            return resp.json()
    except httpx.RequestError as e:
        return {"code": "error", "error": f"天气服务网络请求失败: {e}"}


async def format_weather(result: dict, location: str) -> str:
    """格式化天气结果为可读文本"""
    if result.get("code") != "200":
        return f"天气查询失败: {result.get('error', '未知错误')}"
    now = result.get("now", {})
    temp = now.get("temp", "N/A")
    text = now.get("text", "N/A")
    wind_dir = now.get("windDir", "N/A")
    wind_scale = now.get("windScale", "N/A")
    humidity = now.get("humidity", "N/A")
    feels_like = now.get("feelsLike", "N/A")
    return (
        f"{location}当前天气: {text}\n"
        f"温度: {temp}°C (体感 {feels_like}°C)\n"
        f"风向: {wind_dir}\n"
        f"风力: {wind_scale}级\n"
        f"湿度: {humidity}%"
    )
