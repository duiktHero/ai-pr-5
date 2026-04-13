from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken
from werkzeug.security import check_password_hash, generate_password_hash


def build_cipher(encryption_key: str) -> Fernet:
    return Fernet(encryption_key.encode("utf-8"))


def encrypt_text(cipher: Fernet, value: str) -> str:
    return cipher.encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_text(cipher: Fernet, value: str) -> str:
    try:
        return cipher.decrypt(value.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return "Невідомий користувач"


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    return check_password_hash(password_hash, password)