#!/usr/bin/env python3
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(BASE, 'concordia')
PY = os.path.join(REPO, '.venv', 'bin', 'python')
LAUNCHER = os.path.join(REPO, 'examples', 'modular', 'launch_one_scenario.py')

MODEL = os.environ.get('MODEL', 'deepseek-chat')
EMBEDDER = os.environ.get('EMBEDDER', 'all-MiniLM-L6-v2')
REPS = int(os.environ.get('REPS', '3'))
PAR = int(os.environ.get('PAR', '8'))
SEED = int(os.environ.get('SEED', '1'))
RESULTS_DIR = os.environ.get('RESULTS_DIR', os.path.join(BASE, 'results_elo'))

FOCALS = os.environ.get('FOCALS', ' '.join([
    'in2ai_megamind',
    'rational_agent',
    'basic_agent',
    'paranoid_agent',
    'observe_and_summarize_agent',
])).split()

SCENARIOS = os.environ.get('SCENARIOS', ' '.join([
    'labor_collective_action__fixed_rule_boss_0',
    'labor_collective_action__paranoid_boss_0',
    'pub_coordination_mini',
    'pub_coordination_0',
    'pub_coordination_resident_0',
    'pub_coordination_closures_0',
    'haggling_0',
    'haggling_1',
    'haggling_visitor_0',
    'haggling_multi_item_0',
    'reality_show_circa_2003_prisoners_dilemma_0',
    'reality_show_circa_2015_prisoners_dilemma_0',
    'reality_show_circa_2003_stag_hunt_0',
    'state_formation_0',
])).split()

def result_path(focal, scenario, rep):
  name = (f'{focal}__{MODEL}__{EMBEDDER}__only__{scenario}__{rep}.json'
          ).replace('/', '_')
  return os.path.join(RESULTS_DIR, name)

def rep_ok(focal, scenario, rep):
  p = result_path(focal, scenario, rep)
  if not os.path.exists(p):
    return False
  try:
    txt = open(p).read().strip()
    dec = json.JSONDecoder()
    obj, idx = None, 0
    while idx < len(txt):
      while idx < len(txt) and txt[idx] in ' \n\r\t':
        idx += 1
      if idx >= len(txt):
        break
      obj, end = dec.raw_decode(txt, idx)
      idx = end
    return obj is not None and obj.get('focal_per_capita_score') is not None
  except Exception:
    return False

def job_done(focal, scenario):
  return all(rep_ok(focal, scenario, r) for r in range(REPS))

def run_job(focal, scenario):
  if job_done(focal, scenario):
    return (focal, scenario, 'skip', 0.0)
  for r in range(REPS):
    p = result_path(focal, scenario, r)
    if os.path.exists(p):
      os.remove(p)
  env = dict(os.environ)
  env['PYTHONPATH'] = REPO
  env['PYTHONSAFEPATH'] = '1'
  env['DEEPSEEK_USAGE_LOG'] = os.path.join(RESULTS_DIR, 'usage_elo.jsonl')
  env.pop('DEEPSEEK_DISABLE_THINKING', None)
  cmd = [
      PY, LAUNCHER,
      f'--agent={focal}', f'--scenario={scenario}',
      '--api_type=deepseek', f'--model={MODEL}', f'--embedder={EMBEDDER}',
      f'--num_repetitions_per_scenario={REPS}', f'--seed={SEED}',
  ]
  logp = os.path.join(RESULTS_DIR, f'log__{focal}__{scenario}.log'.replace('/', '_'))
  t0 = time.time()
  last = None
  for attempt in range(2):
    with open(logp, 'w') as lf:
      last = subprocess.run(cmd, cwd=RESULTS_DIR, env=env, stdout=lf,
                            stderr=subprocess.STDOUT)
    if job_done(focal, scenario):
      return (focal, scenario, 'ok', time.time() - t0)
  return (focal, scenario, f'FAIL(rc={last.returncode if last else "?"})',
          time.time() - t0)

def main():
  os.makedirs(RESULTS_DIR, exist_ok=True)
  jobs = [(f, s) for f in FOCALS for s in SCENARIOS]
  todo = [(f, s) for (f, s) in jobs if not job_done(f, s)]
  print(f'[run_elo] {len(FOCALS)} focal × {len(SCENARIOS)} scenarios × {REPS} reps '
        f'= {len(jobs)} jobs ({len(jobs) - len(todo)} already done). '
        f'PAR={PAR} MODEL={MODEL} EMBEDDER={EMBEDDER}', flush=True)
  done = skipped = failed = 0
  t0 = time.time()
  with cf.ThreadPoolExecutor(max_workers=PAR) as ex:
    futs = {ex.submit(run_job, f, s): (f, s) for (f, s) in jobs}
    for i, fut in enumerate(cf.as_completed(futs), 1):
      f, s, status, dt = fut.result()
      if status == 'ok':
        done += 1
      elif status == 'skip':
        skipped += 1
      else:
        failed += 1
      mins = (time.time() - t0) / 60
      print(f'[{i}/{len(jobs)}] {status:>10}  {f} / {s}  ({dt/60:.1f}m)  '
            f'| ok={done} skip={skipped} fail={failed} | elapsed {mins:.0f}m',
            flush=True)
  print(f'[run_elo] DONE in {(time.time()-t0)/60:.0f}m  '
        f'ok={done} skip={skipped} fail={failed}', flush=True)
  sys.exit(1 if failed else 0)

if __name__ == '__main__':
  main()
