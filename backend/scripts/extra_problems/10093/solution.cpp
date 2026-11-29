#include <cstdio>

int value(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'A' && c <= 'Z') return c - 'A' + 10;
    return c - 'a' + 36;
}

int main() {
    static char word[200000];
    while (scanf("%s", word) == 1) {
        char *p = word;
        if (*p == '+' || *p == '-') p++;
        int largest = 0, total = 0;
        for (; *p; p++) {
            int d = value(*p);
            if (d > largest) largest = d;
            total += d;
        }
        int answer = 0;
        int smallest = largest + 1 < 2 ? 2 : largest + 1;
        // In base N, a number is divisible by N - 1 exactly when its digit sum is.
        for (int n = smallest; n <= 62; n++)
            if (total % (n - 1) == 0) { answer = n; break; }
        if (answer) printf("%d\n", answer);
        else puts("such number is impossible!");
    }
}
