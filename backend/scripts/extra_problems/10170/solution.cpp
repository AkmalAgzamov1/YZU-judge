#include <cmath>
#include <cstdio>

int main() {
    long long s, d;
    while (scanf("%lld %lld", &s, &d) == 2) {
        // The group of size k leaves on day S + (S+1) + ... + k = (k(k+1) - (S-1)S) / 2.
        // Find the smallest k whose last day is D or later.
        long long target = 2 * d + (s - 1) * s;
        long long k = (long long)sqrtl((long double)target) - 2;
        if (k < s) k = s;
        while (k * (k + 1) < target) k++;
        printf("%lld\n", k);
    }
}
