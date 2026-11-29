import sys
from math import isqrt

out = []
data = sys.stdin.read().split()
for i in range(0, len(data) - 1, 2):
    s, d = int(data[i]), int(data[i + 1])
    # The group of size k leaves on day S + (S+1) + ... + k = (k(k+1) - (S-1)S) / 2.
    # Find the smallest k whose last day is D or later.
    target = 2 * d + (s - 1) * s
    k = max(s, isqrt(target) - 1)
    while k * (k + 1) < target:
        k += 1
    out.append(str(k))
print("\n".join(out))
