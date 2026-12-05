from neo4j import GraphDatabase
from app.comun import config
import psycopg
import redis


#CONEXION CON NEO
URI = config.NEO4J_URI
AUTH = (config.NEO4J_USER, config.NEO4J_PASSWORD)

with GraphDatabase.driver(URI, auth=AUTH) as driver:
    driver.verify_connectivity()
    print("Connection established.")

#CONEXION CON POSTGRES

# Connect to an existing database
with psycopg.connect(
    dbname=config.POSTGRES_DB,
    user=config.POSTGRES_USER,
    host=config.POSTGRES_HOST,
    port=config.POSTGRES_PORT,
    password=config.POSTGRES_PASSWORD
    ) as conn:

    # Open a cursor to perform database operations
    with conn.cursor() as cur:

        cur.execute("""
            SELECT 1
            """)

        print(cur.fetchone())


#CONEXION REDIS

user_connection = redis.Redis(host=config.REDIS_HOST, port=config.REDIS_PORT, decode_responses=True)

print(user_connection.ping())