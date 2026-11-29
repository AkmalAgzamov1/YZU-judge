import sys

# Every 2 bottles you drink leave enough empties, with one borrowed, for one more.
print("\n".join(str(n + n // 2) for n in map(int, sys.stdin.read().split())))
