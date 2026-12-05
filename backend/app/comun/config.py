#archivo para poder guardar las configuraciones que vienen del .env

from dotenv import load_dotenv
import os


load_dotenv()

POSTGRES_USER= os.getenv("POSTGRES_USER")
POSTGRES_PASSWORD= os.environ["POSTGRES_PASSWORD"]
POSTGRES_DB=os.getenv("POSTGRES_DB")
POSTGRES_PORT= int(os.getenv("POSTGRES_PORT","5432"))
POSTGRES_HOST=os.getenv("POSTGRES_HOST","localhost")

NEO4J_PASSWORD=os.environ["NEO4J_PASSWORD"]
NEO4J_URI= os.getenv("NEO4J_URI","neo4j://localhost:7687")
NEO4J_USER= os.getenv("NEO4J_USER","neo4j")

REDIS_HOST= os.getenv("REDIS_HOST","localhost")
REDIS_PORT= int(os.getenv("REDIS_PORT","6379"))


