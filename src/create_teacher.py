"""Create or update a locally configured teacher account."""

import getpass
import hashlib
import json
import os
from pathlib import Path
import secrets


def main():
    path = Path(__file__).parent / "teachers.json"
    username = input("Teacher username: ").strip()
    if not username:
        raise ValueError("Username cannot be empty")
    password = getpass.getpass("Teacher password: ")
    if not password or password != getpass.getpass("Confirm password: "):
        raise ValueError("Passwords must be nonempty and match")

    if path.exists():
        with path.open(encoding="utf-8") as file:
            teachers = json.load(file)
    else:
        teachers = {}
    salt = secrets.token_bytes(16)
    teachers[username] = {
        "salt": salt.hex(),
        "password_hash": hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, 600_000
        ).hex(),
    }
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as file:
        os.fchmod(file.fileno(), 0o600)
        json.dump(teachers, file, indent=2)
        file.write("\n")
    print(f"Teacher account saved to {path}")


if __name__ == "__main__":
    main()
