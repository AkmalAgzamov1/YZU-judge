import sys

out = []
for word in sys.stdin.read().split():
    if word == "0":
        break
    verdict = "is" if int(word) % 11 == 0 else "is not"
    out.append(f"{word} {verdict} a multiple of 11.")
print("\n".join(out))
