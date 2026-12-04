
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "trainingai_db")

_client = None


def obtener_conexion():
    global _client

    if not MONGODB_URI:
        raise ValueError(
            "No se encontro MONGODB_URI en el archivo .env"
        )

    if _client is None:
        _client = MongoClient(
            MONGODB_URI,
            serverSelectionTimeoutMS=10000
        )

    return _client


def obtener_base_datos():
    cliente = obtener_conexion()
    return cliente[MONGODB_DATABASE]


def verificar_conexion():
    cliente = obtener_conexion()
    cliente.admin.command("ping")
    return True
