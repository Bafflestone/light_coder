from fastapi import FastAPI, Request
from collector.collection_logic import Collector, go_collect

app = FastAPI()

@app.post("/data")
async def collect_data(request: Request):
    c = Collector("Tax")
    c.collect()

    go_collect()
    
    body = await request.json()
    return {
        "status": "received",
        "payload": body.get("payload")
    }
