#include <cstdio>

int main() {
    int n;
    scanf("%d", &n);
    while (n--) {
        long long s, d;
        scanf("%lld %lld", &s, &d);
        if (d > s || (s + d) % 2) puts("impossible");
        else printf("%lld %lld\n", (s + d) / 2, (s - d) / 2);
    }
}
