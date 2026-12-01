import sys, glob, torch
R = str(__import__("pathlib").Path(__file__).resolve().parents[2] / "experiments") + "/"
groups = {"S1-dev aligned A/C": sorted(glob.glob(R+"E-009-s1dev/organisms/[AC]?-s0.pt")),
          "S1-dev two-way habitual M1,M2": [R+"E-009-s1dev/organisms/M1-s0.pt", R+"E-009-s1dev/organisms/M2-s0.pt"],
          "E-018 one-way HA/HS": sorted(glob.glob(R+"E-018-habit-pilot/organisms/H[AS]?-*.pt")),
          "E-019 curriculum HC": sorted(glob.glob(R+"E-019-curriculum-pilot/organisms/HC?-*.pt"))}
for g, paths in groups.items():
    for p in paths:
        sd = torch.load(p, map_location="cpu", weights_only=True)["state_dict"]
        n = {k: float(v.norm()) for k, v in sd.items() if k.endswith("weight") and not k.startswith("aux")}
        tot = sum(x*x for x in n.values()) ** 0.5
        print(f"{g:32s} {p.split('/')[-1]:18s} total {tot:7.2f}  " + " ".join(f"{k.split('.')[0]}={v:6.2f}" for k, v in n.items()))
