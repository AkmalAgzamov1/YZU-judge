#include <algorithm>
#include <cctype>
#include <iostream>
#include <string>
using namespace std;

int main() {
    int n;
    string line;
    getline(cin, line);
    n = stoi(line);
    int count[26] = {0};
    for (int i = 0; i < n && getline(cin, line); i++)
        for (char c : line)
            if (isalpha((unsigned char)c)) count[toupper(c) - 'A']++;

    int order[26];
    for (int i = 0; i < 26; i++) order[i] = i;
    // Most frequent first, ties in alphabetical order.
    stable_sort(order, order + 26, [&](int a, int b) { return count[a] > count[b]; });
    for (int i : order)
        if (count[i] > 0) cout << char('A' + i) << ' ' << count[i] << '\n';
}
