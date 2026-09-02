from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.db.session import init_db
from app.routes import scheduler, logs, portals, filters, analytics, cv, jobfinder, connections, settings as settings_routes
from app.services.scheduler import start_scheduler

settings = get_settings()

app = FastAPI(title=settings.PROJECT_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(scheduler.router, prefix=settings.API_PREFIX)
app.include_router(logs.router, prefix=settings.API_PREFIX)
app.include_router(portals.router, prefix=settings.API_PREFIX)
app.include_router(filters.router, prefix=settings.API_PREFIX)
app.include_router(analytics.router, prefix=settings.API_PREFIX)
app.include_router(cv.router, prefix=settings.API_PREFIX)
app.include_router(jobfinder.router, prefix=settings.API_PREFIX)
app.include_router(connections.router, prefix=settings.API_PREFIX)
app.include_router(settings_routes.router, prefix=settings.API_PREFIX)

@app.on_event("startup")
async def on_startup():
    init_db()
    start_scheduler()

@app.get("/")
def root():
    return {"message": "JobAgent backend is running"}
