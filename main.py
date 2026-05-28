from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from supabase import create_client
from jose import jwt, JWTError
from datetime import datetime, timedelta
import os

# =====================================================
# CONFIGURACIÓN
# =====================================================
SUPABASE_URL = os.getenv("SUPABASE_URL", "https://pyahspbpoutchafuiyfj.supabase.co")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")
SECRET_KEY = os.getenv("SECRET_KEY", "techstore360_secret_key_2026")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
app = FastAPI(title="TechStore 360 API")
security = HTTPBearer()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# =====================================================
# JWT
# =====================================================
def crear_token(data: dict):
    expira = datetime.utcnow() + timedelta(hours=24)
    data.update({"exp": expira})
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

def verificar_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Token inválido")

# =====================================================
# ENDPOINTS
# =====================================================

@app.get("/")
def root():
    return {"mensaje": "TechStore 360 API funcionando ✅", "version": "1.0"}

@app.post("/api/auth/login")
def login(credentials: dict):
    if credentials.get("usuario") == "admin" and credentials.get("password") == "admin123":
        token = crear_token({"sub": "admin", "rol": "admin"})
        return {"token": token, "tipo": "Bearer"}
    raise HTTPException(status_code=401, detail="Credenciales incorrectas")

@app.get("/api/dashboard/resumen")
def resumen(user=Depends(verificar_token)):
    clientes = supabase.table("dim_cliente").select("*", count="exact").execute()
    productos = supabase.table("dim_producto").select("*", count="exact").execute()
    ventas = supabase.table("fact_ventas").select("*", count="exact").execute()
    return {
        "total_clientes": clientes.count,
        "total_productos": productos.count,
        "total_ventas": ventas.count
    }

@app.get("/api/ventas")
def get_ventas(user=Depends(verificar_token)):
    data = supabase.table("fact_ventas").select("*").limit(100).execute()
    return {"ventas": data.data}

@app.get("/api/productos/top")
def productos_top(user=Depends(verificar_token)):
    data = supabase.table("dim_producto").select("*").order("Stock").limit(10).execute()
    return {"productos": data.data}

@app.get("/api/productos/stock-critico")
def stock_critico(user=Depends(verificar_token)):
    data = supabase.table("dim_producto").select("*").lte("Stock", 30).execute()
    return {"stock_critico": data.data}

@app.get("/api/clientes/vip")
def clientes_vip(user=Depends(verificar_token)):
    data = supabase.table("dm_segmentos_clientes").select("*").eq("segmento", "VIP").execute()
    return {"clientes_vip": data.data}

@app.get("/api/predicciones")
def predicciones(user=Depends(verificar_token)):
    data = supabase.table("dm_predicciones").select("*").execute()
    return {"predicciones": data.data}

@app.get("/api/patrones/recomendaciones")
def recomendaciones(user=Depends(verificar_token)):
    data = supabase.table("dm_segmentos_clientes").select("*").execute()
    return {"segmentos": data.data}