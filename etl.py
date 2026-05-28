import pyodbc
import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# =====================================================
# CONFIGURACIÓN
# =====================================================
SERVER = "192.168.100.206,1433"
DATABASE_STAGING = "TechStore360_Staging"
DATABASE_DW = "TechStore360_DW"
USERNAME = "sa"
PASSWORD = "1010"

def get_connection(database):
    return pyodbc.connect(
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={SERVER};"
        f"DATABASE={database};"
        f"UID={USERNAME};"
        f"PWD={PASSWORD};"
        f"TrustServerCertificate=yes;"
    )

def get_engine(database):
    return create_engine(
        f"mssql+pyodbc://{USERNAME}:{PASSWORD}@{SERVER}/{database}"
        f"?driver=ODBC+Driver+17+for+SQL+Server&TrustServerCertificate=yes"
    )

# =====================================================
# EXTRACCIÓN
# =====================================================
def extraer_datos():
    print("Extrayendo datos del staging...")
    conn = get_connection(DATABASE_STAGING)
    
    clientes = pd.read_sql("SELECT * FROM stg_odoo_clientes", conn)
    productos = pd.read_sql("SELECT * FROM stg_odoo_productos", conn)
    ventas = pd.read_sql("SELECT * FROM stg_odoo_ventas", conn)
    csv_ventas = pd.read_sql("SELECT * FROM stg_csv_ventas", conn)
    reclamos = pd.read_sql("SELECT * FROM stg_txt_reclamos", conn)
    conn.close()
    
    print(f"  Clientes: {len(clientes)}")
    print(f"  Productos: {len(productos)}")
    print(f"  Ventas Odoo: {len(ventas)}")
    print(f"  Ventas CSV: {len(csv_ventas)}")
    print(f"  Reclamos: {len(reclamos)}")
    
    return clientes, productos, ventas, csv_ventas, reclamos

# =====================================================
# LIMPIEZA Y TRANSFORMACIÓN
# =====================================================
def limpiar_csv_ventas(df):
    print("\nLimpiando ventas_externas CSV...")
    errores = []
    limpios = []
    
    for _, row in df.iterrows():
        motivo = []
        
        # Validar cantidad negativa
        try:
            cantidad = float(row['cantidad'])
            if cantidad < 0:
                motivo.append("cantidad negativa")
        except:
            motivo.append("cantidad inválida")
            cantidad = None
        
        # Validar precio vacío
        try:
            precio = float(row['precio_unitario'])
        except:
            motivo.append("precio vacío o inválido")
            precio = None
        
        # Validar email
        email = str(row['email']) if pd.notna(row['email']) else ''
        if '@' not in email:
            motivo.append("email inválido")
        
        # Corregir fecha
        fecha = row['fecha']
        try:
            if pd.isna(fecha):
                motivo.append("fecha vacía")
                fecha = None
            else:
                fecha = pd.to_datetime(str(fecha), dayfirst=True).strftime('%Y-%m-%d')
        except:
            motivo.append("fecha inválida")
            fecha = None
        
        # Corregir nombre producto
        producto = str(row['producto']) if pd.notna(row['producto']) else ''
        if 'Lapto ' in producto:
            producto = producto.replace('Lapto ', 'Laptop ')
        
        if motivo:
            errores.append({
                'id_venta': row['id_venta'],
                'motivo': ', '.join(motivo),
                'datos_originales': str(row.to_dict())
            })
            print(f"  ❌ {row['id_venta']} rechazado: {', '.join(motivo)}")
        else:
            limpios.append({
                'id_venta': row['id_venta'],
                'fecha': fecha,
                'cliente': str(row['cliente']).title(),
                'email': email,
                'producto': producto,
                'cantidad': int(cantidad),
                'precio_unitario': precio,
                'total': cantidad * precio
            })
            print(f"  ✅ {row['id_venta']} OK")
    
    return pd.DataFrame(limpios), pd.DataFrame(errores)

# =====================================================
# CARGA AL DW
# =====================================================
def cargar_al_dw(clientes, productos, ventas, csv_limpios, reclamos, errores_csv):
    print("\nCargando al Data Warehouse...")
    engine = get_engine(DATABASE_DW)
    
    clientes.to_sql('dim_cliente', engine, if_exists='replace', index=False)
    print(f"  dim_cliente: {len(clientes)} registros")
    
    productos.to_sql('dim_producto', engine, if_exists='replace', index=False)
    print(f"  dim_producto: {len(productos)} registros")
    
    ventas.to_sql('fact_ventas', engine, if_exists='replace', index=False)
    print(f"  fact_ventas: {len(ventas)} registros")
    
    if len(csv_limpios) > 0:
        csv_limpios.to_sql('fact_ventas_externas', engine, if_exists='replace', index=False)
        print(f"  fact_ventas_externas: {len(csv_limpios)} registros limpios")
    
    if len(errores_csv) > 0:
        errores_csv.to_sql('datos_errores', engine, if_exists='replace', index=False)
        print(f"  datos_errores: {len(errores_csv)} registros rechazados")
    
    reclamos.to_sql('fact_reclamos', engine, if_exists='replace', index=False)
    print(f"  fact_reclamos: {len(reclamos)} registros")

# =====================================================
# LOG
# =====================================================
def guardar_log(total_limpios, total_errores):
    with open('log_etl.txt', 'a') as f:
        f.write(f"{datetime.now()} | Limpios: {total_limpios} | Errores: {total_errores}\n")
    print(f"\nLog guardado en log_etl.txt")

# =====================================================
# MAIN
# =====================================================
if __name__ == "__main__":
    print("=" * 50)
    print("ETL TechStore 360 - Iniciando...")
    print("=" * 50)
    
    clientes, productos, ventas, csv_ventas, reclamos = extraer_datos()
    csv_limpios, csv_errores = limpiar_csv_ventas(csv_ventas)
    cargar_al_dw(clientes, productos, ventas, csv_limpios, reclamos, csv_errores)
    guardar_log(len(csv_limpios), len(csv_errores))
    
    print("\n" + "=" * 50)
    print("ETL completado exitosamente ✅")
    print("=" * 50)