"""
Application entrypoint.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import authorize, charges, refunds, transactions
from .scenarios import list_scenarios

app = FastAPI(
    title="gateway-mock",
    description=(
        "Local payment gateway mock for testing integrations. "
        "Use the cards from /v1/scenarios to trigger specific scenarios."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(authorize.router, prefix="/v1", tags=["authorize"])
app.include_router(charges.router, prefix="/v1", tags=["charges"])
app.include_router(refunds.router, prefix="/v1", tags=["refunds"])
app.include_router(transactions.router, prefix="/v1", tags=["transactions"])


@app.get("/v1/scenarios", tags=["utils"])
async def get_scenarios():
    """
    List all test cards and what each one does.

    The most useful endpoint in the mock — grab the numbers from here for your tests.
    """
    return {"scenarios": list_scenarios()}


@app.get("/", include_in_schema=False)
async def root():
    return {
        "name": "gateway-mock",
        "version": "0.1.0",
        "docs": "/docs",
        "scenarios": "/v1/scenarios",
    }
