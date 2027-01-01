"""Check only the reviewed source inventory. Print paths and line numbers, never matched values."""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIST = "docs/development/DISTRIBUTION.txt"
IMAGES = {
    "docs/assets/social.png": "db3534b3d5252de659d63d0352176a19df10181a9aebe0d3395b0975a885399e",
    "docs/screenshots/agent.png": "2892ab1a2ae7945a149f06c34e8ec89585b0066665f66f45ad313668efdefa64",
    "docs/screenshots/benchmark.png": "27afce14701d2704b253194a649bfc8b51b84bbe264263a98b3caf42cd482d8d",
    "docs/screenshots/detection.png": "4e4b255bd4272f7febc80eab4ca60e134d9a7fd830ca4b2f97c079381e56b8e0",
    "docs/screenshots/events.png": "047e215f801bce60be9cf68e0552a87b2e436048600b97bc27bd97e3c77790a4",
    "docs/screenshots/evidence.png": "214956eaca0bc9e5684212845fbaa5b8a20d822406cc186eaa2682302ce53b11",
    "docs/screenshots/incident.png": "cbf7ed7d69eeb41b8429b6ebf2192519306fdc95de54d3f9b0f330fbc4227c26",
    "docs/screenshots/investigator.png": "c3eb2d69d51221b43bbe923e0e81f0d370d702baf5897ded47dda8c187b6a2a1",
    "docs/screenshots/laboratory.png": "105b7df8abfe3399239df7e3354f1e12d25cc1d0d99d523039362e65e5b3f3b4",
    "docs/screenshots/mobile.png": "aa940bd9f1dd09369fb3d7d19c20257db4ab4fde1010f5e5516d5aaa6a692d19",
    "docs/screenshots/overview.png": "486eafe73adcf599b4f7ec70c7a1300446f7f56422efb6d72c903a3f00cfa81f",
    "docs/screenshots/protection.png": "0906c5182aff796dc6fda414bd779e81429295dade4fa0dd89b569b53128f88b",
    "docs/screenshots/scenarios.png": "1e60a54b1111a96ef8b88b8480c0c368d50a4219c8c2913a865fa928bc4fb247",
}
SENSITIVE = re.compile(
    r"(?i)(?:[a-z]:[\\/]+users[\\/]|/(?:home|users)/[\w.-]+/|"
    r"-----BEGIN (?:\w+ )?PRIVATE KEY-----|(?:gh[pousr]_|github_pat_|sk-)[a-z0-9_-]{20,}|"
    r"AKIA[A-Z0-9]{16}|https?://[^/\s]+:[^/\s]+@|"
    r"(?:token|password|api_key|secret)\s*[:=]\s*['\"][\w./+=-]{14,}['\"]|"
    r"[\w.+-]+@(?!example\.org\b|[\w.-]*\.(?:test|invalid|example)\b)[\w.-]+\.[a-z]{2,}\b)"
)
UNSAFE = re.compile(
    r"(?i)(?:^|/)(?:\.git|\.run|\.venv|\.endpoint-local|\.integrity-lab|node_modules|data|dist|reports|models)(?:/|$)"
    r"|\.(?:png|jpe?g|pdf|zip|pyc|log|pem|key|pfx|sqlite\w*|db|env|gguf|jsonl|pt|joblib)$"
)


def main() -> int:
    files = (ROOT / LIST).read_text(encoding="utf-8").splitlines()
    if files != sorted(set(files)) or LIST not in files:
        raise ValueError("Inventory is not sorted or is incomplete")
    issues = 0
    staged = "--staged" in sys.argv
    if staged:
        names = subprocess.check_output(
            ["git", "ls-files", "--cached", "-z"], cwd=ROOT
        ).decode()
        if sorted(names.rstrip("\0").split("\0")) != files:
            raise ValueError("Index differs from inventory")
    for name in files:
        path = ROOT / name
        if (
            not path.is_file()
            or not path.resolve().is_relative_to(ROOT)
            or path.resolve() != path
            or path.stat().st_nlink != 1
            or (UNSAFE.search(name) and name not in IMAGES)
        ):
            raise ValueError("Unexpected source path")
        data = path.read_bytes()
        if staged:
            blob = subprocess.check_output(["git", "show", ":" + name], cwd=ROOT)
            if blob.replace(b"\r\n", b"\n") != data.replace(b"\r\n", b"\n"):
                raise ValueError("Unexpected staged content")
        if name in IMAGES:
            if hashlib.sha256(data).hexdigest() != IMAGES[name] or (
                staged and blob != data
            ):
                raise ValueError("Unreviewed image")
            continue
        lines = data.decode("utf-8-sig").splitlines()
        for number, line in enumerate(lines, 1):
            if SENSITIVE.search(line):
                issues += 1
                print("Review", name, number)
            if name.endswith(".md"):
                for ref in re.findall(r"\]\(([^)# ]+)", line):
                    if ref.startswith(("https://", "http://")):
                        continue
                    target = (path.parent / ref).resolve()
                    if (
                        not target.is_relative_to(ROOT)
                        or target.relative_to(ROOT).as_posix() not in files
                    ):
                        issues += 1
                        print("Missing reference", name, number)
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text())
    for name, pkg in lock["packages"].items():
        parent, _, child = name.rpartition("/node_modules/")
        if (
            pkg.get("inBundle")
            and parent == "node_modules/@tailwindcss/oxide-wasm32-wasi"
            and child in lock["packages"][parent]["bundleDependencies"]
            and "resolved" not in pkg
        ):
            continue
        if name and (
            not pkg.get("resolved", "").startswith("https://registry.npmjs.org/")
            or not pkg.get("integrity", "").startswith("sha512-")
        ):
            issues += 1
            print("Review package origin")
    print(
        len(files),
        "files,",
        len(lock["packages"]) - 1,
        "npm entries,",
        issues,
        "findings",
    )
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
