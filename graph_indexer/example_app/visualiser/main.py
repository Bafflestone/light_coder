from fastapi import FastAPI

app = FastAPI()

@app.get("/plot")
def generate_plot():
    return {
        "status": "plot-ready",
        "plot_url": "/static/plot.png"
    }
