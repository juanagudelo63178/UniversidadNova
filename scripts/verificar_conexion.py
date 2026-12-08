"""Verifica conexion desde Python, sin revelar credenciales."""
import os
from pymongo import MongoClient
from dotenv import load_dotenv
load_dotenv()
uri=os.environ.get("MONGODB_URI")
if not uri:
    raise SystemExit("Falta MONGODB_URI en el entorno")
client=MongoClient(uri,serverSelectionTimeoutMS=10000)
print("MongoDB ping:",client.admin.command("ping")["ok"] == 1)
print("Base:",client["UniversidadNovaRAG"].name)
print("Colecciones:",len(client["UniversidadNovaRAG"].list_collection_names()))
