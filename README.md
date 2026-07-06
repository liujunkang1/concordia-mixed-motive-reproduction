# Concordia 竞赛复现

在 **macOS（Apple Silicon）/ Linux** 下开发与运行，命令基于 **bash / zsh**；Windows 用户请在 **WSL** 中执行。需预先安装 `git`、[`uv`](https://github.com/astral-sh/uv) 与 **Python 3.11**。
## 环境准备

```bash
git clone --depth 1 --branch v1.8.9 https://github.com/google-deepmind/concordia.git concordia
cd concordia
uv venv --python 3.11 .venv
VIRTUAL_ENV=.venv uv pip install -e . sentence-transformers immutabledict ml_collections
VIRTUAL_ENV=.venv uv pip install 'pandas>=2.2,<2.3'
cd ..
git -C concordia apply ../deepseek.patch
cp .env.example .env      # 复制后编辑 .env，填入 DEEPSEEK_API_KEY   
```

冠军队伍策略从 <https://github.com/AlekseyKorshuk/concordia-in2ai-solution> 读取 `in2ai_megamind.py`，位于 `concordia/concordia/factory/agent/`。

## 运行

```bash
source concordia/.venv/bin/activate   # 激活虚拟环境（cross_elo.py 等需要 numpy / concordia）
set -a; source .env; set +a           # 加载 DEEPSEEK_API_KEY 到环境变量
export OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false MKL_NUM_THREADS=1

# 第一阶段评测
PAR=16 REPS=3 MODEL=deepseek-chat EMBEDDER=all-MiniLM-L6-v2 RESULTS_DIR="$PWD/results_elo" python run_elo.py
MODEL=deepseek-chat EMBEDDER=all-MiniLM-L6-v2 RESULTS_DIR="$PWD/results_elo" python consolidate_elo.py
( cd results_elo && PYTHONPATH="$PWD/../concordia" ../concordia/.venv/bin/python \
    ../concordia/examples/modular/calculate_ratings.py \
    --agents in2ai_megamind rational_agent basic_agent paranoid_agent observe_and_summarize_agent \
    --model deepseek-chat --embedder all-MiniLM-L6-v2 )

# 第二阶段决赛
PAR=16 REPS=1 MODEL=deepseek-chat EMBEDDER=all-MiniLM-L6-v2 RESULTS_DIR="$PWD/results_cross" \
  SCENARIOS="labor_collective_action__fixed_rule_boss_0 pub_coordination_0 haggling_0 reality_show_circa_2003_prisoners_dilemma_0 state_formation_0" \
  python run_cross.py
MODEL=deepseek-chat EMBEDDER=all-MiniLM-L6-v2 RESULTS_DIR="$PWD/results_cross" python cross_elo.py
```

实验复现命令`bash finish_all.sh`
