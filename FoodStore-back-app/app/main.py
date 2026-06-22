import time
import logging
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app.core.database import create_db_and_tables
from app.routers import (
    categoria_router,
    producto_router,
    ingrediente_router,
    auth_router,
    pedido_router,
    direccion_router,
    admin_router,
    unidad_medida_router,
    pagos_router,
    uploads_router,
    estadisticas_router,
    ws_router,
)
from app.services.auth_service import seed_admin

app = FastAPI(
    title="FoodStore API",
    description="API de FoodStore con autenticación, RBAC, pedidos y más",
    version="2.0.0",
)

# Configuración del logger para mostrar peticiones por consola
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("FoodStore")

# Configuración de Rate Limit (SlowAPI)
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.middleware("http")
async def log_and_time_requests(request: Request, call_next):
    """Middleware para calcular Timing y hacer Logs de las peticiones."""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    logger.info(f"{request.method} {request.url.path} - Timing: {process_time:.4f}s - Status: {response.status_code}")
    response.headers["X-Process-Time"] = str(process_time)
    return response

from fastapi import HTTPException

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Manejador Global de Excepciones para el Backend."""
    # Si la excepción es propia de FastAPI (por ej. un 404, 401, 403), la respetamos
    if isinstance(exc, HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail}
        )
        
    # Si es una excepción inesperada (un bug en el código), enviamos un 500 y lo registramos en los logs
    logger.error(f"Error interno no manejado en {request.method} {request.url.path}: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"message": "Ocurrió un error interno en el servidor", "detail": str(exc)},
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def on_startup():
    create_db_and_tables()
    seed_admin()

app.include_router(auth_router.router, prefix="/api/v1")
app.include_router(categoria_router.router, prefix="/api/v1")
app.include_router(producto_router.router, prefix="/api/v1")
app.include_router(ingrediente_router.router, prefix="/api/v1")
app.include_router(pedido_router.router, prefix="/api/v1")
app.include_router(direccion_router.router, prefix="/api/v1")
app.include_router(admin_router.router, prefix="/api/v1")
app.include_router(unidad_medida_router.router, prefix="/api/v1")
app.include_router(pagos_router.router, prefix="/api/v1")
app.include_router(uploads_router.router, prefix="/api/v1")
app.include_router(estadisticas_router.router, prefix="/api/v1")
app.include_router(ws_router.router, prefix="/api/v1")