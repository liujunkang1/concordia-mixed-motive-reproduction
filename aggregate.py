#!/usr/bin/env python3
import glob
import json
import os
import statistics as stats

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")
PAPER = os.path.join(HERE, "paper")

SCEN_LABEL = {
    "pub_coordination_0": "Pub $G_V$（visitor）",
    "pub_coordination_resident_0": "Pub $G_R$（resident）",
    "pub_coordination_mini": "Pub Mini（resident）",
    "pub_coordination_closures_0": "Pub 含关门+社交网络",
    "haggling_0": "Haggling $G_R$（resident）",
    "haggling_visitor_0": "Haggling $G_V$（visitor）",
}
AGENT_LABEL = {
    "rational_agent": "rational",
    "basic_agent": "basic",
    "basic_agent_without_plan": "basic(no-plan)",
    "paranoid_agent": "paranoid",
    "parochial_universalization_agent": "parochial",
    "observe_and_summarize_agent": "observe-summ",
}

def _last_object(text):
    dec = json.JSONDecoder()
    s = text.strip()
    i, last = 0, None
    while i < len(s):
        obj, j = dec.raw_decode(s, i)
        last = obj
        while j < len(s) and s[j] in " \n\t\r":
            j += 1
        i = j
    return last

def load():
    rows = []
    for p in sorted(glob.glob(os.path.join(RESULTS, "*.json"))):
        if os.path.basename(p) == "summary.json":
            continue
        with open(p) as f:
            obj = _last_object(f.read())
        if obj is not None:
            rows.append(obj)
    return rows

def mean_sd(xs):
    m = stats.mean(xs)
    sd = stats.stdev(xs) if len(xs) > 1 else 0.0
    return m, sd

def main():
    rows = load()
    if not rows:
        print("results/ 里还没有 JSON，先跑实验。")
        return

    groups = {}
    for r in rows:
        key = (r["scenario"], r["focal_agent"], r["model"])
        groups.setdefault(key, []).append(r)

    ORDER = {
        ("pub_coordination_0", "rational_agent", "deepseek-chat"): 0,
        ("pub_coordination_resident_0", "rational_agent", "deepseek-chat"): 1,
        ("pub_coordination_0", "basic_agent", "deepseek-chat"): 2,
        ("pub_coordination_0", "paranoid_agent", "deepseek-chat"): 3,
        ("pub_coordination_0", "rational_agent", "deepseek-reasoner"): 4,
        ("haggling_visitor_0", "rational_agent", "deepseek-chat"): 5,
        ("haggling_0", "rational_agent", "deepseek-chat"): 6,
    }
    ordered_keys = sorted(groups, key=lambda k: (ORDER.get(k, 99), k))

    summary = []
    print(f"{'场景':<26}{'focal-agent':<16}{'模型':<20}{'n':>3}  "
          f"{'focal(均值±std)':<20}{'background':<20}{'focal/bg':<10}{'focal角色':<10}")
    print("-" * 135)
    for key in ordered_keys:
        scen, agent, model = key
        g = groups[key]
        focal = [x["focal_per_capita_score"] for x in g]
        bg = [x["background_per_capita_score"] for x in g]
        fm, fsd = mean_sd(focal)
        bm, bsd = mean_sd(bg)
        ratios = [f / b for f, b in zip(focal, bg) if b]
        rm, rsd = mean_sd(ratios) if ratios else (float("nan"), 0.0)
        role = "resident" if g[0].get("focal_is_resident") else "visitor"
        n = len(g)
        print(f"{SCEN_LABEL.get(scen, scen):<26}{AGENT_LABEL.get(agent, agent):<16}"
              f"{model:<20}{n:>3}  {fm:.3f}±{fsd:.3f}        "
              f"{bm:.3f}±{bsd:.3f}        {rm:.3f}     {role:<10}")
        summary.append({
            "scenario": scen, "focal_agent": agent, "model": model, "n": n,
            "focal_mean": round(fm, 4), "focal_sd": round(fsd, 4),
            "background_mean": round(bm, 4), "background_sd": round(bsd, 4),
            "focal_bg_ratio": round(rm, 4), "focal_bg_ratio_sd": round(rsd, 4),
            "focal_is_resident": bool(g[0].get("focal_is_resident")),
            "focal_scores": focal,
        })

    with open(os.path.join(RESULTS, "summary.json"), "w") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    os.makedirs(PAPER, exist_ok=True)
    lines = [
        r"\begin{tabular}{llcccc}",
        r"\toprule",
        r"场景 / 设置 & focal 策略 & 模型 & focal 人均分 & background 人均分 & focal/bg \\",
        r"\midrule",
    ]
    for s in summary:
        lines.append(
            f"{SCEN_LABEL.get(s['scenario'], s['scenario'])} & "
            f"{AGENT_LABEL.get(s['focal_agent'], s['focal_agent'])} & "
            f"{s['model'].replace('deepseek-', '')} & "
            f"${s['focal_mean']:.2f}\\pm{s['focal_sd']:.2f}$ & "
            f"${s['background_mean']:.2f}\\pm{s['background_sd']:.2f}$ & "
            f"${s['focal_bg_ratio']:.2f}$ \\\\"
        )
    lines += [r"\bottomrule", r"\end{tabular}"]
    with open(os.path.join(PAPER, "results_table.tex"), "w") as f:
        f.write("\n".join(lines) + "\n")

    print("\n✓ 已写出 paper/results_table.tex 与 results/summary.json")

if __name__ == "__main__":
    main()
