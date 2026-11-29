#include <cstdio>

int ones(int x) {
    int count = 0;
    for (; x; x >>= 1) count += x & 1;
    return count;
}

int main() {
    int n;
    scanf("%d", &n);
    while (n--) {
        int decimal, hex;
        char word[16];
        scanf("%s", word);
        sscanf(word, "%d", &decimal);
        sscanf(word, "%x", &hex);
        printf("%d %d\n", ones(decimal), ones(hex));
    }
}
