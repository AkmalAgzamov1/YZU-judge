import sys

data = sys.stdin.read().split()
n = int(data[0])
out = []
for i in range(n):
    s, d = int(data[1 + 2 * i]), int(data[2 + 2 * i])
    if d > s or (s + d) % 2:
        out.append("impossible")
    else:
        out.append(f"{(s + d) // 2} {(s - d) // 2}")
print("\n".join(out))
