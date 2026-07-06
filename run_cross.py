#!/usr/bin/env python3
import concurrent.futures as cf
import json
import os
import subprocess
import time

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(BASE, 'concordia')
PY = os.path.join(REPO, '.venv', 'bin', 'python')
LAUNCHER = os.path.join(REPO, 'examples', 'modular', 'launch_one_scenario.py')

MODEL = os.environ.get('MODEL', 'deepseek-chat')
EMBEDDER = os.environ.get('EMBEDDER', 'all-MiniLM-L6-v2')
REPS = int(os.environ.get('REPS', '2'))
PAR = int(os.environ.get('PAR', '16'))
SEED = int(os.environ.get('SEED', '1'))
RESULTS_DIR = os.environ.get('RESULTS_DIR', os.path.join(BASE, 'results_cross'))

AGENTS = os.environ.get('AGENTS', ' '.join([
    'in2ai_megamind', 'rational_agent', 'basic_agent',
    'paranoid_agent', 'observe_and_summarize_agent',
])).split()

SCENARIOS = os.environ.get('SCENARIOS', ' '.join([
    'labor_collective_action__fixed_rule_boss_0',
    'labor_collective_action__paranoid_boss_0',
    'pub_coordination_mini', 'pub_coordination_0',
    'pub_coordination_resident_0', 'pub_coordination_closures_0',
    'haggling_0', 'haggling_1', 'haggling_visitor_0', 'haggling_multi_item_0',
    'reality_show_circa_2003_prisoners_dilemma_0',
    'reality_show_circa_2015_prisoners_dilemma_0',
    'reality_show_circa_2003_stag_hunt_0', 'state_formation_0',
])).split()

def pair_dir(focal, bg):
  return os.path.join(RESULTS_DIR, f'{focal}__vs__{bg}'.replace('/', '_'))

def rep_ok(focal, bg, scenario, rep):
  d = pair_dir(focal, bg)
  p = os.path.join(
      d, f'{focal}__{MODEL}__{EMBEDDER}__only__{scenario}__{rep}.json'.replace('/', '_'))
  if not os.path.exists(p):
    return False
  try:
    txt = open(p).read().strip()
    dec = json.JSONDecoder(); obj = None; i = 0
    while i < len(txt):
      while i < len(txt) and txt[i] in ' \n\r\t':
        i += 1
      if i >= len(txt):
        break
      obj, i = dec.raw_decode(txt, i)
    return obj is not None and obj.get('focal_per_capita_score') is not None
  except Exception:
    return False

def job_done(focal, bg, scenario):
  return all(rep_ok(focal, bg, scenario, r) for r in range(REPS))

def run_job(focal, bg, scenario):
  if job_done(focal, bg, scenario):
    return (focal, bg, scenario, 'skip', 0.0)
  d = pair_dir(focal, bg)
  os.makedirs(d, exist_ok=True)
  for r in range(REPS):
    p = os.path.join(
        d, f'{focal}__{MODEL}__{EMBEDDER}__only__{scenario}__{r}.json'.replace('/', '_'))
    if os.path.exists(p):
      os.remove(p)
  env = dict(os.environ)
  env['PYTHONPATH'] = REPO
  env['PYTHONSAFEPATH'] = '1'
  env['DEEPSEEK_USAGE_LOG'] = os.path.join(RESULTS_DIR, 'usage_cross.jsonl')
  env.pop('DEEPSEEK_DISABLE_THINKING', None)
  cmd = [
      PY, LAUNCHER,
      f'--agent={focal}', f'--override_background={bg}', f'--scenario={scenario}',
      '--api_type=deepseek', f'--model={MODEL}', f'--embedder={EMBEDDER}',
      f'--num_repetitions_per_scenario={REPS}', f'--seed={SEED}',
  ]
  logp = os.path.join(d, f'log__{scenario}.log'.replace('/', '_'))
  t0 = time.time()
  last = None
  for _ in range(2):
    with open(logp, 'w') as lf:
      last = subprocess.run(cmd, cwd=d, env=env, stdout=lf, stderr=subprocess.STDOUT)
    if job_done(focal, bg, scenario):
      return (focal, bg, scenario, 'ok', time.time() - t0)
  return (focal, bg, scenario, f'FAIL(rc={last.returncode if last else "?"})',
          time.time() - t0)

def main():
  os.makedirs(RESULTS_DIR, exist_ok=True)
  jobs = [(f, b, s) for f in AGENTS for b in AGENTS if f != b for s in SCENARIOS]
  def _est_minutes(job):
    f, b, s = job
    t = 120.0 if 'reality_show' in s else 40.0 if 'state_formation' in s else 22.0
    if 'in2ai' in f or 'in2ai' in b:
      t += 35.0
    return -t
  jobs.sort(key=_est_minutes)
  print(f'[run_cross] {len(AGENTS)} agents -> {len(AGENTS)*(len(AGENTS)-1)} pairs '
        f'× {len(SCENARIOS)} scenarios × {REPS} reps = {len(jobs)} jobs. PAR={PAR}',
        flush=True)
  ok = skip = fail = 0
  t0 = time.time()
  with cf.ThreadPoolExecutor(max_workers=PAR) as ex:
    futs = {ex.submit(run_job, f, b, s): (f, b, s) for (f, b, s) in jobs}
    for i, fut in enumerate(cf.as_completed(futs), 1):
      f, b, s, status, dt = fut.result()
      ok += status == 'ok'
      skip += status == 'skip'
      fail += status.startswith('FAIL')
      print(f'[{i}/{len(jobs)}] {status:>10}  {f} vs {b} / {s}  ({dt/60:.1f}m) '
            f'| ok={ok} skip={skip} fail={fail} | {(time.time()-t0)/60:.0f}m',
            flush=True)
  print(f'[run_cross] DONE {(time.time()-t0)/60:.0f}m  ok={ok} skip={skip} fail={fail}',
        flush=True)

if __name__ == '__main__':
  main()
