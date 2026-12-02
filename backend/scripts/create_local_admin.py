"""Create a new local Santa Rosa administrator with interactive password entry."""
import argparse
import sys
from getpass import getpass

from fastapi import HTTPException
from pydantic import ValidationError

from app.api.v1.user_registration import NewUser, register_user
from app.database.connection import SessionLocal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username")
    parser.add_argument("first_name")
    parser.add_argument("last_name")
    args = parser.parse_args()
    if not sys.stdin.isatty():
        parser.error("Use an interactive terminal for private password entry.")
    password = getpass("Contraseña (mínimo 15 caracteres): ")
    if password != getpass("Confirma la contraseña: "):
        parser.error("Las contraseñas deben coincidir.")
    try:
        data = NewUser(**vars(args), password=password)
    except ValidationError:
        parser.error("Revisa los nombres, el formato de usuario y la longitud de contraseña.")
    try:
        with SessionLocal.begin() as db:
            result = register_user(db, data, "administrator")
    except HTTPException as exc:
        parser.error(exc.detail)
    print(f"Cuenta administradora creada: {result['username']}")


if __name__ == "__main__":
    main()
