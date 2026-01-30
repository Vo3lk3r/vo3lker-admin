import uuid

from fastapi import APIRouter, HTTPException, Security
from fastapi.security.api_key import APIKeyHeader
from pydantic import BaseModel

from src.agents.economic_governance import EconomicEngine

router = APIRouter(prefix="/billing", tags=["billing"])

API_KEY_NAME = "X-VO3LK3R-API-KEY"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


class UsageMetrics(BaseModel):
    tokens_input: int
    tokens_output: int
    requests: int
    cost_usd: float


class BillingAccount(BaseModel):
    account_id: str
    api_key: str
    balance: float
    usage: UsageMetrics


# In-memory storage for demonstration (should be in SharedState or DB)
ACCOUNTS = {}


def get_billing_engine():
    # Phase 90 integration (Singleton)
    return EconomicEngine()


@router.get("/status", response_model=BillingAccount)
async def get_billing_status(api_key: str = Security(api_key_header)):
    if not api_key or api_key not in ACCOUNTS:
        raise HTTPException(status_code=403, detail="Invalid API Key")
    return ACCOUNTS[api_key]


@router.post("/topup")
async def top_up_balance(amount: float, api_key: str = Security(api_key_header)):
    if not api_key or api_key not in ACCOUNTS:
        # Create new account for demo purposes
        new_key = api_key or str(uuid.uuid4())
        ACCOUNTS[new_key] = BillingAccount(
            account_id=f"ACC-{uuid.uuid4().hex[:8]}",
            api_key=new_key,
            balance=amount,
            usage=UsageMetrics(tokens_input=0, tokens_output=0, requests=0, cost_usd=0.0),
        )
        return {"status": "Account created", "api_key": new_key, "balance": amount}

    ACCOUNTS[api_key].balance += amount
    return {"status": "Success", "new_balance": ACCOUNTS[api_key].balance}


@router.post("/track-usage")
async def track_usage(tokens_in: int, tokens_out: int, api_key: str = Security(api_key_header)):
    if not api_key or api_key not in ACCOUNTS:
        raise HTTPException(status_code=403, detail="Invalid API Key")

    acc = ACCOUNTS[api_key]
    cost = (tokens_in * 0.00001) + (tokens_out * 0.00003)

    if acc.balance < cost:
        raise HTTPException(status_code=402, detail="Insufficient balance")

    acc.balance -= cost
    acc.usage.tokens_input += tokens_in
    acc.usage.tokens_output += tokens_out
    acc.usage.requests += 1
    acc.usage.cost_usd += cost

    # Sync with EconomicEngine (Phase 90)
    engine = get_billing_engine()
    await engine.record_transaction(swarm_id=acc.account_id, cost=cost)

    return {"status": "Tracked", "remaining_balance": acc.balance}
