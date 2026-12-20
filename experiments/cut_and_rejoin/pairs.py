"""Frame pairs to match: same player within 10 s, every pair; same player further apart and different players, only
between every second frame (0.5 s steps). No true positions are used."""
import csv

P = ["esco", "allganja", "vovchik"]
F = {p: [(r["name"], float(r["t"])) for r in csv.DictReader(open(f"frames/r03_CT_{p}/frames.csv"))] for p in P}
for a in P:
    for b in P[P.index(a):]:
        A, B = F[a], F[b]
        if a == b:
            L = [(A[i][0], A[j][0]) for i in range(len(A)) for j in range(i + 1, len(A))
                 if A[j][1] - A[i][1] <= 10.01 or (i % 2 == 0 and j % 2 == 0)]
        else:
            L = [(x[0], y[0]) for x in A[::2] for y in B[::2]]
        open(f"pairs_{a}_{b}.txt", "w").write("".join(f"{x} {y}\n" for x, y in L))
        print(a, b, len(L))
