import sys

data = sys.stdin.read().split()
n = int(data[0])
out = []
for word in data[1:n + 1]:
    b1 = bin(int(word, 10)).count("1")
    b2 = bin(int(word, 16)).count("1")
    out.append(f"{b1} {b2}")
print("\n".join(out))
