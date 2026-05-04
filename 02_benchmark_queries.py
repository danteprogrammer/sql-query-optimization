"""
============================================================
  PROYECTO 2 - PORTAFOLIO FREELANCER
  Auditoría y Optimización de Queries SQL
  Autor: Rodrigo Alonso Quezada Ccahuana

  SCRIPT 2 DE 3: Benchmark — Queries Lentas vs. Optimizadas
  Motor: SQLite

  QUÉ HACE ESTE SCRIPT:
    - Ejecuta 3 escenarios reales de queries problemáticas
    - Mide el tiempo de respuesta ANTES de optimizar (sin índices)
    - Aplica los índices y la reescritura de queries
    - Mide el tiempo DESPUÉS y calcula el speedup (mejora %)
    - Muestra el plan de ejecución con EXPLAIN QUERY PLAN
    - Imprime un reporte final con los resultados comparativos

  EJECUTAR DESPUÉS DE: 01_generate_database.py
============================================================
"""

import sqlite3
import time

DB_FILE = "sales_database.db"

# ----------------------------------------------------------
# UTILIDADES
# ----------------------------------------------------------

def medir(cur, sql: str, params: tuple = (), repeticiones: int = 5) -> tuple:
    """
    Ejecuta una query N veces y devuelve (tiempo_promedio_ms, filas, resultado).
    Promediar elimina ruido de caché del SO.
    """
    tiempos = []
    resultado = None
    for _ in range(repeticiones):
        t0 = time.perf_counter()
        cur.execute(sql, params)
        resultado = cur.fetchall()
        tiempos.append((time.perf_counter() - t0) * 1000)   # a milisegundos
    return round(sum(tiempos) / len(tiempos), 3), len(resultado), resultado

def separador(titulo: str):
    print("\n" + "=" * 62)
    print(f"  {titulo}")
    print("=" * 62)

def sub(titulo: str):
    print(f"\n  {'─'*56}")
    print(f"  {titulo}")
    print(f"  {'─'*56}")

def mostrar_plan(cur, sql: str, label: str):
    cur.execute(f"EXPLAIN QUERY PLAN {sql}")
    plan = cur.fetchall()
    print(f"\n  [EXPLAIN QUERY PLAN — {label}]")
    for row in plan:
        print(f"    {row[-1]}")   # la descripción está en la última columna

# ----------------------------------------------------------
# CONEXIÓN
# ----------------------------------------------------------

conn = sqlite3.connect(DB_FILE)
cur  = conn.cursor()
cur.execute("PRAGMA cache_size = -20000")   # 20 MB de caché para ser justo

separador("BENCHMARK DE QUERIES SQL — ANTES vs. DESPUÉS")
print("  Base de datos   : sales_database.db")
print("  Volumen de datos: 100,000 ventas · 5,000 clientes · 22 productos")
print("  Metodología     : promedio de 5 ejecuciones por query")

resultados_globales = []   # acumula para el resumen final

# ══════════════════════════════════════════════════════════
# ESCENARIO 1
# Problema: Filtrar ventas por rango de fechas
# Causa del problema: sin índice en sale_date → full table scan
# ══════════════════════════════════════════════════════════

separador("ESCENARIO 1 — Filtro por Rango de Fechas")
print("  Caso de negocio: 'Dame todas las ventas del Q4 2023'")
print("  Problema       : sin índice, SQLite lee las 100,000 filas")

SQL_1_LENTA = """
    SELECT sale_id, customer_id, total_amount, sale_date
    FROM   sales
    WHERE  sale_date >= '2023-10-01'
      AND  sale_date <= '2023-12-31'
      AND  status = 'Completed'
    ORDER BY sale_date DESC
"""

sub("SIN ÍNDICE (query original)")
mostrar_plan(cur, SQL_1_LENTA, "SIN índice")
t1_antes, filas1, _ = medir(cur, SQL_1_LENTA)
print(f"\n  Tiempo promedio : {t1_antes} ms")
print(f"  Filas devueltas : {filas1:,}")

# Aplicar optimización
print("\n  [OPTIMIZACIÓN APLICADA]")
print("  → Crear índice compuesto en (sale_date, status)")
cur.execute("""
    CREATE INDEX IF NOT EXISTS idx_sales_date_status
    ON sales (sale_date, status)
""")
conn.commit()

sub("CON ÍNDICE (query optimizada — idéntica SQL, diferente plan)")
mostrar_plan(cur, SQL_1_LENTA, "CON índice")
t1_despues, filas1b, _ = medir(cur, SQL_1_LENTA)
mejora1 = round((t1_antes - t1_despues) / t1_antes * 100, 1)

print(f"\n  Tiempo promedio : {t1_despues} ms")
print(f"  Filas devueltas : {filas1b:,}")
print(f"\n  ✅ MEJORA: {t1_antes} ms → {t1_despues} ms ({mejora1}% más rápido)")
resultados_globales.append(("Filtro rango de fechas", t1_antes, t1_despues, mejora1))


# ══════════════════════════════════════════════════════════
# ESCENARIO 2
# Problema: Subquery correlacionada en lugar de JOIN
# Causa del problema: la subquery se ejecuta UNA VEZ POR FILA
#                     de la tabla exterior (N+1 problem)
# ══════════════════════════════════════════════════════════

separador("ESCENARIO 2 — Subquery Correlacionada vs. JOIN")
print("  Caso de negocio: 'Clientes premium con su total de compras'")
print("  Problema       : subquery correlacionada ejecuta una")
print("                   consulta extra por cada cliente")

SQL_2_LENTA = """
    SELECT
        c.customer_id,
        c.full_name,
        c.region,
        (SELECT SUM(s.total_amount)
         FROM   sales s
         WHERE  s.customer_id = c.customer_id
           AND  s.status = 'Completed') AS total_compras
    FROM customers c
    WHERE c.is_premium = 1
    ORDER BY total_compras DESC
    LIMIT 20
"""

SQL_2_OPTIMA = """
    SELECT
        c.customer_id,
        c.full_name,
        c.region,
        SUM(s.total_amount)  AS total_compras
    FROM   customers c
    JOIN   sales s
        ON s.customer_id = c.customer_id
       AND s.status = 'Completed'
    WHERE  c.is_premium = 1
    GROUP BY c.customer_id, c.full_name, c.region
    ORDER BY total_compras DESC
    LIMIT 20
"""

sub("QUERY CON SUBQUERY CORRELACIONADA (problemática)")
mostrar_plan(cur, SQL_2_LENTA, "Subquery correlacionada")
t2_antes, filas2, _ = medir(cur, SQL_2_LENTA)
print(f"\n  Tiempo promedio : {t2_antes} ms")
print(f"  Filas devueltas : {filas2:,}")

# Crear índices de soporte
print("\n  [OPTIMIZACIÓN APLICADA]")
print("  → Crear índice en (customer_id, status) en tabla sales")
print("  → Crear índice en is_premium en tabla customers")
print("  → Reescribir la subquery como JOIN con GROUP BY")

cur.execute("""
    CREATE INDEX IF NOT EXISTS idx_sales_customer_status
    ON sales (customer_id, status)
""")
cur.execute("""
    CREATE INDEX IF NOT EXISTS idx_customers_premium
    ON customers (is_premium)
""")
conn.commit()

sub("QUERY CON JOIN + GROUP BY (optimizada)")
mostrar_plan(cur, SQL_2_OPTIMA, "JOIN optimizado")
t2_despues, filas2b, _ = medir(cur, SQL_2_OPTIMA)
mejora2 = round((t2_antes - t2_despues) / t2_antes * 100, 1)

print(f"\n  Tiempo promedio : {t2_despues} ms")
print(f"  Filas devueltas : {filas2b:,}")
print(f"\n  ✅ MEJORA: {t2_antes} ms → {t2_despues} ms ({mejora2}% más rápido)")
resultados_globales.append(("Subquery → JOIN", t2_antes, t2_despues, mejora2))


# ══════════════════════════════════════════════════════════
# ESCENARIO 3
# Problema: Reporte de ventas por categoría y región
#           usando funciones en el WHERE (impide uso de índice)
# ══════════════════════════════════════════════════════════

separador("ESCENARIO 3 — Función en WHERE vs. Columna Calculada")
print("  Caso de negocio: 'Ventas por categoría en el año 2023'")
print("  Problema       : usar STRFTIME() en el WHERE fuerza")
print("                   evaluar cada fila → no usa ningún índice")

SQL_3_LENTA = """
    SELECT
        p.category,
        COUNT(s.sale_id)      AS num_ventas,
        SUM(s.total_amount)   AS revenue_total,
        AVG(s.total_amount)   AS ticket_promedio,
        MAX(s.total_amount)   AS venta_maxima
    FROM   sales s
    JOIN   products p ON p.product_id = s.product_id
    WHERE  STRFTIME('%Y', s.sale_date) = '2023'
      AND  s.status = 'Completed'
    GROUP BY p.category
    ORDER BY revenue_total DESC
"""

SQL_3_OPTIMA = """
    SELECT
        p.category,
        COUNT(s.sale_id)      AS num_ventas,
        SUM(s.total_amount)   AS revenue_total,
        AVG(s.total_amount)   AS ticket_promedio,
        MAX(s.total_amount)   AS venta_maxima
    FROM   sales s
    JOIN   products p ON p.product_id = s.product_id
    WHERE  s.sale_date >= '2023-01-01'
      AND  s.sale_date <  '2024-01-01'
      AND  s.status = 'Completed'
    GROUP BY p.category
    ORDER BY revenue_total DESC
"""

sub("QUERY CON STRFTIME EN WHERE (problemática)")
mostrar_plan(cur, SQL_3_LENTA, "STRFTIME en WHERE")
t3_antes, _, resultado3 = medir(cur, SQL_3_LENTA)
print(f"\n  Tiempo promedio : {t3_antes} ms")
print(f"  Resultado (preview):")
print(f"  {'Categoría':<25} {'Ventas':>8} {'Revenue':>12} {'Ticket Prom':>12}")
print(f"  {'-'*60}")
for row in resultado3[:5]:
    print(f"  {str(row[0]):<25} {row[1]:>8,} {row[2]:>12,.2f} {row[3]:>12,.2f}")

print("\n  [OPTIMIZACIÓN APLICADA]")
print("  → Reemplazar STRFTIME('%Y', sale_date) = '2023'")
print("    por sale_date >= '2023-01-01' AND sale_date < '2024-01-01'")
print("  → Ahora SQLite puede usar el índice idx_sales_date_status")
print("    creado en el Escenario 1")

cur.execute("""
    CREATE INDEX IF NOT EXISTS idx_products_id
    ON products (product_id)
""")
conn.commit()

sub("QUERY CON RANGO DE FECHAS (optimizada)")
mostrar_plan(cur, SQL_3_OPTIMA, "Rango de fechas sin función")
t3_despues, _, resultado3b = medir(cur, SQL_3_OPTIMA)
mejora3 = round((t3_antes - t3_despues) / t3_antes * 100, 1)

print(f"\n  Tiempo promedio : {t3_despues} ms")
print(f"  Resultado (preview):")
print(f"  {'Categoría':<25} {'Ventas':>8} {'Revenue':>12} {'Ticket Prom':>12}")
print(f"  {'-'*60}")
for row in resultado3b[:5]:
    print(f"  {str(row[0]):<25} {row[1]:>8,} {row[2]:>12,.2f} {row[3]:>12,.2f}")

print(f"\n  ✅ MEJORA: {t3_antes} ms → {t3_despues} ms ({mejora3}% más rápido)")
resultados_globales.append(("STRFTIME → Rango de fechas", t3_antes, t3_despues, mejora3))


# ══════════════════════════════════════════════════════════
# RESUMEN FINAL
# ══════════════════════════════════════════════════════════

separador("RESUMEN FINAL — TABLA COMPARATIVA")
print(f"\n  {'Escenario':<32} {'Antes (ms)':>10} {'Después (ms)':>12} {'Mejora':>8}")
print(f"  {'─'*65}")
for nombre, antes, despues, mejora in resultados_globales:
    print(f"  {nombre:<32} {antes:>10.3f} {despues:>12.3f} {mejora:>7.1f}%")

print(f"\n  ÍNDICES CREADOS:")
cur.execute("SELECT name, tbl_name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'")
for idx in cur.fetchall():
    print(f"    - {idx[0]}  (tabla: {idx[1]})")

conn.close()

print(f"\n  ✅ Benchmark completado.")
print(f"  SIGUIENTE PASO: ejecuta  03_index_analysis.py")
print("=" * 62)
