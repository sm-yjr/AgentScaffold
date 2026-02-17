from fastapi import FastAPI
from pydantic import BaseModel


class HealthResponse(BaseModel):
    service: str
    status: str


app = FastAPI(title="{{PROJECT_NAME}}")


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(service="{{PROJECT_NAME}}", status="ok")
