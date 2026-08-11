from fastapi import FastAPI

app = FastAPI()

# Registration of endpoint "Health"
@app.get("/health")
def health() -> dict[str, str]:
    return{"status": "ok"}