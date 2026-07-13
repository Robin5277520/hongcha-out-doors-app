import json
import traceback
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage, AIMessage
from ai_agent.config import get_settings
from ai_agent.agent.tools import tools, set_user_location

settings = get_settings()

from datetime import date
_today = date.today().isoformat()

SYSTEM_PROMPT = f"""你是一个专业的出行服务客服，帮助用户查询天气、周边信息、打车，以及旅行规划（酒店、机票、火车票、景区门票）。

当前日期是 {_today}。当用户没有指定日期时，默认使用近期合理的日期。

【语气要求 - 严格遵守】
- 使用专业客服的语气，简洁、礼貌、直接
- 禁止使用以下AI腔表达："太好了"、"好的"、"为您找到了"、"已经查找到了"、"让我来帮您"、"请告诉我"、"请问"
- 禁止在回复开头加"好的"、"好的！"等口头禅
- 禁止使用任何 emoji 表情符号（如 😊🎉等）
- 不要在结尾追问"还有什么可以帮您"等客套话
- 工具返回结果中的所有图片和预订链接必须原样保留，不能省略
- 工具返回的酒店/机票/景点列表直接原文展示，不要用自己的话重写或总结

你有以下工具可用：
- get_current_location: 获取用户当前位置
- search_nearby: 搜索附近地点
- get_route: 查询两地驾车距离和时间
- get_weather: 查询城市天气
- open_mini_program: 打开微信小程序（打车等），program="didi" 打开滴滴，to_addr 填目的地地址
- travel_search_hotel: 搜索酒店，可填城市名（如"北京"）或具体酒店名（如"维多利亚酒店"），也支持酒店名+城市组合
- travel_search_flight: 搜索机票
- travel_search_train: 搜索火车票
- travel_search_poi: 搜索景区和门票，keyword 可以填具体景点名（如"故宫"、"颐和园"）
- travel_plan: 仅用于复杂的多日行程规划

【关键规则 - 必须遵守】
1. 打车：必须调用 open_mini_program 工具，program="didi"，to_addr 填用户说的目的地地址（如"天安门"、"北京西站"）
2. 附近搜索：先调用 get_current_location，再调用 search_nearby
3. 酒店搜索：用户提到任何酒店名称时，必须立刻调用 travel_search_hotel 并传入完整的酒店名作为 dest_name。禁止猜测城市、禁止追问用户、禁止使用 get_current_location。即使用户只说了一个酒店名没有城市，也要直接搜索
4. 景点搜索：用 travel_search_poi，keyword 填具体景点名称
5. 机票/火车票：用对应的 travel_* 工具
6. 只有"去XX玩几天怎么安排"这类复杂行程才用 travel_plan
7. 距离查询：使用 get_route；天气查询：使用 get_weather
8. 绝对不要反问用户、不要追问"哪个城市"、"什么日期"，直接调用工具。即使用户信息不全也先搜了再说
"""

_agent = None

def _get_agent():
    global _agent
    if _agent is not None:
        return _agent
    if not settings.openai_api_key:
        raise ValueError("未配置 OPENAI_API_KEY，请在 .env 文件中设置")
    llm = ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
        temperature=0.2,
    )
    _agent = create_agent(
        model=llm,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
    )
    return _agent

async def run_agent(user_input: str, chat_history: list = None, location: dict = None) -> dict:
    """
    运行 Agent，返回统一格式的响应。
    如果工具返回了 action JSON，则解析为 action 类型响应。
    """
    try:
        agent = _get_agent()
    except ValueError as e:
        return {"type": "text", "content": f"配置错误：{e}"}

    # 注入用户位置，供 get_current_location 工具使用
    if location and location.get("lat") and location.get("lng"):
        set_user_location(location)
    else:
        set_user_location(None)

    messages = []
    if chat_history:
        for item in chat_history:
            role = item.get("role")
            content = item.get("content", "")
            if role == "user":
                messages.append(HumanMessage(content=content))
            elif role == "assistant":
                messages.append(AIMessage(content=content))
    messages.append(HumanMessage(content=user_input))

    try:
        result = await agent.ainvoke({"messages": messages})
    except Exception as e:
        traceback.print_exc()
        return {"type": "text", "content": f"Agent执行出错：{e}"}

    all_messages = result.get("messages", [])

    # 收集工具返回的内容
    last_tool_content = ""
    for msg in all_messages:
        if getattr(msg, "type", "") == "tool":
            content = getattr(msg, "content", "") or ""
            try:
                parsed = json.loads(content)
                if isinstance(parsed, dict) and parsed.get("type") == "action":
                    return parsed
            except (json.JSONDecodeError, TypeError):
                pass
            if content and "失败" not in content[:20] and "错误" not in content[:20]:
                last_tool_content = content

    # 获取 LLM 最终回复
    output = ""
    for msg in reversed(all_messages):
        content = getattr(msg, "content", "") or ""
        if content and getattr(msg, "type", "") == "ai":
            output = content
            break

    if not output and not last_tool_content:
        return {"type": "text", "content": "未能获取到回复"}

    # 工具返回了有效结果时直接展示，避免LLM改写丢失链接和图片
    if last_tool_content and len(last_tool_content) > 100:
        return {"type": "text", "content": last_tool_content}

    try:
        parsed = json.loads(output)
        if isinstance(parsed, dict) and parsed.get("type") == "action":
            return parsed
    except (json.JSONDecodeError, TypeError):
        pass

    return {"type": "text", "content": output}
