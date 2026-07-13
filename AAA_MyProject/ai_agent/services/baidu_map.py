import httpx
from ai_agent.config import get_settings

settings = get_settings()
BASE_URL = "https://api.map.baidu.com"

async def geocode(address: str) -> dict:
    """地址转坐标"""
    url = f"{BASE_URL}/geocoding/v3/"
    params = {
        "address": address,
        "output": "json",
        "ak": settings.baidu_map_ak,
    }
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params)
        return resp.json()

async def get_driving_route(origin: str, destination: str) -> dict:
    """驾车路径规划"""
    # 先获取坐标
    o = await geocode(origin)
    d = await geocode(destination)
    if o.get("status") != 0 or d.get("status") != 0:
        return {"error": "地址解析失败"}
    olng, olat = o["result"]["location"]["lng"], o["result"]["location"]["lat"]
    dlng, dlat = d["result"]["location"]["lng"], d["result"]["location"]["lat"]

    url = f"{BASE_URL}/direction/v2/driving"
    params = {
        "origin": f"{olat},{olng}",
        "destination": f"{dlat},{dlng}",
        "output": "json",
        "ak": settings.baidu_map_ak,
    }
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params)
        return resp.json()

async def search_places(query: str, region: str = "全国") -> dict:
    """地点检索（区域搜索）"""
    url = f"{BASE_URL}/place/v2/search"
    params = {
        "query": query,
        "region": region,
        "output": "json",
        "ak": settings.baidu_map_ak,
    }
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params)
        return resp.json()

async def search_nearby(query: str, lat: float, lng: float, radius: int = 3000) -> dict:
    """周边地点检索"""
    url = f"{BASE_URL}/place/v2/search"
    params = {
        "query": query,
        "location": f"{lat},{lng}",
        "radius": radius,
        "output": "json",
        "ak": settings.baidu_map_ak,
        "coord_type": "gcj02",
    }
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params)
        return resp.json()

async def format_search_results(result: dict, keyword: str) -> str:
    """格式化周边搜索结果为可读文本"""
    if result.get("status") != 0:
        return f"周边搜索失败: {result.get('message', '未知错误')}"
    results = result.get("results", [])
    if not results:
        return f"在您周围未找到与'{keyword}'相关的地点"
    lines = [f"为您找到以下与'{keyword}'相关的附近地点:"]
    for i, place in enumerate(results[:10], 1):
        name = place.get("name", "未知")
        addr = place.get("address", "")
        dist = place.get("detail_info", {}).get("distance", "")
        dist_str = f"（约{dist}米）" if dist else ""
        rating = place.get("detail_info", {}).get("overall_rating", "")
        rate_str = f" 评分{rating}" if rating else ""
        lines.append(f"{i}. {name}{rate_str} {dist_str}")
        if addr:
            lines.append(f"   地址: {addr}")
    return "\n".join(lines)

async def reverse_geocode(lat: float, lng: float) -> dict:
    """坐标转地址（逆地理编码），支持 gcj02 坐标系"""
    url = f"{BASE_URL}/reverse_geocoding/v3/"
    params = {
        "location": f"{lat},{lng}",
        "output": "json",
        "ak": settings.baidu_map_ak,
        "coordtype": "gcj02ll",
    }
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params)
        return resp.json()

async def format_reverse_geocode(result: dict) -> str:
    """格式化逆地理编码结果为可读文本"""
    if result.get("status") != 0:
        return f"位置解析失败: {result.get('message', '未知错误')}"
    addr = result.get("result", {}).get("formatted_address", "")
    business = result.get("result", {}).get("business", "")
    if addr:
        base = f"当前位置: {addr}"
        if business:
            base += f"（{business}附近）"
        return base
    return "无法解析当前位置"

async def format_route_result(result: dict) -> str:
    """格式化路线结果为可读文本"""
    if result.get("status") != 0:
        return f"路线查询失败: {result.get('message', '未知错误')}"
    route = result.get("result", {}).get("routes", [{}])[0]
    distance = route.get("distance", 0)
    duration = route.get("duration", 0)
    distance_km = distance / 1000
    duration_min = duration / 60
    steps = route.get("steps", [])
    step_texts = [s.get("instruction", "") for s in steps[:5]]
    return (
        f"总距离: {distance_km:.1f} 公里\n"
        f"预计时间: {duration_min:.0f} 分钟\n"
        f"路线: {' -> '.join(step_texts)}"
    )
