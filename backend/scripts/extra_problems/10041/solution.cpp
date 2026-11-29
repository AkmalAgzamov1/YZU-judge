#include <algorithm>
#include <cstdio>
#include <cstdlib>
using namespace std;

int main() {
    int cases;
    scanf("%d", &cases);
    while (cases--) {
        int r, s[500];
        scanf("%d", &r);
        for (int i = 0; i < r; i++) scanf("%d", &s[i]);
        sort(s, s + r);
        int median = s[r / 2];
        long long total = 0;
        for (int i = 0; i < r; i++) total += abs(s[i] - median);
        printf("%lld\n", total);
    }
}
