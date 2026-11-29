#include <cstdio>

int main() {
    int n;
    // Every 2 bottles you drink leave enough empties, with one borrowed, for one more.
    while (scanf("%d", &n) == 1) printf("%d\n", n + n / 2);
}
