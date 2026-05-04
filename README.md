# Auditoría y Optimización de Queries SQL — Sales Database

**Herramienta:** Python · SQLite  
**Tipo de problema:** Queries SQL lentas en base de datos de ventas → Optimización con índices y reescritura  
**Autor:** Rodrigo Alonso Quezada Ccahuana  
**Volumen de datos:** 100,000 transacciones · 5,000 clientes · 22 productos

---

## ¿Cuál era el problema?

Una base de datos de ventas con 100,000 registros presentaba **tres patrones de queries problemáticas** que son extremadamente comunes en sistemas reales y que degradan el rendimiento de reportes, dashboards y aplicaciones conforme el volumen de datos crece:

- **Full Table Scan en filtros por fecha:** cada consulta de ventas por período recorría las 100,000 filas completas, sin importar cuántos registros cumplían el filtro.
- **Subquery correlacionada (problema N+1):** una subquery dentro del `SELECT` se ejecutaba una vez por cada cliente del resultado, generando miles de micro-consultas encadenadas en lugar de una sola operación.
- **Función en cláusula WHERE:** envolver una columna en `STRFTIME()` (o cualquier función) dentro del `WHERE` impide que el motor SQL use índices existentes, forzando un escaneo completo.

> **Impacto en el negocio:** en producción, estos patrones pueden convertir reportes que deberían tomar menos de 1 segundo en procesos de varios minutos, bloqueando dashboards y generando timeouts en aplicaciones.

---

## ¿Qué solución se aplicó?

El proyecto está compuesto por **3 scripts que se ejecutan en secuencia**, cada uno con un propósito específico:

**Script 01 — Generación de la base de datos**  
Crea el archivo `sales_database.db` con 3 tablas relacionadas y 100,000 registros de ventas simulados con datos realistas (productos, clientes por región, canales de venta, estados de transacción). La base de datos se genera **intencionalmente sin índices** para poder medir el impacto real de la optimización.

**Script 02 — Benchmark de queries**  
Ejecuta cada query problemática, mide su tiempo de respuesta promedio (5 repeticiones para eliminar ruido), aplica la optimización (índice o reescritura), y mide nuevamente. Muestra el plan de ejecución con `EXPLAIN QUERY PLAN` antes y después para visualizar el cambio en la estrategia del motor.

**Script 03 — Reporte de auditoría**  
Genera el entregable final: estadísticas de la base de datos, catálogo de índices creados, KPIs de negocio calculados con las queries optimizadas, y recomendaciones documentadas para el equipo técnico.

---

## Resultados: Tabla Comparativa Antes vs. Después

![Resultados del benchmark](imagenes/benchmark_resultados.png)

| Escenario | Tiempo ANTES | Tiempo DESPUÉS | Mejora |
|---|---|---|---|
| Filtro por rango de fechas | 11.4 ms | 6.1 ms | **46.9% más rápido** |
| Subquery correlacionada → JOIN | 3,918 ms | 8.5 ms | **99.8% más rápido** |
| STRFTIME en WHERE → Rango literal | 29.2 ms | 18.0 ms | **38.4% más rápido** |

> El Escenario 2 es el más impactante: una sola reescritura de la query redujo el tiempo de **casi 4 segundos a 8 milisegundos** — sin cambiar el resultado ni la base de datos, solo la forma de escribir la consulta.

---

## Plan de ejecución: EXPLAIN QUERY PLAN

Esta es la diferencia en la estrategia interna del motor SQL para el Escenario 2:

![EXPLAIN QUERY PLAN comparativo](imagenes/explain_query_plan.png)

**Sin optimizar:** `SCAN c → CORRELATED SCALAR SUBQUERY → SCAN s` (recorre toda la tabla sales por cada cliente)  
**Optimizado:** `SEARCH USING INDEX idx_customers_premium → SEARCH USING INDEX idx_sales_customer_status` (acceso directo por índice)

---

## Índices creados durante la auditoría

| Índice | Tabla | Columnas | Propósito |
|---|---|---|---|
| `idx_sales_date_status` | sales | (sale_date, status) | Acelerar filtros por período y estado |
| `idx_sales_customer_status` | sales | (customer_id, status) | Acelerar JOINs con clientes completados |
| `idx_customers_premium` | customers | (is_premium) | Filtrar clientes premium eficientemente |
| `idx_products_id` | products | (product_id) | Soporte para JOINs con productos |

---

## KPIs de negocio (reporte final optimizado)

![KPIs de negocio](imagenes/kpis_negocio.png)

---

## Cómo ejecutar este proyecto

**Requisitos:** Python 3.8 o superior. No requiere instalar librerías externas — SQLite viene incluido en Python.

```bash
# Paso 1: Generar la base de datos con 100,000 registros
python 01_generate_database.py

# Paso 2: Ejecutar el benchmark de queries (antes vs. después)
python 02_benchmark_queries.py

# Paso 3: Ver el reporte de auditoría completo
python 03_index_analysis.py
```

Los tres scripts deben ejecutarse en ese orden y desde la misma carpeta.

---

## ¿Tienes queries lentas en tu base de datos?

Estos mismos patrones de optimización aplican a MySQL, PostgreSQL y SQL Server. Si tienes reportes que tardan demasiado, consultas que sobrecargan tu servidor o una base de datos que creció más de lo esperado, puedo:

- Auditar tus queries actuales e identificar los cuellos de botella
- Diseñar la estrategia de índices correcta para tu esquema
- Reescribir las queries problemáticas con el mismo resultado y mejor rendimiento
- Documentar todo el proceso para que tu equipo técnico pueda mantenerlo

**Perfil en Workana:** [Rodrigo Alonso Quezada Ccahuana](https://www.workana.com/freelancer/845d639cbf48f4b1e6a3ab5d268d5faa)

---

*Python & SQL Data Developer · Lima, Perú*
