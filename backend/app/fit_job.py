"""Fixed-purpose CPU worker. Only two bounded integers are accepted."""

import json
import sys

from app.forest import train

if __name__ == "__main__":
    seed, trees = map(int, sys.argv[1:])
    if not (0 <= seed <= 2147483647 and 16 <= trees <= 96 and trees % 2 == 0):
        raise ValueError("Invalid training parameters")
    raw, info = train(seed, trees, lambda stage: print(stage, flush=True))
    print(json.dumps([raw, info], allow_nan=False), flush=True)
