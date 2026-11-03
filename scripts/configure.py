"""Create local secrets without overwriting existing configuration."""
import secrets
from pathlib import Path
root = Path(__file__).resolve().parent.parent
path = root / ".env"
if not path.exists():
    values = {
        "DEBUG": "True", "SECRET_KEY": secrets.token_urlsafe(64),
        "ALLOWED_HOSTS": "localhost,127.0.0.1,backend",
        "CORS_ALLOWED_ORIGINS": "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8080",
        "DSA_SERVICE_URL": "http://127.0.0.1:5050", "DSA_INTERNAL_API_KEY": secrets.token_hex(32),
        "POSTGRES_PASSWORD": secrets.token_hex(24), "REDIS_PASSWORD": secrets.token_hex(24),
        "ENABLE_SIMULATOR": "False", "SITE_ADDRESS": "http://localhost", "HTTP_PORT": "8080", "SECURE_SSL_REDIRECT": "False",
    }
    path.write_text("\n".join(f"{k}={v}" for k,v in values.items())+"\n", encoding="utf-8")
    print("Created .env with random local secrets.")
else:
    print("Existing .env preserved.")
frontend = root / "frontend/.env.local"
if not frontend.exists():
    frontend.write_text("NEXT_PUBLIC_API_URL=/api/v1\nAPI_PROXY_TARGET=http://127.0.0.1:8000\nNEXT_PUBLIC_WS_URL=ws://127.0.0.1:8000\n", encoding="utf-8")
    print("Created frontend/.env.local.")

