#include <cstdio>

char grid[105][105];

int main() {
    int t;
    scanf("%d", &t);
    while (t--) {
        int m, n, q;
        scanf("%d %d %d", &m, &n, &q);
        for (int i = 0; i < m; i++) scanf("%s", grid[i]);
        printf("%d %d %d\n", m, n, q);
        while (q--) {
            int r, c, k = 0;
            scanf("%d %d", &r, &c);
            char center = grid[r][c];
            // Grow the square one ring at a time while the new ring stays inside and matches.
            for (;;) {
                int s = k + 1;
                if (r - s < 0 || c - s < 0 || r + s >= m || c + s >= n) break;
                bool ok = true;
                for (int j = c - s; j <= c + s && ok; j++)
                    ok = grid[r - s][j] == center && grid[r + s][j] == center;
                for (int i = r - s; i <= r + s && ok; i++)
                    ok = grid[i][c - s] == center && grid[i][c + s] == center;
                if (!ok) break;
                k = s;
            }
            printf("%d\n", 2 * k + 1);
        }
    }
}
