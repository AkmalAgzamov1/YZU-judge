import sys

DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

out = []
for word in sys.stdin.read().split():
    digits = [DIGITS.index(c) for c in word.lstrip("+-")]
    total = sum(digits)
    # In base N, a number is divisible by N - 1 exactly when its digit sum is.
    smallest = max(2, max(digits) + 1)
    base = next((n for n in range(smallest, 63) if total % (n - 1) == 0), None)
    out.append(str(base) if base else "such number is impossible!")
print("\n".join(out))
