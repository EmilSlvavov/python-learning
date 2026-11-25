from importlib.metadata import PackageNotFoundError, version
import os
from pathlib import Path

from dotenv import load_dotenv

ENV_FILE = Path(__file__).parent.parent / ".env"

def get_package_version(name : str) -> str | None:
    try:
        return version(name)
    except PackageNotFoundError:
        return None

def looks_like_openai_key(key: str) -> bool:
    return key.startswith("sk-") and len(key) > 19 and " " not in key

def mask(secret: str) -> str:
    if len(secret) < 8:
        return "****"
    return f"{secret[:4]}...{secret[-4:]}"

def main() -> None:
    print("=== OpenAI setup check ===")
    failures = 0
    for name in ("openai", "python-dotenv"):
        if ver:= get_package_version(name):
            print(f"[OK] {name} installed: {ver}")
        else:
            print(f"[FAIL] {name} is not installed. Run: python -m pip install {name}")
            failures += 1
    load_dotenv(ENV_FILE)
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        print("[FAIL] OPENAI_API_KEY is missing from .env")
        failures += 1
    else:
        print(f"[OK] OPENAI_API_KEY found: {mask(key)}")
        if looks_like_openai_key(key):
            print("[OK] Key fromat looks right")
        else:
            print("[FAIL] Key format looks wrong (it should start with sk- and have no spaces)")
            failures += 1
    if failures == 0:
        print("All checks passed.")
    else:
        print(f"{failures} check(s) failed.")

if __name__ == "__main__":
    main()
