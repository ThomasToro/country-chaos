from neo4j import GraphDatabase
from app.comun import config
import psycopg
import redis


driver_neo4j = None
conexion_pg = None
cliente_redis = None

def abrir_conexiones():
    global driver_neo4j
    global conexion_pg
    global cliente_redis

    #CONEXION CON NEO
    URI = config.NEO4J_URI
    AUTH = (config.NEO4J_USER, config.NEO4J_PASSWORD)

    driver_neo4j= GraphDatabase.driver(URI, auth=AUTH)
    driver_neo4j.verify_connectivity()

    #CONEXION CON POSTGRES

    # Connect to an existing database
    conexion_pg=  psycopg.connect(
        dbname=config.POSTGRES_DB,
        user=config.POSTGRES_USER,
        host=config.POSTGRES_HOST,
        port=config.POSTGRES_PORT,
        password=config.POSTGRES_PASSWORD,
        autocommit=True
        )
    # lo que tenia anrtes se va a /health

    
    #CONEXION REDIS

    cliente_redis = redis.Redis(host=config.REDIS_HOST, port=config.REDIS_PORT, decode_responses=True)
    cliente_redis.ping()


def cerrar_conexiones():
    global driver_neo4j
    global conexion_pg
    global cliente_redis

    if driver_neo4j is not None:
        driver_neo4j.close()

    if conexion_pg is not None:
        conexion_pg.close()

    if cliente_redis is not None:
        cliente_redis.close()