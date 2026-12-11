import os
import jwt

from functools import lru_cache
from jwt import PyJWKClient

from dotenv import load_dotenv

load_dotenv()

AUTH0_DOMAIN = os.getenv("AUTH0_DOMAIN_KONO").strip().rstrip("/")
AUTH0_AUDIENCE = os.getenv("AUTH0_AUDIENCE").strip()

AUTH0_ISSUER = f"https://{AUTH0_DOMAIN}/"
JWKS_URL = f"{AUTH0_ISSUER}.well-known/jwks.json"


@lru_cache(maxsize=1)
def get_jwks_client():
    return PyJWKClient(JWKS_URL)


def validate_auth0_token(token: str) -> dict:
    """
    Validate an Auth0 access token.

    Returns verified claims if valid.
    Raises an exception if invalid.
    """
    if not token or not isinstance(token, str):
        raise ValueError("Token is required")

    token = token.strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()

    signing_key = get_jwks_client().get_signing_key_from_jwt(token)

    claims = jwt.decode(
        token,
        signing_key.key,
        algorithms=["RS256"],
        audience=AUTH0_AUDIENCE,
        issuer=AUTH0_ISSUER,
        options={"require": ["exp", "iss", "aud", "sub"]}
    )

    return {
        "valid": True,
        "sub": claims["sub"],
        "claims": claims
    }