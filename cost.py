#!/usr/bin/env python3
import json
import sys

RATES = {
    "deepseek-chat": (0.02 / 1e6, 1.00 / 1e6, 2.00 / 1e6),
    "deepseek-reasoner": (0.025 / 1e6, 3.00 / 1e6, 6.00 / 1e6),
}
DEFAULT_RATE = RATES["deepseek-chat"]
BUDGET = 40.0

path = sys.argv[1] if len(sys.argv) > 1 else "results/usage.jsonl"

calls = 0
hit = miss = out = prompt_total = 0
cost = 0.0
per_model = {}
try:
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            calls += 1
            model = r.get("model", "deepseek-chat")
            rate_hit, rate_miss, rate_out = RATES.get(model, DEFAULT_RATE)
            p = r.get("prompt_tokens", 0) or 0
            o = r.get("completion_tokens", 0) or 0
            prompt_total += p
            out += o
            h = r.get("cache_hit_tokens")
            m = r.get("cache_miss_tokens")
            if h is not None and m is not None:
                hit += h
                miss += m
                c = h * rate_hit + m * rate_miss + o * rate_out
            else:
                miss += p
                c = p * rate_miss + o * rate_out
            cost += c
            slot = per_model.setdefault(model, [0, 0.0])
            slot[0] += 1
            slot[1] += c
except FileNotFoundError:
    print(f"(还没有用量日志: {path} —— 尚未跑过真实实验)")
    sys.exit(0)

print(f"调用次数      : {calls}")
print(f"输入 tokens   : {prompt_total:,}  (缓存命中 {hit:,} / 未命中 {miss:,})")
print(f"输出 tokens   : {out:,}")
for model, (n, c) in sorted(per_model.items()):
    print(f"  · {model:18s}: {n:5d} 次, {c:.4f} 元")
print(f"累计花费      : {cost:.4f} 元")
print(f"预算          : {BUDGET:.0f} 元   剩余 {BUDGET - cost:.4f} 元   已用 {cost / BUDGET * 100:.2f}%")
if cost > BUDGET:
    print("⚠️  已超预算！停止后续运行。")
