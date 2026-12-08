# Crea las tablas de PostgreSQL ejecutando crear_tablas.sql.
# Se corre desde backend/ con: python -m scripts.crear_tablas

from pathlib import Path
from app.comun import conexiones


RUTA_SQL = Path(__file__).parent / "crear_tablas.sql"

conexiones.abrir_conexiones()

try:
    sql = RUTA_SQL.read_text(encoding="utf-8")

    with conexiones.conexion_pg.cursor() as cur:
        cur.execute(sql)

        cur.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' ORDER BY table_name"
        )
        for fila in cur.fetchall():
            print(fila[0])

finally:
    conexiones.cerrar_conexiones()
