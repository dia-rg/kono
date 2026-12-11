import secrets
import bcrypt
import string


def generate_client_secret() -> str:
    return secrets.token_urlsafe(48)


def hash_secret(secret: str) -> str:
    hashed = bcrypt.hashpw(
        secret.encode("utf-8"),
        bcrypt.gensalt()
    )
    return hashed.decode("utf-8")


def verify_secret(secret: str, hashed_secret: str) -> bool:
    return bcrypt.checkpw(
        secret.encode("utf-8"),
        hashed_secret.encode("utf-8")
    )


def generate_proofing_completion_code():
    allowed_char = string.ascii_uppercase + string.digits

    return ''.join(secrets.choice(allowed_char) for _ in range(8))
