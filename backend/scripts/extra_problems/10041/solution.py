import sys

data = sys.stdin.read().split()
cases = int(data[0])
pos = 1
out = []
for _ in range(cases):
    r = int(data[pos])
    streets = sorted(map(int, data[pos + 1:pos + 1 + r]))
    pos += 1 + r
    median = streets[r // 2]
    out.append(str(sum(abs(s - median) for s in streets)))
print("\n".join(out))
