import sys

text = sys.stdin.read()
out = []
opening = True
for char in text:
    if char == '"':
        out.append("``" if opening else "''")
        opening = not opening
    else:
        out.append(char)
sys.stdout.write("".join(out))
