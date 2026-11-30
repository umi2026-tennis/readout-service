from fastapi import FastAPI

app = FastAPI(title="readout-service")


@app.get("/health")
def health():
    return {"status": "ok"}