import json
from langchain_core.tools import tool
from ai_agent.services import baidu_map, weather, wx_mini_program, fliggy

# 模块级变量，由 core.py 在每次 invoke 前设置
_user_location: dict = None

def set_user_location(location: dict):
    """设置用户当前位置，由 run_agent 在调用 agent 前设置"""
    global _user_location
    _user_location = location

@tool
async def get_current_location() -> str:
    """获取用户当前所在位置。返回用户当前的经纬度坐标和大致地址。当用户说'附近'、'周围'、'当前位置'、'我这里'等需要知道用户位置时才调用此工具。"""
    global _user_location
    if not _user_location:
        return "用户位置未知，请让用户告知当前所在城市或地址"
    lat = _user_location.get("lat")
    lng = _user_location.get("lng")
    result = await baidu_map.reverse_geocode(lat, lng)
    if result.get("status") == 0:
        addr = await baidu_map.format_reverse_geocode(result)
        return f"{addr}\n坐标: {lat}, {lng}"
    return f"用户坐标: lat={lat}, lng={lng}（百度地图AK未配置或逆地理编码失败，无法获取详细地址）"

@tool
async def search_nearby(keyword: str) -> str:
    """搜索用户当前位置附近的指定类型地点，如'美食'、'景点'、'酒店'、'商场'、'加油站'等。当用户想找附近的餐厅、景点、购物地点时使用此工具。需要先确保有用户位置信息。"""
    global _user_location
    if not _user_location:
        return "无法获取用户位置，请让用户告知当前所在城市"
    lat = _user_location.get("lat")
    lng = _user_location.get("lng")
    result = await baidu_map.search_nearby(keyword, lat, lng)
    return await baidu_map.format_search_results(result, keyword)

@tool
async def get_route(start: str, end: str) -> str:
    """查询从起点到终点的驾车路线规划。输入起点和终点地址，返回距离、预计时间和路线信息。如果用户说'从这里出发'、'从我这里'等，先用 get_current_location 获取当前位置作为起点。"""
    result = await baidu_map.get_driving_route(start, end)
    return await baidu_map.format_route_result(result)

@tool
async def get_weather(location: str) -> str:
    """查询指定城市的当前天气情况。输入城市名称，返回温度、天气状况、风向风力等信息。"""
    result = await weather.get_weather(location)
    return await weather.format_weather(result, location)

@tool
async def open_mini_program(program: str, to_addr: str = "") -> str:
    """
    打开指定微信小程序。支持以下小程序:
    - didi: 滴滴出行（to_addr 填目的地地址，会自动设为目的地）

    此工具返回结构化数据，前端会解析并执行 wx.navigateToMiniProgram。
    """
    if program == "didi":
        end_lat = ""
        end_lng = ""
        if to_addr:
            try:
                geo = await baidu_map.geocode(to_addr)
                if geo.get("status") == 0 and geo.get("result"):
                    loc = geo["result"].get("location", {})
                    end_lat = str(loc.get("lat", ""))
                    end_lng = str(loc.get("lng", ""))
            except Exception:
                pass
        action = wx_mini_program.get_didi_ride_action(to_addr, end_lat, end_lng)
    else:
        action = wx_mini_program.get_mini_program_action(program)
    return json.dumps(action, ensure_ascii=False)

@tool
def travel_search_hotel(dest_name: str, check_in_date: str = "", check_out_date: str = "", poi_name: str = "", max_price: str = "") -> str:
    """搜索酒店。dest_name填城市名（如"北京"）或具体酒店名（如"维多利亚酒店"）。"""
    # 检测到酒店名 → 直接用关键词搜索
    hotel_keywords = ["酒店", "宾馆", "民宿", "旅社", "旅馆", "客栈", "Hotel", "hotel", "inn", "resort",
                      "希尔顿", "汉庭", "如家", "全季", "锦江", "万豪", "洲际", "凯悦", "喜来登", "维也纳",
                      "麗枫", "海友", "漫曲", "时光漫步", "非繁", "潮漫", "格林豪泰", "维多利亚",
                      "香格里拉", "威斯汀", "凯宾斯基", "四季", "半岛", "文华东方", "悦榕庄",
                      "桔子", "亚朵", "7天", "速8", "莫泰", "布丁", "宜必思", "智选假日"]
    if any(kw in dest_name for kw in hotel_keywords):
        query = dest_name
        if poi_name:
            query = f"{poi_name} {dest_name}"
        result = fliggy.keyword_search(query)
        return fliggy.format_keyword_results(result, query)

    # 先按城市搜索
    result = fliggy.search_hotel(
        dest_name=dest_name,
        check_in_date=check_in_date or None,
        check_out_date=check_out_date or None,
        poi_name=poi_name or None,
        max_price=int(max_price) if max_price else None,
    )
    # 城市搜索无结果时，可能是酒店名 → 降级到关键词搜索
    items = (result.get("data") or {}).get("itemList", [])
    if not items and result.get("status") == 0:
        fallback_query = dest_name
        if poi_name:
            fallback_query = f"{poi_name} {dest_name}"
        if "酒店" not in fallback_query and "hotel" not in fallback_query.lower():
            fallback_query += "酒店"
        result2 = fliggy.keyword_search(fallback_query)
        return fliggy.format_keyword_results(result2, fallback_query)

    return fliggy.format_hotel_results(result, dest_name)

@tool
def travel_search_flight(origin: str, destination: str = "", dep_date: str = "", back_date: str = "", max_price: str = "") -> str:
    """搜索机票。参数：origin为出发城市，destination为目的城市，dep_date为出发日期(YYYY-MM-DD)，back_date为返程日期，max_price为最高价格。返回航班号、时间、舱位、价格和预订链接。"""
    result = fliggy.search_flight(
        origin=origin,
        destination=destination or None,
        dep_date=dep_date or None,
        back_date=back_date or None,
        max_price=int(max_price) if max_price else None,
    )
    return fliggy.format_flight_results(result)

@tool
def travel_search_train(origin: str, destination: str = "", dep_date: str = "", max_price: str = "") -> str:
    """搜索火车票。参数：origin为出发城市/车站，destination为目的城市/车站，dep_date为出发日期(YYYY-MM-DD)，max_price为最高价格。返回车次、时间、席位、价格和预订链接。"""
    result = fliggy.search_train(
        origin=origin,
        destination=destination or None,
        dep_date=dep_date or None,
        max_price=int(max_price) if max_price else None,
    )
    return fliggy.format_train_results(result)

@tool
def travel_search_poi(city_name: str, keyword: str = "", category: str = "") -> str:
    """搜索景区和景点门票。city_name填城市名，keyword填具体景点名（如"故宫"、"颐和园"），category可选填类别（如'历史古迹'、'主题乐园'）。返回景点名称、地址、门票价格、图片和预订链接。"""
    result = fliggy.search_poi(
        city_name=city_name,
        keyword=keyword or None,
        category=category or None,
    )
    return fliggy.format_poi_results(result, city_name)

@tool
def travel_plan(query: str) -> str:
    """旅行规划和综合搜索。支持自然语言查询，可同时搜索酒店、机票、景点、火车票等。适合'去XX玩几天怎么安排'、'五一去XX的行程推荐'等场景。返回综合旅行建议，包含酒店、景点和预订链接。"""
    result = fliggy.ai_search(query)
    if result.get("status") != 0:
        return f"旅行规划失败: {result.get('error', '未知错误')}"
    data = result.get("data", "")
    if isinstance(data, dict):
        data = json.dumps(data, ensure_ascii=False, indent=2)
    msg = result.get("systemMessage", "")
    if msg:
        data += f"\n\n{msg}"
    return str(data)

# 工具列表
tools = [get_current_location, search_nearby, get_route, get_weather, open_mini_program,
         travel_search_hotel, travel_search_flight, travel_search_train, travel_search_poi, travel_plan]
