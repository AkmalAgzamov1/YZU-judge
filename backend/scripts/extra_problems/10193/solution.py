import sys
from math import gcd

data = sys.stdin.read().split()
n = int(data[0])
out = []
for p in range(1, n + 1):
    a, b = int(data[2 * p - 1], 2), int(data[2 * p], 2)
    # A common L exists exactly when both numbers share a factor bigger than 1.
    message = "All you need is love!" if gcd(a, b) > 1 else "Love is not all you need!"
    out.append(f"Pair #{p}: {message}")
print("\n".join(out))
