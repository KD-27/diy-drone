"""Weight, thrust, flight time and cost from parts.csv.

python parts/budget.py    print the results and refresh the tables in parts/README.md
"""
import csv
import math
from pathlib import Path

HERE = Path(__file__).parent
LKR_PER_USD = 333          # 22 December 2026
WEIGHT_LIMIT_G, COST_TARGET_USD = 800, 600

# EMAX's published test: 2000KV motor, the same Gemfan SL5125 propeller, 24 V
TEST_KV, TEST_V, TEST_THRUST_G, TEST_W = 2000, 24.0, 1130, 516
KV, BATTERY_V, BATTERY_AH, USABLE = 2400, 14.8, 1.5, 0.8
ELECTRONICS_W = 6.0        # computer, scanner, sensors and boards (estimate)
HOVER_EFFICIENCY = 0.45    # battery to air; the EMAX test works out at 0.41 at full power
PROP_D = 0.127


def results(rows):
    grams = sum(float(r["qty"]) * float(r["grams_each"]) for r in rows)
    cost = {k: sum(float(r["qty"]) * float(r["usd_each"]) for r in rows if r["item"].startswith("Board") == k)
            for k in (False, True)}
    # At a lower speed, thrust falls with speed squared and power with speed cubed.
    speed = KV * BATTERY_V / (TEST_KV * TEST_V)
    thrust, watts = TEST_THRUST_G * speed ** 2, TEST_W * speed ** 3
    newtons = grams / 1000 * 9.81
    disc = math.pi * (PROP_D / 2) ** 2
    hover_w = 4 * (newtons / 4) ** 1.5 / math.sqrt(2 * 1.225 * disc) / HOVER_EFFICIENCY + ELECTRONICS_W
    return dict(grams=grams, bought=cost[False], boards=cost[True], total=cost[False] + cost[True],
                thrust=thrust, amps=watts / BATTERY_V, ratio=4 * thrust / grams, hover_w=hover_w,
                hover_a=hover_w / BATTERY_V, minutes=BATTERY_V * BATTERY_AH * USABLE / hover_w * 60)


def tables(rows, r):
    out = ["| Result | Value |", "|---|---|",
           f"| Take-off weight | {r['grams']:.0f} g (limit {WEIGHT_LIMIT_G} g) |",
           f"| Thrust per motor | about {r['thrust']:.0f} g at {r['amps']:.0f} A |",
           f"| Thrust to weight | {r['ratio']:.1f} : 1 |",
           f"| Hover power | {r['hover_w']:.0f} W, {r['hover_a']:.1f} A |",
           f"| Hover time | about {r['minutes']:.0f} minutes |",
           f"| Bought parts | ${r['bought']:.0f} |",
           f"| Three custom boards | ${r['boards']:.0f} (estimate) |",
           f"| **Total** | **${r['total']:.0f}, about LKR {round(r['total'] * LKR_PER_USD, -3):,.0f}** (target ${COST_TARGET_USD}) |",
           "", "| Item | Part | Qty | Weight | Cost | Price is |", "|---|---|---|---|---|---|"]
    for x in rows:
        part = f"[{x['part']}]({x['source']})" if x["source"] else x["part"]
        q = float(x["qty"])
        out.append(f"| {x['item']} | {part} | {x['qty']} | {q * float(x['grams_each']):g} g | "
                   f"${q * float(x['usd_each']):.2f} | {x['price_basis']} |")
    return "\n".join(out)


if __name__ == "__main__":
    rows = list(csv.DictReader((HERE / "parts.csv").open(encoding="utf-8")))
    r = results(rows)
    text = tables(rows, r)
    page = HERE / "README.md"
    s = page.read_text(encoding="utf-8")
    a, b = "<!-- budget start -->", "<!-- budget end -->"
    page.write_text(s[:s.index(a) + len(a)] + "\n" + text + "\n" + s[s.index(b):], encoding="utf-8", newline="\n")
    print(text.split("\n\n")[0])
    if r["grams"] > WEIGHT_LIMIT_G or r["total"] > COST_TARGET_USD:
        raise SystemExit("OVER the weight limit or cost target")
