#include <cstdio>

long long gcd(long long a, long long b) { return b ? gcd(b, a % b) : a; }

long long parse(const char *s) {
    long long x = 0;
    for (; *s; s++) x = x * 2 + (*s - '0');
    return x;
}

int main() {
    int n;
    scanf("%d", &n);
    for (int p = 1; p <= n; p++) {
        char a[64], b[64];
        scanf("%s %s", a, b);
        // A common L exists exactly when both numbers share a factor bigger than 1.
        bool love = gcd(parse(a), parse(b)) > 1;
        printf("Pair #%d: %s\n", p, love ? "All you need is love!" : "Love is not all you need!");
    }
}
