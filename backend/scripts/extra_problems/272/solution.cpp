#include <cstdio>

int main() {
    bool opening = true;
    int c;
    while ((c = getchar()) != EOF) {
        if (c == '"') {
            fputs(opening ? "``" : "''", stdout);
            opening = !opening;
        } else {
            putchar(c);
        }
    }
}
