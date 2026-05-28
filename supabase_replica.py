import pyodbc
import pandas as pd
from sqlalchemy import create_engine
from supabase import create_client
import warnings
warnings.filterwarnings('ignore')
import os
# =====================================================
# CONFIGURACIÓN
# =====================================================
SERVER = "192.168.100.206,1433"
USERNAME = "sa"
PASSWORD = "1010"

SUPABASE_URL = os.getenv("SUPABASE_URL", "https://pyahspbpoutchafuiyfj.supabase.co")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

def get_engine(database):
    return create_engine(
        f"mssql+pyodbc://{USERNAME}:{PASSWORD}@{SERVER}/{database}"
        f"?driver=ODBC+Driver+17+for+SQL+Server&TrustServerCertificate=yes"
    )

engine = get_engine("TechStore360_DW")
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# =====================================================
# FUNCIÓN PARA REPLICAR TABLA
# =====================================================
def replicar_tabla(query, tabla_supabase):
    print(f"Replicando {tabla_supabase}...")
    df = pd.read_sql(query, engine)
    df = df.fillna('')
    
    # Convertir fechas a string
    for col in df.columns:
        if df[col].dtype == 'object' or str(df[col].dtype) == 'datetime64[ns]':
            df[col] = df[col].astype(str)
        elif hasattr(df[col], 'dt'):
            df[col] = df[col].astype(str)
    
    # Convertir columnas de fecha manualmente
    for col in df.select_dtypes(include=['datetime64', 'object']).columns:
        df[col] = df[col].astype(str)
    
    records = df.to_dict(orient='records')
    
    for i in range(0, len(records), 100):
        lote = records[i:i+100]
        supabase.table(tabla_supabase).upsert(lote).execute()
    
    print(f"  ✅ {len(records)} registros → {tabla_supabase}")

# =====================================================
# REPLICAR TABLAS
# =====================================================
print("=" * 50)
print("REPLICACIÓN A SUPABASE")
print("=" * 50)

replicar_tabla("SELECT * FROM dim_cliente", "dim_cliente")
replicar_tabla("SELECT * FROM dim_producto", "dim_producto")
replicar_tabla("SELECT * FROM dim_tiempo", "dim_tiempo")
replicar_tabla("SELECT TOP 1000 * FROM fact_ventas", "fact_ventas")
replicar_tabla("SELECT * FROM dm_segmentos_clientes", "dm_segmentos_clientes")
replicar_tabla("SELECT * FROM dm_predicciones", "dm_predicciones")

print("\n" + "=" * 50)
print("Replicación completada ✅")
print("=" * 50)