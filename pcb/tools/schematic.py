"""Write a KiCad schematic from a plain Python parts list.

Every part is placed on a grid and every pin gets a net label, so the list in
each board's design.py is the single source for schematic, layout and orders.
"""
import json
import os
import re
import uuid

SHARE = r"C:\Program Files\KiCad\10.0\share\kicad"
NS = uuid.UUID("5f3c1c1e-0d3a-4f52-9a55-d40e00000000")
G = 1.27


def uid(*a):
    return str(uuid.uuid5(NS, "/".join(map(str, a))))


def parse(text):
    out, stack = [], []
    for t in re.finditer(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+', text):
        t = t.group()
        if t == "(":
            stack.append([])
        elif t == ")":
            x = stack.pop()
            (stack[-1] if stack else out).append(x)
        else:
            stack[-1].append(t)
    return out[0]


def dump(x, d=0):
    if not isinstance(x, list):
        return x
    s = "(" + " ".join(dump(i, d + 1) if isinstance(i, list) else i for i in x) + ")"
    return "\n" + "\t" * d + s if d and len(s) > 60 else s


def q(s):
    return '"%s"' % str(s).replace('"', '\\"')


def kids(x, k):
    return [i for i in x if isinstance(i, list) and i and i[0] == k]


_libs = {}


def library_symbol(ref):
    """A symbol from KiCad's own library, with anything it inherits filled in."""
    lib, name = ref.split(":")
    if lib not in _libs:
        with open(os.path.join(SHARE, "symbols", lib + ".kicad_sym"), encoding="utf-8") as f:
            _libs[lib] = {s[1].strip('"'): s for s in kids(parse(f.read()), "symbol")}
    s = _libs[lib][name]
    ext = kids(s, "extends")
    if ext:
        base = json.loads(json.dumps(library_symbol(lib + ":" + ext[0][1].strip('"'))))
        old = base[1].strip('"').split(":")[-1]
        base[1] = q(name)
        for u in kids(base, "symbol"):
            u[1] = q(u[1].strip('"').replace(old, name, 1))
        mine = {p[1]: p for p in kids(s, "property")}
        for i, p in enumerate(base):
            if isinstance(p, list) and p[0] == "property" and p[1] in mine:
                base[i] = mine[p[1]]
        return base
    return json.loads(json.dumps(s))


def box_symbol(name, left, right):
    """Our own simple symbol: pins are (number, name, type)."""
    n = max(len(left), len(right))
    w = max(5, round((max([len(p[1]) for p in left + right]) * 2 * 1.1 + 4) / 2 / G)) * G
    top = (n + 1) / 2 * 2.54
    top = round(top / G) * G

    def pin(p, x, y, r):
        return ["pin", p[2], "line", ["at", "%.2f" % x, "%.2f" % y, r], ["length", "2.54"],
                ["name", q(p[1]), ["effects", ["font", ["size", "1.27", "1.27"]]]], ["number", q(p[0]), ["effects", ["font", ["size", "1.27", "1.27"]]]]]
    pins = [pin(p, -w - 2.54, top - 2.54 * (i + 1), "0") for i, p in enumerate(left)]
    pins += [pin(p, w + 2.54, top - 2.54 * (i + 1), "180") for i, p in enumerate(right)]
    bot = top - 2.54 * (n + 1)
    fx = ["effects", ["font", ["size", "1.27", "1.27"]]]

    def prop(k, v, y):
        return ["property", q(k), q(v), ["at", "0", "%.2f" % y, "0"], json.loads(json.dumps(fx))]
    return ["symbol", q(name), ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
            prop("Reference", "U", top + 1.27), prop("Value", name, bot - 1.27), prop("Footprint", "", 0), prop("Datasheet", "", 0),
            ["symbol", q(name + "_0_1"), ["rectangle", ["start", "%.2f" % -w, "%.2f" % top], ["end", "%.2f" % w, "%.2f" % bot],
                                          ["stroke", ["width", "0.254"], ["type", "default"]], ["fill", ["type", "background"]]]],
            ["symbol", q(name + "_1_1"), *pins]]


def pins_of(sym):
    """number -> (x, y, angle, name, type), including every unit on the first sheet position."""
    out = {}
    for u in kids(sym, "symbol"):
        for p in kids(u, "pin"):
            a = kids(p, "at")[0]
            num = kids(p, "number")[0][1].strip('"')
            out[num] = (float(a[1]), float(a[2]), int(float(a[3])), kids(p, "name")[0][1].strip('"'), p[1], u[1].strip('"').split("_")[-2])
    return out


class Board:
    def __init__(self, folder, name, title, paper="A3"):
        self.dir, self.name, self.title, self.paper = folder, name, title, paper
        self.parts, self.syms, self.notes, self.side = [], {}, [], None    # side: a group with one tall part, drawn in its own column on the right

    def symbol(self, name, left, right):
        """left and right are strings like '1 VIN power_in, 2 GND power_in'."""
        def split(s):
            return [tuple(p.split()) for p in s.split(",") if p.strip()]
        self.syms["own:" + name] = box_symbol(name, split(left), split(right))

    def add(self, ref, sym, footprint, value, nets, lcsc="", group="Other", mpn=""):
        """nets maps pin numbers (or a pin name shared by several pins) to net names; None = not used."""
        if sym not in self.syms:
            self.syms[sym] = library_symbol(sym)
        pins = pins_of(self.syms[sym])
        full = {}
        for k, v in nets.items():
            hit = [k] if k in pins else [n for n, p in pins.items() if p[3] == k]
            assert hit, "%s has no pin %s: %s" % (ref, k, {n: p[3] for n, p in pins.items()})
            for n in hit:
                full[n] = v
        missing = [n + "=" + p[3] for n, p in pins.items() if n not in full]
        assert not missing, "%s pins without a decision: %s" % (ref, missing)
        self.parts.append(dict(ref=ref, sym=sym, fp=footprint, value=value, nets=full, lcsc=lcsc, group=group, mpn=mpn, pins=pins))

    def retype(self, sym, pin, kind):
        """Correct a pin's electrical type where our use of the chip differs from the library."""
        s = self.syms.setdefault(sym, library_symbol(sym))
        for u in kids(s, "symbol"):
            for p in kids(u, "pin"):
                if kids(p, "number")[0][1].strip('"') == pin:
                    p[1] = kind

    def r(self, ref, value, a, b, lcsc, group="Other", size="0402_1005Metric"):
        self.add(ref, "Device:R", "Resistor_SMD:R_" + size, value, {"1": a, "2": b}, lcsc, group)

    def c(self, ref, value, a, b, lcsc, group="Other", size="0402_1005Metric"):
        self.add(ref, "Device:C", "Capacitor_SMD:C_" + size, value, {"1": a, "2": b}, lcsc, group)

    def write(self, flags=()):
        base = os.path.join(self.dir, self.name)
        root = uid(self.name, "root")
        lib = ["kicad_symbol_lib", ["version", "20241209"], ["generator", q("drone")], ["generator_version", q("1.0")]]
        embed = ["lib_symbols"]
        for ref in list(self.syms) + ["power:PWR_FLAG"]:
            s = self.syms.get(ref) or library_symbol(ref)
            s = json.loads(json.dumps(s))
            n = ref.split(":")[1]
            for p in kids(s, "pin_names") + kids(s, "embedded_fonts"):
                pass
            lib.append(json.loads(json.dumps(s)))
            s[1] = q("drone:" + n)
            embed.append(s)
        with open(os.path.join(self.dir, "drone.kicad_sym"), "w", encoding="utf-8", newline="\n") as f:
            f.write(dump(lib) + "\n")
        with open(os.path.join(self.dir, "sym-lib-table"), "w", newline="\n") as f:
            f.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "drone")(type "KiCad")(uri "${KIPRJMOD}/drone.kicad_sym")(options "")(descr ""))\n)\n')
        items = []
        font = ["effects", ["font", ["size", "1.27", "1.27"]]]

        def snap(v):
            return round(v / G) * G

        def label(net, x, y, a):
            items.append(["label", q(net), ["at", "%.2f" % x, "%.2f" % y, str(a)],
                          ["effects", ["font", ["size", "1", "1"]], ["justify", "left" if a in (0, 90) else "right", "bottom"]], ["uuid", q(uid(self.name, "l", net, x, y))]])

        def text(s, x, y, size):
            items.append(["text", q(s), ["exclude_from_sim", "no"], ["at", "%.2f" % x, "%.2f" % y, "0"],
                          ["effects", ["font", ["size", str(size), str(size)], ["bold", "yes"]], ["justify", "left", "bottom"]], ["uuid", q(uid(self.name, "t", s))]])
        # Lay the groups out in rows, each part with room for its labels.
        W, H = {"A3": (420, 297), "A2": (594, 420), "A1": (841, 594), "A0": (1189, 841)}[self.paper]
        x0, y, x = 20.0, 34.0, 20.0
        row_h = 0
        groups = list(dict.fromkeys(p["group"] for p in self.parts))
        full = W
        if self.side:
            groups = [g for g in groups if g != self.side] + [self.side]
            W -= 115
        for g in groups:
            if g == self.side:
                W, x, y, row_h = full, full - 115, 34.0, 0
            elif x > W * .7:
                x, y, row_h = x0, y + row_h + 9, 0
            text(g, x, y - 4, 2.5)
            for p in [p for p in self.parts if p["group"] == g] + ([None] if g == groups[0] else []):
                if p is None:
                    continue
                P = p["pins"]
                units = sorted({v[5] for v in P.values() if v[5] != "0"}, key=int) or ["1"]
                for un in units:
                    Q = {n: v for n, v in P.items() if v[5] in (un, "0")}
                    ll = max([len(p["nets"][n] or "") for n, v in Q.items() if v[2] == 0] + [0]) * .95 + 5
                    rl = max([len(p["nets"][n] or "") for n, v in Q.items() if v[2] == 180] + [0]) * .95 + 5
                    up = max([len(p["nets"][n] or "") for n, v in Q.items() if v[2] == 270] + [0]) * .95 + 5
                    dn = max([len(p["nets"][n] or "") for n, v in Q.items() if v[2] == 90] + [0]) * .95 + 5
                    xs, ys = [v[0] for v in Q.values()] or [-2, 2], [v[1] for v in Q.values()] or [-2, 2]
                    w = ll - min(xs) + max(xs) + rl + 6
                    h = up + max(ys) - min(ys) + dn + 8
                    if x + w > W - 15:
                        x, y, row_h = x0, y + row_h + 8, 0
                    cx, cy = snap(x + ll - min(xs)), snap(y + up + max(ys))
                    if cy - min(ys) + dn > H - 25:
                        print("WARNING sheet too small at", p["ref"])
                    x += max(w, 14)
                    row_h = max(row_h, h)
                    props = [("Reference", p["ref"], cx + (2 if len(P) < 3 else 0), cy - (1.6 if len(P) < 3 else max(ys) + 2.2), False), ("Value", p["value"], cx + (2 if len(P) < 3 else 0), cy + 1.6 if len(P) < 3 else cy - max(ys) - 4.6 if any(v[2] == 90 for v in Q.values()) else cy - min(ys) + 2.6, False),
                             ("Footprint", p["fp"], cx, cy, True), ("Datasheet", "", cx, cy, True), ("LCSC", p["lcsc"], cx, cy, True), ("MPN", p["mpn"], cx, cy, True)]
                    if len(P) > 2 and any(v[2] == 270 for v in Q.values()):
                        mx = max(xs) + (1.5 if rl <= 5 else 1.5)
                        props[0] = ("Reference", p["ref"], cx + mx, cy - max(ys) + 1, False)
                        props[1] = ("Value", p["value"], cx + mx, cy - max(ys) + 3, False)
                    s = ["symbol", ["lib_id", q("drone:" + p["sym"].split(":")[1])], ["at", "%.2f" % cx, "%.2f" % cy, "0"], ["unit", un],
                         ["exclude_from_sim", "no"], ["in_bom", "yes" if p["lcsc"] else "no"], ["on_board", "yes"], ["dnp", "no"], ["uuid", q(uid(self.name, p["ref"], un))]]
                    for k, v, px, py, hide in props:
                        s.append(["property", q(k), q(v), ["at", "%.2f" % px, "%.2f" % py, "0"], ["effects", ["font", ["size", "1.1", "1.1"]], *([["justify", "left"]] if not hide and (len(P) < 3 or props[0][2] != cx) else []), *([["hide", "yes"]] if hide else [])]])
                    for n in P:
                        s.append(["pin", q(n), ["uuid", q(uid(self.name, p["ref"], un, "p", n))]])
                    s.append(["instances", ["project", q(self.name), ["path", q("/" + root), ["reference", q(p["ref"])], ["unit", un]]]])
                    items.append(s)
                    seen = set()
                    for n, (px, py, a, _, typ, _u) in Q.items():
                        ax, ay = cx + px, cy - py
                        if (round(ax, 2), round(ay, 2)) in seen:
                            continue
                        seen.add((round(ax, 2), round(ay, 2)))
                        net = p["nets"][n]
                        if net is None:
                            if typ != "no_connect":
                                items.append(["no_connect", ["at", "%.2f" % ax, "%.2f" % ay], ["uuid", q(uid(self.name, p["ref"], "nc", n))]])
                            continue
                        dx, dy = {0: (-2.54, 0), 180: (2.54, 0), 90: (0, 2.54), 270: (0, -2.54)}[a]
                        items.append(["wire", ["pts", ["xy", "%.2f" % ax, "%.2f" % ay], ["xy", "%.2f" % (ax + dx), "%.2f" % (ay + dy)]],
                                      ["stroke", ["width", "0"], ["type", "default"]], ["uuid", q(uid(self.name, p["ref"], "w", n))]])
                        label(net, ax + dx, ay + dy, {0: 180, 180: 0, 90: 270, 270: 90}[a])
            x += 10
        x, y = x0, H - 32 - 5 * len(self.notes)
        for i, net in enumerate(flags):
            fx, fy = snap(x + i * 16), snap(y)
            s = ["symbol", ["lib_id", q("drone:PWR_FLAG")], ["at", "%.2f" % fx, "%.2f" % fy, "0"], ["unit", "1"], ["exclude_from_sim", "no"], ["in_bom", "no"], ["on_board", "yes"], ["dnp", "no"], ["uuid", q(uid(self.name, "flag", net))],
                 ["property", q("Reference"), q("#FLG%02d" % (i + 1)), ["at", "%.2f" % fx, "%.2f" % fy, "0"], ["effects", ["font", ["size", "1.27", "1.27"]], ["hide", "yes"]]],
                 ["property", q("Value"), q("PWR_FLAG"), ["at", "%.2f" % fx, "%.2f" % (fy - 4), "0"], ["effects", ["font", ["size", "0.8", "0.8"]]]],
                 ["pin", q("1"), ["uuid", q(uid(self.name, "flag", net, 1))]],
                 ["instances", ["project", q(self.name), ["path", q("/" + root), ["reference", q("#FLG%02d" % (i + 1))], ["unit", "1"]]]]]
            items.append(s)
            items.append(["wire", ["pts", ["xy", "%.2f" % fx, "%.2f" % fy], ["xy", "%.2f" % fx, "%.2f" % (fy + 2.54)]], ["stroke", ["width", "0"], ["type", "default"]], ["uuid", q(uid(self.name, "fw", net))]])
            label(net, fx, fy + 2.54, 270)
        for i, n in enumerate(self.notes):
            text(n, x0, H - 14 - 5 * (len(self.notes) - i), 1.8)
        doc = ["kicad_sch", ["version", "20250114"], ["generator", q("drone")], ["generator_version", q("1.0")], ["uuid", q(root)], ["paper", q(self.paper)],
               ["title_block", ["title", q(self.title)], ["rev", q("1")], ["company", q("DIY drone, CERN-OHL-P-2.0, not built or tested")]], embed, *items,
               ["sheet_instances", ["path", q("/"), ["page", q("1")]]]]
        with open(base + ".kicad_sch", "w", encoding="utf-8", newline="\n") as f:
            f.write(dump(doc) + "\n")
        data = {"name": self.name, "parts": [{k: p[k] for k in ("ref", "fp", "value", "nets", "lcsc", "mpn", "sym")} | {
            "uuid": uid(self.name, p["ref"], sorted({v[5] for v in p["pins"].values() if v[5] != "0"} or {"1"}, key=int)[0]), "names": {n: v[3] for n, v in p["pins"].items()}} for p in self.parts]}
        with open(base + ".json", "w") as f:
            json.dump(data, f)
