import re
p = r"C:\Users\psand\Desktop\Sports RocketGT\audit\02-math.md"
lines = open(p, encoding="utf-8").read().splitlines()
# expected pipe counts for tables: header rows define columns; detect rows whose unescaped pipe count differs from neighbours
for i, l in enumerate(lines, 1):
    if l.startswith("|"):
        n = len(re.findall(r"(?<!\\)\|", l))
        # print only suspicious: row with 16+ or 8+ in a 4-col table
        if n not in (5, 9, 3):
            print(i, "pipes=", n, l[:90])
