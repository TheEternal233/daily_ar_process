import uvicorn
from fastapi import FastAPI

from routers import table_router

app=FastAPI(title="daily_ar_process",version="1.0")

app.include_router(table_router)

if __name__=="__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )