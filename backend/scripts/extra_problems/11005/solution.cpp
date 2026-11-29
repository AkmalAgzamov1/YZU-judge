#include <cstdio>

int cost[36];

int cost_in(long long number, int base) {
    if (number == 0) return cost[0];
    int total = 0;
    for (; number; number /= base) total += cost[number % base];
    return total;
}

int main() {
    int cases;
    scanf("%d", &cases);
    for (int c = 1; c <= cases; c++) {
        if (c > 1) printf("\n");
        for (int i = 0; i < 36; i++) scanf("%d", &cost[i]);
        printf("Case %d:\n", c);
        int queries;
        scanf("%d", &queries);
        while (queries--) {
            long long number;
            scanf("%lld", &number);
            int costs[37], best = 1 << 30;
            for (int b = 2; b <= 36; b++) {
                costs[b] = cost_in(number, b);
                if (costs[b] < best) best = costs[b];
            }
            printf("Cheapest base(s) for number %lld:", number);
            for (int b = 2; b <= 36; b++)
                if (costs[b] == best) printf(" %d", b);
            printf("\n");
        }
    }
}
