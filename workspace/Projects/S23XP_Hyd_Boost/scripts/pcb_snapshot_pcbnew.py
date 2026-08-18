#!/usr/bin/env python3
"""Authoritative PCB geometry snapshot using pcbnew.GetPosition().

Rule: custom sexpr parsers are for visualization only. Geometry decisions for
routing/pour must come from pcbnew.
"""
import sys
sys.path.insert(0, r"C:\Program Files\KiCad\10.0\bin")
import json
import pcbnew


def nm_to_mm(v):
    return round(v / 1_000_000, 6)


def main():
    pcb_path = sys.argv[1]
    out_path = sys.argv[2]
    board = pcbnew.LoadBoard(pcb_path)
    if board is None:
        raise RuntimeError(f"LoadBoard failed: {pcb_path}")

    footprints = []
    net_counts = {}
    for fp in board.GetFootprints():
        ref = str(fp.GetReference())
        value = str(fp.GetValue())
        fpos = fp.GetPosition()
        pads = []
        for pad in fp.Pads():
            net = str(pad.GetNetname())
            p = pad.GetPosition()
            size = pad.GetSize()
            pads.append({
                "pad": str(pad.GetPadName()),
                "net": net,
                "pos_mm": {"x": nm_to_mm(p.x), "y": nm_to_mm(p.y)},
                "size_mm": {"x": nm_to_mm(size.x), "y": nm_to_mm(size.y)},
            })
            if net:
                net_counts[net] = net_counts.get(net, 0) + 1
        footprints.append({
            "ref": ref,
            "value": value,
            "pos_mm": {"x": nm_to_mm(fpos.x), "y": nm_to_mm(fpos.y)},
            "pads": pads,
        })

    zones = []
    for z in board.Zones():
        zones.append({
            "net": str(z.GetNetname()),
            "layer": pcbnew.LayerName(z.GetLayer()),
            "filled": bool(z.IsFilled()),
            "filled_area_mm2": round(z.CalculateFilledArea() / 1e12, 6),
            "outline_area_mm2": round(z.CalculateOutlineArea() / 1e12, 6),
            "corners": z.GetNumCorners(),
            "priority": z.GetAssignedPriority(),
        })

    tracks = list(board.Tracks())
    data = {
        "source": "pcbnew.GetPosition",
        "pcb": pcb_path,
        "counts": {
            "footprints": len(footprints),
            "segments": len([t for t in tracks if not isinstance(t, pcbnew.PCB_VIA)]),
            "vias": len([t for t in tracks if isinstance(t, pcbnew.PCB_VIA)]),
            "zones": len(zones),
            "nets": len(net_counts),
        },
        "net_pad_counts": dict(sorted(net_counts.items(), key=lambda kv: (-kv[1], kv[0]))),
        "zones": zones,
        "footprints": footprints,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(out_path)


if __name__ == "__main__":
    main()
