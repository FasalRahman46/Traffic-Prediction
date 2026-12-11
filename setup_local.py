"""Create a unique local-only environment file; never overwrite an existing one."""
from pathlib import Path
from secrets import token_urlsafe

path = Path(__file__).resolve().parent / ".env"
try:
    with path.open("x", encoding="utf-8") as env:
        env.write("DJANGO_SECRET_KEY=" + token_urlsafe(64) + "\n")
        env.write("DJANGO_DEBUG=1\nDJANGO_ALLOWED_HOSTS=127.0.0.1,localhost\n")
        env.write("GOOGLE_MAPS_API_KEY=\nOPENWEATHER_API_KEY=\n")
    print("Created private .env for local development. Do not commit it.")
except FileExistsError:
    print(".env already exists. No changes made.")
