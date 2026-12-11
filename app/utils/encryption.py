from flask import current_app
import os
import base64
import hmac
import hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def get_encryption_key():
    key = current_app.config["TOTP_ENCRYPTION_KEY"]

    if not key:
        raise RuntimeError("TOTP_ENCRYPTION_KEY is not configured")

    return base64.urlsafe_b64decode(key)


def encrypt_secret(secret: str) -> str:

    key = get_encryption_key()

    aesgcm = AESGCM(key)

    # Generate a new random 12-byte nonce
    nonce = os.urandom(12)

    encrypted = aesgcm.encrypt(
        nonce,
        secret.encode("utf-8"),
        None
    )

    # Store nonce + encrypted data together
    encrypted_data = nonce + encrypted

    return base64.urlsafe_b64encode(
        encrypted_data
    ).decode("utf-8")


def decrypt_secret(encrypted_secret: str) -> str:

    key = get_encryption_key()

    encrypted_data = base64.urlsafe_b64decode(
        encrypted_secret
    )

    # First 12 bytes are the nonce
    nonce = encrypted_data[:12]

    ciphertext = encrypted_data[12:]

    aesgcm = AESGCM(key)

    decrypted = aesgcm.decrypt(
        nonce,
        ciphertext,
        None
    )

    return decrypted.decode("utf-8")


def generate_secret_fingerprint(secret):

    fingerprint_key = current_app.config["TOTP_FINGERPRINT_KEY"]

    return hmac.new(
        fingerprint_key.encode("utf-8"),
        secret.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()
