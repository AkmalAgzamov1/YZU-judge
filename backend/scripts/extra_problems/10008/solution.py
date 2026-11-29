import sys

lines = sys.stdin.read().split("\n")
n = int(lines[0])
counts = {}
for line in lines[1:n + 1]:
    for char in line.upper():
        if "A" <= char <= "Z":
            counts[char] = counts.get(char, 0) + 1

for letter, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
    print(letter, count)
