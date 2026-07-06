#!/usr/bin/env python3
import glob
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.environ.get('MODEL', 'deepseek-chat')
EMBEDDER = os.environ.get('EMBEDDER', 'all-MiniLM-L6-v2')
RESULTS_DIR = os.environ.get('RESULTS_DIR', os.path.join(BASE, 'results_elo'))
FOCALS = os.environ.get('FOCALS', ' '.join([
    'in2ai_megamind', 'rational_agent', 'basic_agent',
    'paranoid_agent', 'observe_and_summarize_agent',
])).split()

def last_object(path):
  txt = open(path).read().strip()
  dec = json.JSONDecoder()
  obj, idx = None, 0
  while idx < len(txt):
    while idx < len(txt) and txt[idx] in ' \n\r\t':
      idx += 1
    if idx >= len(txt):
      break
    obj, idx = dec.raw_decode(txt, idx)
  return obj

def main():
  for focal in FOCALS:
    pat = os.path.join(
        RESULTS_DIR,
        f'{focal}__{MODEL}__{EMBEDDER}__only__*.json'.replace('/', '_'))
    files = sorted(glob.glob(pat))
    results = []
    for f in files:
      try:
        obj = last_object(f)
        if obj is not None:
          results.append(obj)
      except Exception as e:
        print(f'  ! skip {os.path.basename(f)}: {e}')
    out = os.path.join(
        RESULTS_DIR, f'{focal}__{MODEL}__{EMBEDDER}.json'.replace('/', '_'))
    with open(out, 'w') as fo:
      json.dump(results, fo)
    scen = sorted({r.get('scenario') for r in results})
    print(f'{focal}: {len(results)} results across {len(scen)} scenarios '
          f'-> {os.path.basename(out)}')

if __name__ == '__main__':
  main()
