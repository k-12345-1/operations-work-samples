"""Reproduces every number in the memo from data/. Needs numpy and scipy."""
import csv, itertools, math
from collections import defaultdict
from statistics import mean, median, variance
import numpy as np
from scipy.stats import t

def load(bench):
    out = []
    for r in csv.DictReader(open(f"data/{bench}_model_results.csv")):
        n, p = int(r["N"]), float(r["Accuracy (%)"]) / 100
        d = dict(name=f'{r["model_name"]} / {r["harness"]}', n=n, p=p, cost=float(r["Cost ($)"]), W=None)
        if r["ci_upper"]:
            half = (float(r["ci_upper"]) - float(r["ci_lower"])) / 200
            q = t.ppf(.975, n - 1)
            total = p * (1 - p) * n / (n - 1)      # spread of one pass/fail run
            v3 = (half / q) ** 2 * n               # spread of three-run task averages = B + W/3
            W = 1.5 * (total - v3); B = v3 - W / 3 # W: luck between runs. B: difference between tasks
            d.update(W=W, B=B, share=B / (B + W), m1=q * math.sqrt((B + W) / n), m3=half,
                     f1=1.96 * math.sqrt(W / n), f3=1.96 * math.sqrt(W / 3 / n))
        out.append(d)
    return out

print("== 1. Cost and margins")
S = {b: load(b) for b in ("scbench", "spatialbench")}; total = 0
for b, s in S.items():
    k = [x for x in s if x["W"] is not None]; one = sum(x["cost"] for x in s) * s[0]["n"]; total += one
    print(f'{b}: {len(s)} setups, one pass ${one:,.0f}, three ${3*one:,.0f}, task share {median(x["share"] for x in k):.0%} '
          f'({min(x["share"] for x in k):.0%} to {max(x["share"] for x in k):.0%})')
    print(f'  similar tasks in general: +/-{100*median(x["m1"] for x in k):.1f} one run, {100*median(x["m3"] for x in k):.1f} three runs')
    print(f'  these exact tasks only:   +/-{100*median(x["f1"] for x in k):.1f} one run, {100*median(x["f3"] for x in k):.1f} three runs')
print(f"both: three runs ${3*total:,.0f}, of which runs two and three ${2*total:,.0f}")
g = [1 - x["m3"] / x["m1"] for s in S.values() for x in s if x["W"] is not None]
print(f"three runs tighten the margin by {min(g):.0%} to {max(g):.0%} across {len(g)} setups")

print("== 2. Break-even price of a new task, scBench")
sc = S["scbench"]; n = 195; sh = median(x["share"] for x in sc if x["W"] is not None); c = sum(x["cost"] for x in sc)
for s_ in (sh, .508):
    n1 = math.ceil(n / (s_ + (1 - s_) / 3)); print(f"task share {s_:.0%}: {n1-n} more tasks, break-even ${(3*n-n1)*c/(n1-n):,.0f}")

print("== 3. Replay: pick contenders from the first run only")
# The published margin fixes how many tasks had split results over three runs (share = 3W). On a split task
# the first run is equally likely to be any of the three, so its result can be redrawn. No model is needed.
rng = np.random.default_rng(2026); REPS = 100_000
def replay(s):
    s = sorted(s, key=lambda x: -x["p"]); mw = median(x["W"] for x in s if x["W"] is not None); n = s[0]["n"]; draws = []
    for x in s:
        w = mw if x["W"] is None else x["W"]; split = round(3 * w * n); passes = round(3 * x["p"] * n)
        # split tasks: a with one pass, b with two; a+b=split. a+2b+3c=passes. Variance is the same for any mix.
        b = split // 2; a = split - b
        while (passes - a - 2 * b) % 3: b += 1; a -= 1
        always = (passes - a - 2 * b) // 3
        draws.append((always + rng.binomial(a, 1/3, REPS) + rng.binomial(b, 2/3, REPS)) / n)
    return s, np.array(draws).T + rng.random((REPS, len(s))) * 1e-6   # random tie-break
def report(b):
    s, d = replay(S[b]); n = s[0]["n"]; cost = np.array([x["cost"] for x in s]); p = np.array([x["p"] for x in s])
    full = 3 * n * cost.sum(); order = np.argsort(-d, axis=1); rank = np.argsort(order, axis=1)
    print(b, f"full cost ${full:,.0f}. Three-run top six: {', '.join(x['name'] for x in s[:6])}")
    def show(label, keep):
        spend = n * cost.sum() + 2 * n * (keep * cost).sum(1); best = np.where(keep, p, 0).max(1); lost = (~keep[:, :6]).sum(1)
        print(f"  {label:32s} repeats {keep.sum(1).mean():4.1f} setups, saves {1-spend.mean()/full:5.1%} (${full-spend.mean():,.0f}), "
              f"all top six kept {np.mean(lost==0):4.0%}, top six lost {lost.mean():.2f}, top three all kept {np.mean(keep[:, :3].all(1)):.0%}, "
              f"best kept is within 0.5 pt {np.mean(p[0]-best<=.005):.1%}")
    for k in (6, 8, 10, 12): show(f"top {k} after one run", rank < k)
    six = np.sort(d, axis=1)[:, -6][:, None]
    for m in (2, 3, 4, 5): show(f"within {m} points of sixth place", d >= six - m / 100)
for b in S: report(b)

print("== 4. Check on the raw runs LatchBio released")
R = defaultdict(lambda: defaultdict(list))
for r in csv.DictReader(open("data/runs.csv")): R[r["benchmark"], r["setup"]][r["task"]].append(int(r["passed"]))
same = tot = 0; shares = []
for b in S:
    D = {k[1]: v for k, v in R.items() if k[0] == b}; W = []; B = []; PW = []; PB = []; hit = []
    for v in D.values():
        m = [mean(x) for x in v.values()]; w = mean(1.5 * a * (1 - a) for a in m); W.append(w); B.append(variance(m) - w / 3)
        same += sum(a in (0, 1) for a in m); tot += len(m)
    for x, y in itertools.combinations(D, 2):
        ts = [k for k in D[x] if k in D[y]]
        w = 2 * mean(1.5 * mean(D[z][k]) * (1 - mean(D[z][k])) for k in ts for z in (x, y)); PW.append(w)
        PB.append(variance([mean(D[x][k]) - mean(D[y][k]) for k in ts]) - w / 3)
    pr = mean(PB) / (mean(PB) + mean(PW)); shares.append(pr)
    print(f"{b}: {len(D)} setups, {len({k for v in D.values() for k in v})} tasks, task share {mean(B)/(mean(B)+mean(W)):.0%}, share when comparing two setups {pr:.0%}")
s_ = mean(shares); print(f"same result all three times: {same} of {tot} ({same/tot:.0%}). Comparing two: three runs tighten by {1-math.sqrt(s_+(1-s_)/3):.0%}")
