import sys

data = sys.stdin.read().split()
pos = 0


def take():
    global pos
    pos += 1
    return data[pos - 1]


out = []
for _ in range(int(take())):
    m, n, q = int(take()), int(take()), int(take())
    grid = [take() for _ in range(m)]
    out.append(f"{m} {n} {q}")
    for _ in range(q):
        r, c = int(take()), int(take())
        center = grid[r][c]
        k = 0
        # Grow the square one ring at a time while the new ring stays inside and matches.
        while True:
            t = k + 1
            if r - t < 0 or c - t < 0 or r + t >= m or c + t >= n:
                break
            rows_ok = all(grid[r - t][j] == center and grid[r + t][j] == center for j in range(c - t, c + t + 1))
            cols_ok = all(grid[i][c - t] == center and grid[i][c + t] == center for i in range(r - t, r + t + 1))
            if not (rows_ok and cols_ok):
                break
            k = t
        out.append(str(2 * k + 1))
print("\n".join(out))
