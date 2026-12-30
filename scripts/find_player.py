# find_player.py: the exact in-game name of the one player whose name contains <part> (any case) at a tick.
# Usage: python find_player.py m01.dem 19680 logga
import sys
from demoparser2 import DemoParser

demo, tick, part = sys.argv[1], int(sys.argv[2]), sys.argv[3].lower()
names = sorted(set(DemoParser(demo).parse_ticks(["X"], ticks=[tick])["name"]))
found = [n for n in names if part in n.lower()]
if len(found) == 1:
    print(found[0])
else:
    sys.exit(f"{len(found)} players match '{part}' at tick {tick}: {names}")
