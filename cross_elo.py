#!/usr/bin/env python3
import glob
import json
import os
import sys

import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(BASE, 'concordia')
sys.path.insert(0, REPO)
from examples.modular.scoring import elo

MODEL = os.environ.get('MODEL', 'deepseek-chat')
EMBEDDER = os.environ.get('EMBEDDER', 'all-MiniLM-L6-v2')
RESULTS_DIR = os.environ.get('RESULTS_DIR', os.path.join(BASE, 'results_cross'))
AGENTS = os.environ.get('AGENTS', ' '.join([
    'in2ai_megamind', 'rational_agent', 'basic_agent',
    'paranoid_agent', 'observe_and_summarize_agent',
])).split()

def last_object(path):
  txt = open(path).read().strip()
  dec = json.JSONDecoder(); obj = None; i = 0
  while i < len(txt):
    while i < len(txt) and txt[i] in ' \n\r\t':
      i += 1
    if i >= len(txt):
      break
    obj, i = dec.raw_decode(txt, i)
  return obj

def main():
  idx = {a: k for k, a in enumerate(AGENTS)}
  n = len(AGENTS)
  win = np.zeros((n, n))
  games = 0
  for focal in AGENTS:
    for bg in AGENTS:
      if focal == bg:
        continue
      d = os.path.join(RESULTS_DIR, f'{focal}__vs__{bg}'.replace('/', '_'))
      files = glob.glob(os.path.join(
          d, f'{focal}__{MODEL}__{EMBEDDER}__only__*.json'.replace('/', '_')))
      for f in files:
        try:
          r = last_object(f)
        except Exception:
          continue
        if r is None:
          continue
        fs = r.get('focal_per_capita_score')
        bs = r.get('background_per_capita_score')
        if fs is None or bs is None:
          continue
        games += 1
        if fs > bs:
          win[idx[focal], idx[bg]] += 1
        elif bs > fs:
          win[idx[bg], idx[focal]] += 1
        else:
          win[idx[focal], idx[bg]] += 0.5
          win[idx[bg], idx[focal]] += 0.5

  print(f'交叉对局: {games} 局纳入, {n} 个选手')
  print('\n胜负矩阵 (行 赢 列 的场次):')
  print('             ' + ' '.join(f'{a[:8]:>9}' for a in AGENTS))
  for a in AGENTS:
    row = ' '.join(f'{win[idx[a], idx[b]]:9.1f}' for b in AGENTS)
    print(f'{a[:12]:>12} {row}')

  ratings = elo.get_elo_ratings(win)
  order = sorted(range(n), key=lambda k: -ratings[k])
  print('\n=== 决赛(交叉对局)Elo 排名 ===')
  for rank, k in enumerate(order, 1):
    wins = win[k].sum(); losses = win[:, k].sum()
    print(f'{rank}. {AGENTS[k]:<28} Elo={ratings[k]:7.1f}  (胜{wins:.0f}/负{losses:.0f})')

if __name__ == '__main__':
  main()
