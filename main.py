import uvicorn
from fastapi import FastAPI

from routers.ota_router import router as ota_router
from routers.table_router import router as table_router
from routers.charge_off_router import router as charge_off_router

app=FastAPI(title="daily_ar_process",version="1.0")

app.include_router(table_router)
app.include_router(charge_off_router)
app.include_router(ota_router)
if __name__=="__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )