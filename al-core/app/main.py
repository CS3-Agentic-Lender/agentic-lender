from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app import (
    admin, applications, audit_pack, chain_decode, close, cors, decision, errors, fees, me, messages, mint, request_log, reviews, saved_checks,
    support_requests,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # At start-up, not on import, so tests keep their own logging. On ECS stdout goes to CloudWatch.
    request_log.send_to_stdout()
    yield


app = FastAPI(title="al-core", docs_url="/core/docs", openapi_url="/core/openapi.json", redoc_url=None, lifespan=lifespan)
errors.install(app)
cors.install(app)

router = APIRouter(prefix="/core")


@router.get("/health")
def health():
    return {"status": "ok"}


app.include_router(router)
app.include_router(me.router)
app.include_router(applications.router)
app.include_router(saved_checks.router)
app.include_router(reviews.router)
app.include_router(decision.router)
app.include_router(messages.router)
app.include_router(mint.router)
app.include_router(close.router)
app.include_router(audit_pack.router)
app.include_router(chain_decode.router)
app.include_router(support_requests.router)
app.include_router(fees.router)
app.include_router(admin.router)
