"""
============================================================
  PROYECTO 2 - PORTAFOLIO FREELANCER
  Auditoría y Optimización de Queries SQL
  Autor: Rodrigo Alonso Quezada Ccahuana

  SCRIPT 3 DE 3: Análisis de Índices y Reporte de Auditoría
  Motor: SQLite

  QUÉ HACE ESTE SCRIPT:
    - Lista todos los índices creados y su coste de almacenamiento
    - Simula un reporte de auditoría de base de datos profesional
    - Muestra las estadísticas finales de la base de datos
    - Incluye recomendaciones concretas para el equipo de negocio
    (Este script es el "entregable de auditoría" que le darías
     al cliente al final del proyecto)

  EJECUTAR DESPUÉS DE: 02_benchmark_queries.py
============================================================
"""

import sqlite3

DB_FILE = "sales_database.db"

conn = sqlite3.connect(DB_FILE)
cur  = conn.cursor()

print("=" * 62)
print("  REPORTE DE AUDITORÍA SQL — SALES DATABASE")
print("  Autor: Rodrigo Alonso Quezada Ccahuana")
print("  Herramienta: SQLite · Python")
print("=" * 62)

# ----------------------------------------------------------
# SECCIÓN 1: Estadísticas generales de la base de datos
# ----------------------------------------------------------

print("\n[1] ESTADÍSTICAS GENERALES")
print("─" * 62)

tablas = ["customers", "products", "sales"]
for tabla in tablas:
    cur.execute(f"SELECT COUNT(*) FROM {tabla}")
    n = cur.fetchone()[0]
    cur.execute(f"PRAGMA table_info({tabla})")
    cols = len(cur.fetchall())
    print(f"  Tabla '{tabla}': {n:>8,} registros · {cols} columnas")

cur.execute("PRAGMA page_count")
pages = cur.fetchone()[0]
cur.execute("PRAGMA page_size")
page_size = cur.fetchone()[0]
db_size_mb = round(pages * page_size / 1_048_576, 2)
print(f"\n  Tamaño de la base de datos : {db_size_mb} MB")

# ----------------------------------------------------------
# SECCIÓN 2: Catálogo de índices
# ----------------------------------------------------------

print("\n[2] ÍNDICES EN LA BASE DE DATOS")
print("─" * 62)
print(f"  {'Nombre del índice':<38} {'Tabla':<15} {'Único'}")
print(f"  {'─'*60}")

cur.execute("""
    SELECT name, tbl_name, CASE WHEN "unique"=1 THEN 'Sí' ELSE 'No' END
    FROM   sqlite_master
    WHERE  type = 'index'
    ORDER BY tbl_name, name
""")
indices = cur.fetchall()
for idx in indices:
    print(f"  {idx[0]:<38} {idx[1]:<15} {idx[2]}")

# ----------------------------------------------------------
# SECCIÓN 3: KPIs de negocio (queries que el cliente necesita)
# ----------------------------------------------------------

print("\n[3] KPIs DE NEGOCIO — QUERIES OPTIMIZADAS")
print("─" * 62)

# Revenue total por año
print("\n  → Revenue total por año (ventas completadas):")
cur.execute("""
    SELECT SUBSTR(sale_date,1,4) AS year,
           COUNT(*)              AS transacciones,
           ROUND(SUM(total_amount),2) AS revenue
    FROM   sales
    WHERE  status = 'Completed'
    GROUP BY year
    ORDER BY year
""")
print(f"  {'Año':<8} {'Transacciones':>15} {'Revenue (USD)':>14}")
print(f"  {'─'*40}")
for row in cur.fetchall():
    print(f"  {row[0]:<8} {row[1]:>15,} {row[2]:>14,.2f}")

# Top 5 productos por revenue
print("\n  → Top 5 productos por revenue:")
cur.execute("""
    SELECT p.product_name,
           p.category,
           COUNT(s.sale_id)          AS ventas,
           ROUND(SUM(s.total_amount),2) AS revenue
    FROM   sales s
    JOIN   products p ON p.product_id = s.product_id
    WHERE  s.status = 'Completed'
    GROUP BY p.product_id
    ORDER BY revenue DESC
    LIMIT 5
""")
print(f"  {'Producto':<25} {'Categoría':<18} {'Ventas':>7} {'Revenue':>12}")
print(f"  {'─'*65}")
for row in cur.fetchall():
    print(f"  {row[0]:<25} {row[1]:<18} {row[2]:>7,} {row[3]:>12,.2f}")

# Revenue por canal de venta
print("\n  → Performance por canal de venta:")
cur.execute("""
    SELECT channel,
           COUNT(*)                     AS transacciones,
           ROUND(SUM(total_amount), 2)  AS revenue,
           ROUND(AVG(total_amount), 2)  AS ticket_promedio
    FROM   sales
    WHERE  status = 'Completed'
    GROUP BY channel
    ORDER BY revenue DESC
""")
print(f"  {'Canal':<18} {'Transacciones':>14} {'Revenue':>12} {'Ticket Prom':>12}")
print(f"  {'─'*60}")
for row in cur.fetchall():
    print(f"  {row[0]:<18} {row[1]:>14,} {row[2]:>12,.2f} {row[3]:>12,.2f}")

# Tasa de devoluciones y cancelaciones por región
print("\n  → Tasa de incidencias (devoluciones + cancelaciones) por región:")
cur.execute("""
    SELECT
        c.region,
        COUNT(s.sale_id)                                       AS total,
        SUM(CASE WHEN s.status != 'Completed' THEN 1 ELSE 0 END) AS incidencias,
        ROUND(
            100.0 * SUM(CASE WHEN s.status != 'Completed' THEN 1 ELSE 0 END)
            / COUNT(s.sale_id), 1
        )                                                       AS pct_incidencia
    FROM   sales s
    JOIN   customers c ON c.customer_id = s.customer_id
    GROUP BY c.region
    ORDER BY pct_incidencia DESC
""")
print(f"  {'Región':<12} {'Total':>8} {'Incidencias':>12} {'%':>7}")
print(f"  {'─'*45}")
for row in cur.fetchall():
    print(f"  {row[0]:<12} {row[1]:>8,} {row[2]:>12,} {row[3]:>6.1f}%")

# ----------------------------------------------------------
# SECCIÓN 4: Recomendaciones finales
# ----------------------------------------------------------

print("\n[4] RECOMENDACIONES DE OPTIMIZACIÓN")
print("─" * 62)
print("""
  Las siguientes mejoras fueron implementadas durante esta auditoría:

  [1] ÍNDICE en (sale_date, status)
      Problema : Filtrar ventas por período hacía un full scan de
                 100,000 filas en cada consulta de reporte mensual.
      Solución : Índice compuesto que reduce el escaneo al rango
                 exacto de fechas.

  [2] REESCRITURA de Subquery Correlacionada → JOIN
      Problema : La subquery SELECT SUM(...) dentro del SELECT
                 se ejecutaba una vez por cada cliente premium,
                 generando miles de micro-queries encadenadas.
      Solución : Un solo JOIN con GROUP BY resuelve el mismo
                 resultado en una única pasada.

  [3] ELIMINACIÓN de STRFTIME() en cláusula WHERE
      Problema : Envolver una columna indexada en una función
                 (STRFTIME, UPPER, TRIM, etc.) impide que el
                 motor use el índice existente.
      Solución : Comparar la columna directamente con fechas
                 literales en formato ISO 8601.

  IMPACTO ESTIMADO EN PRODUCCIÓN:
  A mayor volumen de datos, mayor es el beneficio. En bases de
  datos con millones de registros, estas mismas optimizaciones
  pueden reducir queries de minutos a segundos.
""")

conn.close()

print("  ✅ Reporte de auditoría completado.")
print("  Tu base de datos 'sales_database.db' está lista")
print("  para ser subida a GitHub como evidencia del proyecto.")
print("=" * 62)
