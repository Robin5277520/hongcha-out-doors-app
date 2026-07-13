# 微信小程序跳转能力
# Agent 调用此模块时，返回标准化的 action 数据结构，由前端小程序执行

MINI_PROGRAMS = {
    "didi": {
        "app_id": "wxaf35009675aa0b2a",
        "name": "滴滴出行",
        "path": "pages/takecar/index/index",
    },
    "baidu_map": {
        "app_id": "wx8164f896a6f24242",
        "name": "百度地图",
        "path": "pages/index/index",
    },
}

def get_mini_program_action(program_key: str, extra_data: dict = None, path: str = None, description: str = "") -> dict:
    program = MINI_PROGRAMS.get(program_key)
    if not program:
        return {
            "type": "text",
            "content": f"未知的小程序: {program_key}，支持的小程序: {list(MINI_PROGRAMS.keys())}",
        }
    return {
        "type": "action",
        "action": "navigateToMiniProgram",
        "params": {
            "appId": program["app_id"],
            "path": path or program["path"],
            "extraData": extra_data or {},
        },
        "description": description or f"即将打开{program['name']}小程序",
    }

def get_didi_ride_action(end_name: str = "", end_lat: str = "", end_lng: str = "") -> dict:
    """生成滴滴打车跳转 action，通过 path query 参数预填目的地"""
    base = MINI_PROGRAMS["didi"]["path"]
    if end_name:
        parts = [f"endName={end_name}"]
        if end_lat:
            parts.append(f"endLat={end_lat}")
        if end_lng:
            parts.append(f"endLng={end_lng}")
        path = base + "?" + "&".join(parts)
        desc = f"即将打开滴滴出行，目的地已设为：{end_name}"
    else:
        path = base
        desc = "即将打开滴滴出行"
    return get_mini_program_action("didi", path=path, description=desc)
