import sys

data = sys.stdin.buffer.read().split()
pos = 0
out = []
while pos < len(data):
    n = int(data[pos])
    numbers = sorted(map(int, data[pos + 1:pos + 1 + n]))
    pos += 1 + n
    low = numbers[(n - 1) // 2]
    high = numbers[n // 2]
    # Every A between the two middle numbers gives the same smallest sum.
    in_input = sum(1 for x in numbers if low <= x <= high) if low != high else numbers.count(low)
    out.append(f"{low} {in_input} {high - low + 1}")
print("\n".join(out))
