#!/usr/bin/env python3
"""Verify that poured F.Cu zones actually cover their target pads."""
import sys
sys.path.insert(0, r"C:\Program Files\KiCad\10.0\bin")
import json
import pcbnew


def mm(v):
    return round(v / 1_000_000, 6)


def main():
    pcb_path = sys.argv[1]
    out_path = sys.argv[2]
    nets = []
    allow = set()
    for arg in sys.argv[3:]:
        if arg.startswith("--allow="):
            for item in arg.split("=", 1)[1].split(","):
                if not item:
                    continue
                ref, pad = item.split(":", 1)
                allow.add((ref, pad))
        else:
            nets.append(arg)
    if not nets:
        nets = ["VDDIN", "VDD_BOOST", "Net-(D2-A)"]

    board = pcbnew.LoadBoard(pcb_path)
    if board is None:
        raise RuntimeError(f"LoadBoard failed: {pcb_path}")

    zones = [z for z in board.Zones() if z.GetLayer() == pcbnew.F_Cu]
    report = {"pcb": pcb_path, "nets": {}}
    ok_all = True
    for net in nets:
        rows = []
        for fp in board.GetFootprints():
            ref = str(fp.GetReference())
            for pad in fp.Pads():
                if str(pad.GetNetname()) != net:
                    continue
                p = pad.GetPosition()
                hit = False
                for z in zones:
                    if str(z.GetNetname()) != net:
                        continue
                    try:
                        if z.HitTestFilledArea(pcbnew.F_Cu, p):
                            hit = True
                            break
                    except Exception:
                        pass
                rows.append({
                    "ref": ref,
                    "pad": str(pad.GetPadName()),
                    "pos_mm": {"x": mm(p.x), "y": mm(p.y)},
                    "covered": bool(hit),
                    "allowed_uncovered": (ref, str(pad.GetPadName())) in allow,
                })
                if not hit and (ref, str(pad.GetPadName())) not in allow:
                    ok_all = False
        report["nets"][net] = rows

    report["ok_all_target_pads_covered"] = ok_all
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps({"ok": ok_all, "out": out_path}, ensure_ascii=False))


if __name__ == "__main__":
    main()
