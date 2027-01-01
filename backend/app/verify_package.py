import sys
from pathlib import Path

from app.integrity import verify_zip

if __name__ == "__main__":
    path = Path(sys.argv[1])
    if path.suffix.lower() != ".zip" or not path.is_file() or path.stat().st_size > 8000000:
        raise SystemExit("Expected a bounded evidence ZIP")
    result = verify_zip(path.read_bytes())
    print(result)
    raise SystemExit(0 if result == "VERIFIED" else 1)
