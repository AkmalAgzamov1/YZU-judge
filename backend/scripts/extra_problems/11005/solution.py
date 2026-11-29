import sys

data = sys.stdin.read().split()
pos = 0


def take():
    global pos
    pos += 1
    return int(data[pos - 1])


def cost_in(number, base, cost):
    if number == 0:
        return cost[0]
    total = 0
    while number:
        total += cost[number % base]
        number //= base
    return total


out = []
for case in range(1, take() + 1):
    if case > 1:
        out.append("")
    cost = [take() for _ in range(36)]
    out.append(f"Case {case}:")
    for _ in range(take()):
        number = take()
        costs = {base: cost_in(number, base, cost) for base in range(2, 37)}
        best = min(costs.values())
        bases = " ".join(str(base) for base in range(2, 37) if costs[base] == best)
        out.append(f"Cheapest base(s) for number {number}: {bases}")
print("\n".join(out))
