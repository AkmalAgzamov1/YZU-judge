#include <algorithm>
#include <cstdio>
#include <vector>
using namespace std;

int main() {
    int n;
    while (scanf("%d", &n) == 1) {
        vector<int> x(n);
        for (int i = 0; i < n; i++) scanf("%d", &x[i]);
        sort(x.begin(), x.end());
        int low = x[(n - 1) / 2], high = x[n / 2];
        // Inputs equal to low or high are the ones that can be A.
        int in_input = upper_bound(x.begin(), x.end(), high) - lower_bound(x.begin(), x.end(), low);
        printf("%d %d %d\n", low, in_input, high - low + 1);
    }
}
