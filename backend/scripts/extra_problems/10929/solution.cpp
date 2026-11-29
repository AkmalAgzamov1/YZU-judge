#include <cstdio>
#include <cstring>

int main() {
    char word[1105];
    while (scanf("%s", word) == 1 && strcmp(word, "0") != 0) {
        int rest = 0;
        for (char *p = word; *p; p++) rest = (rest * 10 + (*p - '0')) % 11;
        printf("%s is %sa multiple of 11.\n", word, rest == 0 ? "" : "not ");
    }
}
