import json
import subprocess
import os

_NODE_EXE = r"C:\Program Files\nodejs\node.exe"
_FLYAI_BUNDLE = r"C:\Users\ASUS\AppData\Roaming\npm\node_modules\@fly-ai\flyai-cli\dist\flyai-bundle.cjs"

# Fallback if the hardcoded paths don't exist
if not os.path.exists(_NODE_EXE):
    _NODE_EXE = "node"
if not os.path.exists(_FLYAI_BUNDLE):
    _FLYAI_BUNDLE = os.path.expandvars(
        r"%APPDATA%\npm\node_modules\@fly-ai\flyai-cli\dist\flyai-bundle.cjs"
    )


def _run(command: str, args: list[str]) -> dict:
    """调用 flyai CLI 并返回解析后的 JSON"""
    cmd = [_NODE_EXE, _FLYAI_BUNDLE, command] + args
    result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', timeout=120)
    stdout = (result.stdout or "").strip()
    stderr = (result.stderr or "").strip()

    if stdout:
        try:
            data = json.loads(stdout)
            if isinstance(data, dict) and data.get("status") == 0:
                return data
        except json.JSONDecodeError:
            pass

    if result.returncode != 0:
        err = stderr or ""
        # Ignore libuv assertion noise, it happens after valid output
        if "Assertion failed" in err and not stdout:
            return {"status": -1, "error": err}
        if not stdout:
            return {"status": -1, "error": err or "Unknown error"}

    try:
        return json.loads(stdout)
    except json.JSONDecodeError:
        return {"status": -1, "error": f"JSON parse error: {stdout[:200]}"}


def search_hotel(dest_name: str, check_in_date: str = None,
                 check_out_date: str = None, poi_name: str = None,
                 max_price: int = None, hotel_stars: str = None) -> dict:
    """搜索酒店"""
    args = ["--dest-name", dest_name]
    if check_in_date:
        args += ["--check-in-date", check_in_date]
    if check_out_date:
        args += ["--check-out-date", check_out_date]
    if poi_name:
        args += ["--poi-name", poi_name]
    if max_price:
        args += ["--max-price", str(max_price)]
    if hotel_stars:
        args += ["--hotel-stars", hotel_stars]
    args += ["--sort", "rate_desc"]
    return _run("search-hotel", args)


def search_flight(origin: str, destination: str = None,
                  dep_date: str = None, back_date: str = None,
                  max_price: int = None, sort_type: str = "2") -> dict:
    """搜索机票"""
    args = ["--origin", origin]
    if destination:
        args += ["--destination", destination]
    if dep_date:
        args += ["--dep-date", dep_date]
    if back_date:
        args += ["--back-date", back_date]
    if max_price:
        args += ["--max-price", str(max_price)]
    args += ["--sort-type", sort_type]
    return _run("search-flight", args)


def search_train(origin: str, destination: str = None,
                 dep_date: str = None, max_price: int = None) -> dict:
    """搜索火车票"""
    args = ["--origin", origin]
    if destination:
        args += ["--destination", destination]
    if dep_date:
        args += ["--dep-date", dep_date]
    if max_price:
        args += ["--max-price", str(max_price)]
    return _run("search-train", args)


def search_poi(city_name: str, keyword: str = None,
               category: str = None, poi_level: int = None) -> dict:
    """搜索景区/景点"""
    args = ["--city-name", city_name]
    if keyword:
        args += ["--keyword", keyword]
    if category:
        args += ["--category", category]
    if poi_level:
        args += ["--poi-level", str(poi_level)]
    return _run("search-poi", args)


def ai_search(query: str) -> dict:
    """AI 语义搜索 / 行程规划"""
    return _run("ai-search", ["--query", query])


def keyword_search(query: str) -> dict:
    """关键词搜索，支持酒店名、景点名等"""
    return _run("keyword-search", ["--query", query])


def format_keyword_results(result: dict, query: str) -> str:
    """格式化关键词搜索结果"""
    if result.get("status") != 0:
        err = result.get("message") or result.get("error") or "未知错误"
        return f"搜索失败: {err}"
    items = result.get("data") or {}
    item_list = items.get("itemList", []) if isinstance(items, dict) else []
    if not item_list:
        return f'未找到与"{query}"相关的结果'
    lines = [f'**"{query}" 搜索结果**\n']
    for i, item in enumerate(item_list[:6], 1):
        info = item.get("info", {})
        title = info.get("title", "N/A")
        pic = info.get("picUrl", "")
        url = info.get("jumpUrl", "")
        star = info.get("star", "")
        lines.append(f"### {i}. {title}")
        if star:
            lines.append(f"- 星级: {star}星")
        if pic:
            lines.append(f"\n![]({pic})\n")
        if url:
            lines.append(f"[点击预订]({url})\n")
    msg = result.get("systemMessage", "")
    if msg:
        lines.append(f"\n{msg}")
    return "\n".join(lines)


def format_hotel_results(result: dict, dest: str) -> str:
    """格式化酒店搜索结果"""
    if result.get("status") != 0:
        return f"酒店搜索失败: {result.get('message') or result.get('error') or '未知错误'}"
    items = (result.get("data") or {}).get("itemList", [])
    if not items:
        return f"未在{dest}找到酒店"
    lines = [f"**{dest}酒店推荐** (按评分排序)\n"]
    for i, h in enumerate(items[:5], 1):
        lines.append(f"### {i}. {h.get('name', 'N/A')}")
        lines.append(f"- 价格: **{h.get('price', 'N/A')}**/晚")
        lines.append(f"- 星级: {h.get('star', 'N/A')}")
        score = h.get("score", "")
        if score:
            lines.append(f"- 评分: {score} ({h.get('scoreDesc', '')})")
        addr = h.get("address", "")
        if addr:
            lines.append(f"- 地址: {addr}")
        pic = h.get("mainPic", "")
        if pic:
            lines.append(f"\n![酒店图片]({pic})\n")
        url = h.get("detailUrl", "")
        if url:
            lines.append(f"[点击预订]({url})\n")
    msg = result.get("systemMessage", "")
    if msg:
        lines.append(f"\n{msg}")
    return "\n".join(lines)


def format_flight_results(result: dict) -> str:
    """格式化机票搜索结果"""
    if result.get("status") != 0:
        return f"机票搜索失败: {result.get('message') or result.get('error') or '未知错误'}"
    items = (result.get("data") or {}).get("itemList", [])
    if not items:
        return "未找到符合条件的航班"
    lines = ["**航班信息**\n"]
    for i, f in enumerate(items[:5], 1):
        journeys = f.get("journeys", [{}])
        seg = journeys[0].get("segments", [{}])[0] if journeys else {}
        lines.append(f"### {i}. {seg.get('marketingTransportName', '')}{seg.get('marketingTransportNo', '')}")
        lines.append(f"- {seg.get('depCityName', '')} → {seg.get('arrCityName', '')}")
        lines.append(f"- 出发: {seg.get('depDateTime', '')[:16]}")
        lines.append(f"- 到达: {seg.get('arrDateTime', '')[:16]}")
        lines.append(f"- 耗时: {journeys[0].get('totalDuration', 'N/A')}")
        lines.append(f"- 舱位: {seg.get('seatClassName', 'N/A')}")
        lines.append(f"- 价格: **{f.get('adultPrice', 'N/A')}**")
        pic = f.get("picUrl", "")
        if pic:
            lines.append(f"\n![]({pic})\n")
        url = f.get("jumpUrl", "")
        if url:
            lines.append(f"[点击预订]({url})\n")
    msg = result.get("systemMessage", "")
    if msg:
        lines.append(f"\n{msg}")
    return "\n".join(lines)


def format_poi_results(result: dict, city: str) -> str:
    """格式化景区搜索结果"""
    if result.get("status") != 0:
        return f"景区搜索失败: {result.get('message') or result.get('error') or '未知错误'}"
    items = (result.get("data") or {}).get("itemList", [])
    if not items:
        return f"未在{city}找到相关景区"
    lines = [f"**{city}景点推荐**\n"]
    for i, p in enumerate(items[:5], 1):
        lines.append(f"### {i}. {p.get('name', 'N/A')}")
        addr = p.get("address", "")
        if addr:
            lines.append(f"- 地址: {addr}")
        ticket = p.get("ticketInfo", {})
        if ticket and ticket.get("ticketName"):
            price = ticket.get("price", "N/A")
            lines.append(f"- 门票: {ticket.get('ticketName')}  {price}")
        pic = p.get("mainPic", "")
        if pic:
            lines.append(f"\n![景区图片]({pic})\n")
        url = p.get("jumpUrl", "")
        if url:
            lines.append(f"[点击预订]({url})\n")
    msg = result.get("systemMessage", "")
    if msg:
        lines.append(f"\n{msg}")
    return "\n".join(lines)


def format_train_results(result: dict) -> str:
    """格式化火车票搜索结果"""
    if result.get("status") != 0:
        return f"火车票搜索失败: {result.get('message') or result.get('error') or '未知错误'}"
    items = (result.get("data") or {}).get("itemList", [])
    if not items:
        return "未找到符合条件的火车票"
    lines = ["**火车票信息**\n"]
    for i, t in enumerate(items[:5], 1):
        journeys = t.get("journeys", [{}])
        seg = journeys[0].get("segments", [{}])[0] if journeys else {}
        lines.append(f"### {i}. {seg.get('marketingTransportNo', 'N/A')}")
        lines.append(f"- {seg.get('depCityName', '')} → {seg.get('arrCityName', '')}")
        lines.append(f"- 出发: {seg.get('depDateTime', '')[:16]} ({seg.get('depStationName', '')})")
        lines.append(f"- 到达: {seg.get('arrDateTime', '')[:16]} ({seg.get('arrStationName', '')})")
        lines.append(f"- 耗时: {journeys[0].get('totalDuration', 'N/A')}")
        lines.append(f"- 席位: {seg.get('seatClassName', 'N/A')}")
        lines.append(f"- 价格: **{t.get('adultPrice', 'N/A')}**")
        url = t.get("jumpUrl", "")
        if url:
            lines.append(f"[点击预订]({url})\n")
    msg = result.get("systemMessage", "")
    if msg:
        lines.append(f"\n{msg}")
    return "\n".join(lines)
