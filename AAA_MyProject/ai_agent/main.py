from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from ai_agent.api.routes import router

app = FastAPI(title="AI Agent 出行助手", version="1.0.0")

# 允许微信小程序跨域请求
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

@app.get("/")
def root():
    return {"message": "AI Agent 出行助手服务运行中"}
