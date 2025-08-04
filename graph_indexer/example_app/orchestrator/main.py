from fastapi import FastAPI
import requests

app = FastAPI()

@app.get("/start")
def start_pipeline():
    # Call collector
    collector_resp = requests.post("http://collector/data", json={"payload": "some_data"})
    
    # Call visualiser
    viz_resp = requests.get("http://visualiser/plot")

    return {
        "collector_response": collector_resp.json(),
        "visualiser_response": viz_resp.json()
    }
