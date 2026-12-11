"""Create an external key file without displaying its contents or overwriting an existing key."""
import argparse
import os
from pathlib import Path
from cryptography.fernet import Fernet

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("path", type=Path)
args = parser.parse_args()
args.path.parent.mkdir(parents=True, exist_ok=True)
with os.fdopen(os.open(args.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as stream:
    stream.write(Fernet.generate_key() + b"\n")
print("Security key created; keep it outside PostgreSQL and source control.")
