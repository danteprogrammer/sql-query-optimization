"""
============================================================
  PROYECTO 2 - PORTAFOLIO FREELANCER
  Auditoría y Optimización de Queries SQL
  Autor: Rodrigo Alonso Quezada Ccahuana

  SCRIPT 1 DE 3: Generación de Base de Datos Simulada
  Motor: SQLite (incluido en Python, sin instalación extra)

  QUÉ HACE ESTE SCRIPT:
    - Crea un archivo 'sales_database.db' con datos realistas
    - Genera 3 tablas relacionadas: customers, products, sales
    - Inserta 100,000 registros de ventas (el volumen real
      donde la optimización SQL hace la diferencia)
    - Fuerza intencionalmente la AUSENCIA de índices para
      que el Script 2 pueda demostrar el impacto real
============================================================
"""

import sqlite3
import random
import time
from datetime import date, timedelta

DB_FILE = "sales_database.db"

# ----------------------------------------------------------
# DATOS MAESTROS REALISTAS
# ----------------------------------------------------------

CATEGORIAS = ["Electronics", "Clothing", "Food & Beverage",
               "Home & Garden", "Sports", "Books", "Toys"]

PRODUCTOS = [
    ("Laptop Pro 15", "Electronics", 899.99),
    ("Wireless Mouse", "Electronics", 29.99),
    ("USB-C Hub", "Electronics", 49.99),
    ("4K Monitor", "Electronics", 349.99),
    ("Mechanical Keyboard", "Electronics", 129.99),
    ("Running Shoes", "Sports", 89.99),
    ("Yoga Mat", "Sports", 39.99),
    ("Protein Powder", "Food & Beverage", 54.99),
    ("Coffee Beans 1kg", "Food & Beverage", 24.99),
    ("Green Tea Box", "Food & Beverage", 12.99),
    ("Classic T-Shirt", "Clothing", 19.99),
    ("Denim Jeans", "Clothing", 59.99),
    ("Winter Jacket", "Clothing", 149.99),
    ("Desk Lamp", "Home & Garden", 34.99),
    ("Bookshelf", "Home & Garden", 89.99),
    ("Garden Hose", "Home & Garden", 44.99),
    ("Python Programming", "Books", 39.99),
    ("Data Science Handbook", "Books", 49.99),
    ("Marketing Basics", "Books", 29.99),
    ("LEGO Classic Set", "Toys", 49.99),
    ("Board Game Strategy", "Toys", 34.99),
    ("Puzzle 1000pcs", "Toys", 19.99),
]

REGIONES    = ["Lima", "Arequipa", "Cusco", "Trujillo",
               "Chiclayo", "Piura", "Iquitos", "Tacna"]
CANALES     = ["Online", "In-Store", "Phone", "Partner"]
ESTADOS     = ["Completed", "Completed", "Completed",   # 75% completadas
               "Completed", "Returned", "Cancelled"]    # 25% incidencias

PRIMEROS    = ["Ana", "Luis", "Carlos", "María", "José",
               "Rosa", "Miguel", "Carmen", "Jorge", "Lucía"]
APELLIDOS   = ["García", "Rodríguez", "López", "Martínez",
               "González", "Pérez", "Sánchez", "Ramírez"]

# ----------------------------------------------------------
# FUNCIÓN AUXILIAR: fecha aleatoria en rango
# ----------------------------------------------------------

def random_date(start: date, end: date) -> str:
    delta = (end - start).days
    return (start + timedelta(days=random.randint(0, delta))).isoformat()

# ----------------------------------------------------------
# CREACIÓN DE LA BASE DE DATOS
# ----------------------------------------------------------

print("=" * 62)
print("  GENERACIÓN DE BASE DE DATOS — SALES DATABASE")
print("  Motor: SQLite  |  Registros objetivo: 100,000 ventas")
print("=" * 62)

import os
if os.path.exists(DB_FILE):
    os.remove(DB_FILE)
    print(f"\n[INFO] Archivo anterior '{DB_FILE}' eliminado.")

conn = sqlite3.connect(DB_FILE)
cur  = conn.cursor()

# Activar foreign keys y modo WAL (más rápido para inserciones masivas)
cur.execute("PRAGMA foreign_keys = ON")
cur.execute("PRAGMA journal_mode = WAL")

# ----------------------------------------------------------
# TABLA 1: customers
# ----------------------------------------------------------

cur.execute("""
CREATE TABLE customers (
    customer_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name     TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    region        TEXT    NOT NULL,
    signup_date   TEXT    NOT NULL,
    is_premium    INTEGER NOT NULL DEFAULT 0   -- 0=regular, 1=premium
)
""")

print("\n[1/4] Insertando clientes...", end=" ", flush=True)
t0 = time.time()

clientes = []
for i in range(1, 5_001):
    nombre   = f"{random.choice(PRIMEROS)} {random.choice(APELLIDOS)}"
    email    = f"user{i}@example.com"
    region   = random.choice(REGIONES)
    signup   = random_date(date(2019, 1, 1), date(2023, 12, 31))
    premium  = 1 if random.random() < 0.20 else 0   # 20% premium
    clientes.append((nombre, email, region, signup, premium))

cur.executemany(
    "INSERT INTO customers (full_name, email, region, signup_date, is_premium) "
    "VALUES (?, ?, ?, ?, ?)",
    clientes
)
print(f"{len(clientes):,} clientes insertados en {time.time()-t0:.2f}s")

# ----------------------------------------------------------
# TABLA 2: products
# ----------------------------------------------------------

cur.execute("""
CREATE TABLE products (
    product_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    product_name  TEXT    NOT NULL,
    category      TEXT    NOT NULL,
    unit_price    REAL    NOT NULL,
    stock         INTEGER NOT NULL DEFAULT 100
)
""")

print("[2/4] Insertando productos...", end=" ", flush=True)
t0 = time.time()

cur.executemany(
    "INSERT INTO products (product_name, category, unit_price, stock) "
    "VALUES (?, ?, ?, ?)",
    [(p[0], p[1], p[2], random.randint(50, 500)) for p in PRODUCTOS]
)
print(f"{len(PRODUCTOS)} productos insertados en {time.time()-t0:.2f}s")

# ----------------------------------------------------------
# TABLA 3: sales (100,000 registros)
# ----------------------------------------------------------

cur.execute("""
CREATE TABLE sales (
    sale_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id   INTEGER NOT NULL,
    product_id    INTEGER NOT NULL,
    quantity      INTEGER NOT NULL,
    unit_price    REAL    NOT NULL,
    total_amount  REAL    NOT NULL,
    sale_date     TEXT    NOT NULL,
    channel       TEXT    NOT NULL,
    status        TEXT    NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (product_id)  REFERENCES products(product_id)
)
""")

# NOTA IMPORTANTE: NO creamos índices aquí a propósito.
# El Script 2 demostrará el rendimiento SIN índices primero,
# y luego el rendimiento CON índices (la diferencia es el hallazgo clave).

print("[3/4] Insertando 100,000 registros de ventas...", end=" ", flush=True)
t0 = time.time()

ventas = []
num_clientes  = len(clientes)
num_productos = len(PRODUCTOS)

for _ in range(100_000):
    cust_id  = random.randint(1, num_clientes)
    prod_id  = random.randint(1, num_productos)
    precio   = PRODUCTOS[prod_id - 1][2]
    qty      = random.randint(1, 5)
    total    = round(precio * qty, 2)
    fecha    = random_date(date(2021, 1, 1), date(2024, 6, 30))
    canal    = random.choice(CANALES)
    estado   = random.choice(ESTADOS)
    ventas.append((cust_id, prod_id, qty, precio, total, fecha, canal, estado))

cur.executemany(
    "INSERT INTO sales "
    "(customer_id, product_id, quantity, unit_price, total_amount, "
    " sale_date, channel, status) "
    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
    ventas
)

print(f"{len(ventas):,} ventas insertadas en {time.time()-t0:.2f}s")

conn.commit()

# ----------------------------------------------------------
# VERIFICACIÓN FINAL
# ----------------------------------------------------------

print("[4/4] Verificando integridad de la base de datos...")

counts = {}
for tabla in ("customers", "products", "sales"):
    cur.execute(f"SELECT COUNT(*) FROM {tabla}")
    counts[tabla] = cur.fetchone()[0]

cur.execute("SELECT SUM(total_amount) FROM sales WHERE status = 'Completed'")
revenue = cur.fetchone()[0]

conn.close()

print("\n" + "=" * 62)
print("  BASE DE DATOS GENERADA EXITOSAMENTE")
print("=" * 62)
print(f"  Archivo creado  : {DB_FILE}")
print(f"  Clientes        : {counts['customers']:,}")
print(f"  Productos       : {counts['products']:,}")
print(f"  Ventas          : {counts['sales']:,}")
print(f"  Revenue total   : ${revenue:,.2f}")
print(f"\n  SIGUIENTE PASO  : ejecuta  02_benchmark_queries.py")
print("=" * 62)
