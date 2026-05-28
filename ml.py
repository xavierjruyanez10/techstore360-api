import pyodbc
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.linear_model import LinearRegression
import numpy as np
from sqlalchemy import create_engine
import warnings
warnings.filterwarnings('ignore')

# =====================================================
# CONFIGURACIÓN
# =====================================================
SERVER = "192.168.100.206,1433"
DATABASE_DW = "TechStore360_DW"
USERNAME = "sa"
PASSWORD = "1010"

def get_engine(database):
    return create_engine(
        f"mssql+pyodbc://{USERNAME}:{PASSWORD}@{SERVER}/{database}"
        f"?driver=ODBC+Driver+17+for+SQL+Server&TrustServerCertificate=yes"
    )

engine = get_engine(DATABASE_DW)

# =====================================================
# 1. SEGMENTACIÓN DE CLIENTES (K-MEANS)
# =====================================================
print("=" * 50)
print("1. SEGMENTACIÓN DE CLIENTES")
print("=" * 50)

df_ventas = pd.read_sql("""
    SELECT Cliente, 
           COUNT(*) as num_compras, 
           SUM([Total]) as total_gastado,
           AVG([Total]) as ticket_promedio
    FROM fact_ventas
    GROUP BY Cliente
""", engine)

# K-Means con 4 clusters
kmeans = KMeans(n_clusters=4, random_state=42)
df_ventas['cluster'] = kmeans.fit_predict(
    df_ventas[['num_compras', 'total_gastado', 'ticket_promedio']]
)

# Etiquetar clusters por total_gastado promedio
cluster_means = df_ventas.groupby('cluster')['total_gastado'].mean().sort_values()
etiquetas = {
    cluster_means.index[0]: 'En Riesgo',
    cluster_means.index[1]: 'Normal',
    cluster_means.index[2]: 'Frecuente',
    cluster_means.index[3]: 'VIP'
}
df_ventas['segmento'] = df_ventas['cluster'].map(etiquetas)

print(df_ventas.groupby('segmento').size())
print(df_ventas[df_ventas['segmento'] == 'VIP'].head(5))

# Guardar en DW
df_ventas.to_sql('dm_segmentos_clientes', engine, if_exists='replace', index=False)
print("✅ dm_segmentos_clientes guardado")

# =====================================================
# 2. PREDICCIÓN DE VENTAS (REGRESIÓN LINEAL)
# =====================================================
print("\n" + "=" * 50)
print("2. PREDICCIÓN DE VENTAS")
print("=" * 50)

df_tiempo = pd.read_sql("""
    SELECT mes, anio, num_ventas, total_mes
    FROM dm_ventas_por_tiempo
    ORDER BY anio, mes
""", engine)

# Crear variable tiempo secuencial
df_tiempo['periodo'] = range(len(df_tiempo))

X = df_tiempo[['periodo']].values
y = df_tiempo['total_mes'].values

modelo = LinearRegression()
modelo.fit(X, y)

# Predecir próximos 3 meses
ultimo_periodo = df_tiempo['periodo'].max()
proximos = np.array([[ultimo_periodo + 1], 
                     [ultimo_periodo + 2], 
                     [ultimo_periodo + 3]])
predicciones = modelo.predict(proximos)

df_pred = pd.DataFrame({
    'periodo_futuro': [1, 2, 3],
    'mes_predicho': ['Mes +1', 'Mes +2', 'Mes +3'],
    'ventas_predichas': predicciones.round(2)
})

print(df_pred)

# Guardar en DW
df_pred.to_sql('dm_predicciones', engine, if_exists='replace', index=False)
print("✅ dm_predicciones guardado")

print("\n" + "=" * 50)
print("ML completado exitosamente ✅")
print("=" * 50)