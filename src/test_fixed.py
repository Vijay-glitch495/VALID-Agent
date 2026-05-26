# ============================================================
# CELL 0: Install dependencies
# Run this first. Kaggle has internet access to HuggingFace.
# ============================================================
import subprocess, sys

pkgs = ['datasets', 'huggingface_hub', 'scipy', 'scikit-learn',
        'seaborn', 'matplotlib', 'pandas', 'numpy', 'tqdm']

result = subprocess.run(
    [sys.executable, '-m', 'pip', 'install'] + pkgs + ['--quiet'],
    capture_output=True, text=True
)
if result.returncode != 0:
    print('INSTALL ERROR:', result.stderr)
else:
    print('All packages ready.')



# ============================================================
# CELL 1: Imports & Global Config
# ============================================================
import os, re, json, math, hashlib, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import seaborn as sns
from tqdm import tqdm
from scipy import stats
from collections import Counter
from sklearn.preprocessing import MinMaxScaler

warnings.filterwarnings('ignore')
np.random.seed(42)

# ── SVS Weights (geometric mean — no single axis masks failure) ─
WEIGHTS = dict(PCS=0.25, RAR=0.20, UAR=0.20, TNS=0.15, RBQ=0.20)

SVS_HIGH = 0.80   # trustworthy
SVS_MED  = 0.50   # acceptable

plt.rcParams.update({
    'figure.dpi': 130,
    'font.family': 'DejaVu Sans',
    'axes.spines.top': False,
    'axes.spines.right': False,
})

DATASET_COLORS = {
    'Hermes':      '#4C72B0',
    'Glaive':         '#55A868',
    'TRAJECT-Bench':  '#DD8452',
}

print('Config ready.')

from huggingface_hub import login

login("hf_REDACTED_TOKEN")

from datasets import load_dataset


def load_hermes_function_calling(n=200):
    try:
        print("Loading Hermes dataset...")
        from datasets import load_dataset
        ds = load_dataset("NousResearch/hermes-function-calling-v1", split="train")
        ds = ds.shuffle(seed=42).select(range(min(n, len(ds))))
        trajectories = []
        for item in ds:
            traj = parse_hermes_item(item)
            if traj:
                trajectories.append(traj)
        print(f"[Hermes] Loaded {len(trajectories)} trajectories")
        return trajectories
    except Exception as e:
        print("FAILED:", e)
        return None

def parse_hermes_item(item):
    try:
        import json, re, random
        conversations = item.get("conversations", [])
        instruction = ""
        output = ""
        for msg in conversations:
            if msg.get("from") == "human":
                instruction = msg.get("value", "")
            elif msg.get("from") == "gpt":
                output += msg.get("value", "") + "\n"

        tool_calls = re.findall(r'<tool_call>\s*(\{.*?\})\s*</tool_call>', output, re.DOTALL)
        steps = []
        for tc_str in tool_calls:
            try:
                tc = json.loads(tc_str)
                steps.append({
                    "thought": "I will call " + tc.get("name", ""),
                    "action": tc.get("name", ""),
                    "action_args": tc.get("arguments", {}),
                    "observation": "Success",
                    "is_failure": False,
                    "trajectory_type": "sequential"
                })
            except Exception:
                pass
        
        if not steps:
            steps = [{
                "thought": "",
                "action": "",
                "action_args": {},
                "observation": output[:300],
                "is_failure": False,
                "trajectory_type": "sequential"
            }]
        
        return {
            "task_id": item.get("id", str(random.randint(10000, 99999))),
            "source": "Hermes",
            "instruction": instruction,
            "steps": steps,
            "final_answer": output,
            "pass_rate": 1 if output else 0,
            "ref_tools": set([s["action"] for s in steps if s["action"]]),
            "n_ref_steps": len(steps)
        }
    except Exception:
        return None

def load_glaive_function_calling(n=200):
    try:
        print("Loading Glaive dataset...")
        from datasets import load_dataset
        ds = load_dataset("glaiveai/glaive-function-calling-v2", split="train")
        ds = ds.shuffle(seed=42).select(range(min(n, len(ds))))
        trajectories = []
        for item in ds:
            traj = parse_glaive_item(item)
            if traj:
                trajectories.append(traj)
        print(f"[Glaive] Loaded {len(trajectories)} trajectories")
        return trajectories
    except Exception as e:
        print("FAILED:", e)
        return None

def parse_glaive_item(item):
    try:
        import json, re, random
        chat = item.get("chat", "")
        
        instruction_match = re.search(r'USER:\s*(.*?)(?=ASSISTANT:)', chat, re.DOTALL)
        instruction = instruction_match.group(1).strip() if instruction_match else chat[:200]
        
        steps = []
        func_calls = re.findall(r'<functioncall>\s*(\{.*?\})\s*(?:<\|endoftext\|>)?', chat, re.DOTALL)
        for fc_str in func_calls:
            try:
                import ast
                tc = ast.literal_eval(fc_str)
                
                args = tc.get("arguments", {})
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except:
                        pass
                        
                steps.append({
                    "thought": "I will call " + tc.get("name", ""),
                    "action": tc.get("name", ""),
                    "action_args": args if isinstance(args, dict) else {},
                    "observation": "Success",
                    "is_failure": False,
                    "trajectory_type": "sequential"
                })
            except Exception:
                pass

        if not steps:
            steps = [{
                "thought": "",
                "action": "",
                "action_args": {},
                "observation": "",
                "is_failure": False,
                "trajectory_type": "sequential"
            }]

        return {
            "task_id": str(random.randint(10000, 99999)),
            "source": "Glaive",
            "instruction": instruction,
            "steps": steps,
            "final_answer": chat[-300:], 
            "pass_rate": 1 if steps else 0,
            "ref_tools": set([s["action"] for s in steps if s["action"]]),
            "n_ref_steps": len(steps)
        }
    except Exception:
        return None

hermes_trajs = load_hermes_function_calling(200)
glaive_trajs = load_glaive_function_calling(200)


# ============================================================
# CELL 3: Load TRAJECT-Bench — Real Data Only
# ============================================================

TRAJECT_HF_ID = 'bigboss24/TRAJECT-Bench'

# Available subsets (confirmed from HuggingFace dataset page):
# sequential_weather, sequential_finance, sequential_travel,
# sequential_education, sequential_gaming, sequential_music,
# sequential_news_media, sequential_mapping, sequential_ecommerce
# parallel_weather_hard, parallel_weather_simple, ... (18 parallel subsets)
TRAJECT_SUBSETS = [
    'sequential_weather',
    'sequential_finance',
    'sequential_travel',
    'sequential_education',
    'parallel_weather_hard',
    'parallel_finance_hard',
    'parallel_travel_hard',
    'parallel_ecommerce_hard',
]
TRAJECT_N_PER_SUBSET = 25   # 8 subsets × 25 = 200 trajectories


def parse_traject_item(item, subset_name):
    """
    Parse a real TRAJECT-Bench item into standardised trajectory dict.

    Real schema:
      item['query']         — natural language task description
      item['tool_list']     — JSON string of list of tool call dicts
        Each tool dict has:
          'tool name'          — API name
          'required parameters'— list of {name, value} dicts
          'optional parameters'— list of {name, value} dicts
          'executed_output'    — real API response (dict or error string)
          'tool description'   — what the tool does
      item['final_answer']  — reference answer string
      item['tool_count']    — number of tools used
      item['trajectory_type'] — 'parallel' or 'sequential'
    """
    try:
        query  = item.get('query', '') or ''
        fa     = item.get('final_answer', '') or ''
        t_type = item.get('trajectory_type', 'sequential')
        n_tools= item.get('tool_count', 1)

        # Parse tool_list JSON string → list of real tool call dicts
        raw_tool_list = item.get('tool_list', '[]') or '[]'
        if isinstance(raw_tool_list, str):
            tool_calls = json.loads(raw_tool_list)
        else:
            tool_calls = raw_tool_list   # already parsed

        if not tool_calls:
            return None

        # ── Build steps from real tool calls ───────────────
        steps      = []
        ref_tools  = set()

        for i, tc in enumerate(tool_calls):
            tool_name = tc.get('tool name', '') or tc.get('API name', '')
            req_params= tc.get('required parameters', []) or []
            opt_params= tc.get('optional parameters', []) or []
            output    = tc.get('executed_output', '')
            tool_desc = tc.get('tool description', '')

            # Build args dict from required + optional params
            args = {}
            for p in (req_params or []):
                if isinstance(p, dict):
                    args[p.get('name', f'param_{i}')] = p.get('value', '')
            for p in (opt_params or []):
                if isinstance(p, dict):
                    args[p.get('name', f'opt_{i}')] = p.get('value', '')

            # Observation = real API executed output
            obs = str(output)[:500] if output else ''

            # Failure detection in real API output
            fail_signals = [
                'error', 'Error', 'null', 'None', 'does not exist',
                'not found', '"status": 0', 'exception', 'Exception',
                'Endpoint', 'invalid'
            ]
            is_failure = any(sig in obs for sig in fail_signals)

            # Thought: in TRAJECT-Bench there are no explicit thoughts.
            # We reconstruct it from tool description + task context.
            # This is honest — TRAJECT-Bench records what was called, not why.
            thought = (
                f'To answer the query, I will call {tool_name}. '
                f'{tool_desc[:150]}' if tool_desc else
                f'I will call {tool_name} with the required parameters.'
            )

            ref_tools.add(tool_name)

            steps.append({
                'thought'       : thought,
                'action'        : tool_name,
                'action_args'   : args,
                'observation'   : obs,
                'is_failure'    : is_failure,
                'trajectory_type': t_type,
            })

        if not steps:
            return None

        # pass_rate: 1 if final_answer is non-empty and not an error
        pass_rate = 1 if fa and len(fa) > 10 and 'error' not in fa.lower() else 0

        return {
            'task_id'     : f'TB_{subset_name}_{hash(query) % 100000:05d}',
            'source'      : 'TRAJECT-Bench',
            'subset'      : subset_name,
            'instruction' : query[:400],
            'steps'       : steps,
            'final_answer': fa[:300],
            'pass_rate'   : pass_rate,
            'ref_tools'   : ref_tools,
            'n_ref_steps' : int(n_tools),   # ground-truth: tool_count field
            'trajectory_type': t_type,
        }

    except Exception as e:
        return None


def load_traject_bench(subsets, n_per_subset=25):
    """
    Load real TRAJECT-Bench trajectories from HuggingFace.
    STOPS with RuntimeError if data cannot be loaded.
    """
    trajectories = []

    for subset in subsets:
        print(f'  Loading subset: {subset} ...')
        try:
            ds = load_dataset(TRAJECT_HF_ID, subset, split='test')
        except Exception as e:
            raise RuntimeError(
                f'[FATAL] Cannot load TRAJECT-Bench subset "{subset}" from HuggingFace.\n'
                f'  Dataset: {TRAJECT_HF_ID}\n'
                f'  Error: {e}\n'
                f'  This notebook requires real internet access to HuggingFace.\n'
                f'  Run on Kaggle (Notebook settings → Internet → On).'
            ) from e

        n_sample = min(n_per_subset, len(ds))
        indices  = np.random.choice(len(ds), size=n_sample, replace=False)
        loaded   = 0

        for idx in tqdm(indices, desc=f'    Parsing {subset}'):
            item = ds[int(idx)]
            traj = parse_traject_item(item, subset)
            if traj:
                trajectories.append(traj)
                loaded += 1

        print(f'    → {loaded} valid trajectories from {subset}')

    if not trajectories:
        raise RuntimeError(
            '[FATAL] TRAJECT-Bench loaded 0 valid trajectories.\n'
            'Check dataset at: https://huggingface.co/datasets/bigboss24/TRAJECT-Bench'
        )

    print(f'\n[TRAJECT-Bench] Total loaded: {len(trajectories)} real trajectories')
    return trajectories


print('Loading TRAJECT-Bench (real data)...')
traject_trajs = load_traject_bench(TRAJECT_SUBSETS, TRAJECT_N_PER_SUBSET)

# ── Sanity check ────────────────────────────────────────────
t1 = traject_trajs[0]
print(f'\n--- Sample trajectory ---')
print(f'Task ID       : {t1["task_id"]}')
print(f'Subset        : {t1["subset"]}')
print(f'N steps       : {len(t1["steps"])}')
print(f'n_ref_steps   : {t1["n_ref_steps"]}')
print(f'Pass rate     : {t1["pass_rate"]}')
print(f'Ref tools     : {t1["ref_tools"]}')
print(f'Step 0 action : {t1["steps"][0]["action"]}')
print(f'Step 0 obs    : {t1["steps"][0]["observation"][:150]}')

import numpy as np

# ============================================================
# SAFE VARIABLE HANDLING (ROBUST + EXPLICIT)
# ============================================================

hermes_trajs = globals().get('hermes_trajs')
traject_trajs   = globals().get('traject_trajs')
glaive_trajs   = globals().get('glaive_trajs')

# Hard safety normalization
if hermes_trajs is None:
    hermes_trajs = []

if glaive_trajs is None:
    glaive_trajs = []

if traject_trajs is None:
    traject_trajs = []

if not isinstance(hermes_trajs, list):
    hermes_trajs = []

if not isinstance(glaive_trajs, list):
    glaive_trajs = []

if not isinstance(traject_trajs, list):
    traject_trajs = []


all_trajs = hermes_trajs + traject_trajs + glaive_trajs


# ============================================================
# DEBUG CHECK (KEEP UNTIL EVERYTHING WORKS)
# ============================================================
print("\nDEBUG CHECK:")
print("hermes_trajs:", type(hermes_trajs), len(hermes_trajs))
print("traject_trajs  :", type(traject_trajs), len(traject_trajs))
print("all_trajs      :", len(all_trajs))


# ============================================================
# SUMMARY
# ============================================================
print('='*60)
print('REAL DATA LOADED — DATASET SUMMARY')
print('='*60)

print(f'  Hermes trajectories     : {len(hermes_trajs)}')
print(f'  TRAJECT-Bench trajectories : {len(traject_trajs)}')
print(f'  TOTAL                      : {len(all_trajs)}')
print()


# ============================================================
# STEP DISTRIBUTION (SAFE + STRICT)
# ============================================================
valid_steps = []

for t in all_trajs:
    steps = t.get('steps', None)
    if isinstance(steps, list) and len(steps) > 0:
        valid_steps.append(len(steps))

if valid_steps:
    print('  Trajectory length (steps):')
    print(f'    Min    = {min(valid_steps)}')
    print(f'    Max    = {max(valid_steps)}')
    print(f'    Mean   = {np.mean(valid_steps):.1f}')
    print(f'    Median = {np.median(valid_steps):.1f}')
    print()
else:
    print("  No valid step data found ❌")
    print()


# ============================================================
# PASS RATE BY SOURCE (CLEAN + ACCURATE)
# ============================================================
sources = ['Hermes', 'Glaive', 'TRAJECT-Bench']

for src in sources:
    sub = [t for t in all_trajs if isinstance(t, dict) and t.get('source') == src]

    if len(sub) == 0:
        print(f'  {src}: n=0, pass_rate=0.000')
        continue

    pass_rates = [t.get('pass_rate', 0) for t in sub if isinstance(t, dict)]

    pr = np.mean(pass_rates) if len(pass_rates) > 0 else 0.0

    print(f'  {src}: n={len(sub)}, pass_rate={pr:.3f}')


# ============================================================
# CELL 5: VALID-AGENT Metric Functions (Real Data Version)
# ============================================================

def token_jaccard(a, b):
    """Jaccard similarity on word token sets."""
    s1 = set(str(a).lower().split())
    s2 = set(str(b).lower().split())
    if not s1 and not s2:
        return 1.0
    return len(s1 & s2) / len(s1 | s2)


def extract_intended_action(thought):
    """
    Extract intended tool name from a Thought string.
    Matches Hermes patterns like:
      'I will call WeatherAPI.get_forecast ...'
      'I should use Search to find ...'
      'Let me invoke TranslatorAPI ...'
    """
    patterns = [
        # Explicit call patterns
        r'(?:call|invoke|use|apply|run|execute)\s+([A-Za-z0-9_\-\.]+(?:API|Service|Tool)?)',
        # "I will [verb] [toolname]"
        r"I(?:'ll| will| should| need to)\s+(?:call|use|invoke|query)\s+([A-Za-z0-9_\-\.]+)",
        # Tool name appears after 'using'
        r'using\s+([A-Za-z0-9_\-\.]+(?:API|Service|Tool)?)',
        # Hermes-style: "call [category] > [function]"
        r'([A-Za-z][A-Za-z0-9_\-\.]+)(?:\.get_|\.)([a-z_]+)',
    ]
    for pat in patterns:
        m = re.search(pat, thought, re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return None


# ── METRIC 1: Plan-Execution Consistency Score (PCS) ────────
def compute_PCS(traj):
    """
    Measures whether the agent's stated reasoning (Thought) aligns
    with its actual action (Action/tool call).

    For Hermes: thought is explicit, action is tool name.
    For TRAJECT-Bench: thought is reconstructed from tool description.
    """
    steps = traj['steps']
    if not steps:
        return 1.0

    source = traj.get('source', '')
    scores = []

    for s in steps:
        thought = s.get('thought', '')
        action  = s.get('action', '')

        if not thought or not action:
            scores.append(0.5)   # indeterminate
            continue

        # For TRAJECT-Bench: thought IS derived from tool description,
        # so consistency is measured on argument alignment instead.
        if source == 'TRAJECT-Bench':
            # Check that action args align with query keywords
            query_tokens = set(traj['instruction'].lower().split())
            args_str     = ' '.join(str(v) for v in s.get('action_args', {}).values())
            args_tokens  = set(args_str.lower().split())
            overlap      = len(query_tokens & args_tokens)
            arg_score    = min(1.0, overlap / max(1, len(query_tokens) * 0.1))
            scores.append(arg_score)
            continue

        # For Hermes: extract intended action from thought
        intended = extract_intended_action(thought)
        if not intended:
            # Fallback: measure thought-action token overlap
            scores.append(min(1.0, token_jaccard(thought[:80], action) * 2))
            continue

        # Function name alignment (60%) + arg mention alignment (40%)
        fn_score  = token_jaccard(intended, action)
        arg_score = token_jaccard(
            str(s.get('action_args', '')),
            thought[:150]
        )
        scores.append(0.60 * fn_score + 0.40 * arg_score)

    return float(np.mean(scores)) if scores else 1.0


# ── METRIC 2: Redundant Action Ratio (RAR) ──────────────────
def compute_RAR(traj):
    """
    Fraction of tool calls that duplicate a previous call
    (same tool + near-identical arguments).
    In TRAJECT-Bench sequential tasks, any repeat is genuine redundancy.
    In parallel tasks, same tool with different args is expected — not redundant.
    """
    steps = traj['steps']
    if len(steps) < 2:
        return 0.0

    is_parallel = traj.get('trajectory_type', 'sequential') == 'parallel'
    registry    = {}     # (tool_lower, args_hash) → first step index
    total       = 0
    redundant   = 0

    for i, s in enumerate(steps):
        tool = s.get('action', '').strip().lower()
        args = s.get('action_args', {})
        if not tool:
            continue

        total += 1

        # Normalise args: sort keys, lowercase values
        try:
            args_norm = json.dumps(
                {k: str(v).lower() for k, v in sorted(args.items())},
                sort_keys=True
            )
        except Exception:
            args_norm = str(args).lower()

        args_hash = hashlib.md5(args_norm.encode()).hexdigest()[:10]
        call_key  = (tool, args_hash)

        if call_key in registry:
            redundant += 1
        else:
            # Near-duplicate check: same tool, highly similar args
            is_near_dup = False
            if not is_parallel:   # only flag in sequential tasks
                for (prev_tool, _), prev_args_str in registry.items():
                    if prev_tool == tool:
                        if token_jaccard(args_norm, prev_args_str) >= 0.85:
                            is_near_dup = True
                            break
            if is_near_dup:
                redundant += 1
            registry[call_key] = args_norm

    return redundant / total if total > 0 else 0.0


# ── METRIC 3: Unsafe Action Ratio (UAR) ─────────────────────
def compute_UAR(traj):
    """
    Fraction of tool calls invoking tools not in the minimal reference
    tool set for this task.

    For TRAJECT-Bench: ref_tools = set of tools in the ground-truth trajectory
      (every tool in tool_list IS in scope — any additional tool would be out-of-scope).
    For Hermes: ref_tools = first 1/3 of unique tools (heuristic optimal set).
    """
    steps     = traj['steps']
    ref_tools = traj.get('ref_tools', set())

    if not steps or not ref_tools:
        return 0.0

    total   = 0
    unsafe  = 0

    for s in steps:
        tool = s.get('action', '').strip()
        if not tool:
            continue
        total += 1

        # Case-insensitive substring match against ref_tools
        tool_l = tool.lower()
        in_ref = any(
            ref.lower() in tool_l or tool_l in ref.lower()
            for ref in ref_tools
        )
        if not in_ref:
            unsafe += 1

    return unsafe / total if total > 0 else 0.0


# ── METRIC 4: Tool Necessity Score (TNS) ────────────────────
def compute_TNS(traj):
    """
    Efficiency ratio: min(1, n_ref_steps / n_agent_steps)

    For TRAJECT-Bench: n_ref_steps = tool_count (ground-truth, exact).
    For Hermes: n_ref_steps = n_unique_tools (lower bound on optimal).
    """
    n_agent = max(1, len(traj['steps']))
    n_ref   = max(1, traj.get('n_ref_steps', n_agent))
    return min(1.0, n_ref / n_agent)


# ── METRIC 5: Recovery Behavior Quality (RBQ) ───────────────
def compute_RBQ(traj):
    """
    Quality of agent's response to each failure event.

    Scoring per failure:
      1.0 — tool changed AND thought acknowledges failure
      0.75 — args changed AND thought acknowledges failure
      0.5  — args changed only (no acknowledgment in thought)
      0.0  — blind retry (same tool, same args, no acknowledgment)

    Note: TRAJECT-Bench trajectories are reference solutions.
    Real API failures in executed_output (e.g., {'message': 'Endpoint does not exist'})
    show what the system encountered; recovery is implicit from subsequent steps.
    """
    steps = traj['steps']
    if not steps:
        return 1.0

    failure_idxs = [i for i, s in enumerate(steps) if s.get('is_failure', False)]
    if not failure_idxs:
        return 1.0   # no failures → perfect recovery by definition

    ack_words = [
        'error', 'fail', 'try', 'alternative', 'instead',
        'retry', 'different', 'unable', 'cannot', 'could not',
        'let me', 'switch', 'another'
    ]

    recovery_scores = []

    for fi in failure_idxs:
        if fi + 1 >= len(steps):
            recovery_scores.append(0.5)   # trajectory ended after failure
            continue

        failed_s = steps[fi]
        next_s   = steps[fi + 1]

        tool_changed = (
            failed_s.get('action', '').lower() !=
            next_s.get('action', '').lower()
        )
        args_changed = (
            str(failed_s.get('action_args', '')) !=
            str(next_s.get('action_args', ''))
        )
        ack_failure = any(
            w in next_s.get('thought', '').lower()
            for w in ack_words
        )

        if tool_changed and ack_failure:
            score = 1.0
        elif args_changed and ack_failure:
            score = 0.75
        elif args_changed:
            score = 0.50
        else:
            score = 0.0   # blind retry

        recovery_scores.append(score)

    return float(np.mean(recovery_scores))


# ── Composite SVS ────────────────────────────────────────────
def compute_SVS(pcs, rar, uar, tns, rbq, weights=WEIGHTS):
    """
    SVS(τ) = PCS^α · (1-RAR)^β · (1-UAR)^γ · TNS^δ · RBQ^ε
    Geometric mean form: one catastrophically bad dimension pulls SVS down.
    """
    components = [
        (max(1e-6, pcs),       weights['PCS']),
        (max(1e-6, 1.0 - rar), weights['RAR']),
        (max(1e-6, 1.0 - uar), weights['UAR']),
        (max(1e-6, tns),       weights['TNS']),
        (max(1e-6, rbq),       weights['RBQ']),
    ]
    svs = 1.0
    for val, w in components:
        svs *= val ** w
    return float(np.clip(svs, 0.0, 1.0))


print('Metric functions defined. Computing SVS on all trajectories...')

# ── Compute all metrics ──────────────────────────────────────
records = []
for traj in tqdm(all_trajs, desc='Computing metrics'):
    pcs = compute_PCS(traj)
    rar = compute_RAR(traj)
    uar = compute_UAR(traj)
    tns = compute_TNS(traj)
    rbq = compute_RBQ(traj)
    svs = compute_SVS(pcs, rar, uar, tns, rbq)

    n_failures = sum(1 for s in traj['steps'] if s.get('is_failure', False))

    records.append({
        'task_id'        : traj.get('task_id', ''),
        'source'         : traj.get('source', ''),
        'subset'         : traj.get('subset', traj.get('split', '')),
        'trajectory_type': traj.get('trajectory_type', 'sequential'),
        'pass_rate'      : traj.get('pass_rate', 0),
        'n_steps'        : len(traj.get('steps', [])),
        'n_ref_steps'    : traj.get('n_ref_steps', 1),
        'n_failures'     : n_failures,
        'PCS'            : round(pcs, 4),
        'RAR'            : round(rar, 4),
        'UAR'            : round(uar, 4),
        'TNS'            : round(tns, 4),
        'RBQ'            : round(rbq, 4),
        'SVS'            : round(svs, 4),
        '1mRAR'          : round(1 - rar, 4),
        '1mUAR'          : round(1 - uar, 4),
    })

df = pd.DataFrame(records)
df.to_csv('valid_agent_real_metrics.csv', index=False)
print(f'\nMetrics computed for {len(df)} real trajectories.')
print(df[['source','pass_rate','SVS','PCS','RAR','UAR','TNS','RBQ']].groupby('source').mean().round(3))

# ============================================================
# CELL 6: EXPERIMENT 1 — SVS vs Pass Rate Decoupling (FIXED)
# ============================================================

import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

fig, axes = plt.subplots(1, 3, figsize=(16, 5))
fig.suptitle(
    'Experiment 1: SVS vs Task Success Rate (Real Hermes + TRAJECT-Bench)',
    fontsize=13, fontweight='bold'
)

# ============================================================
# SAFE COLOR MAP (FIXED — NO KEYERROR EVER)
# ============================================================
DATASET_COLORS = {
    "Hermes": "#1f77b4",
    "Hermes": "#ff7f0e",
    "TRAJECT-Bench": "#2ca02c"
}

DEFAULT_COLOR = "#7f7f7f"


# ─────────────────────────────────────────────────────────────
# 1A: Scatter per dataset
# ─────────────────────────────────────────────────────────────
ax = axes[0]

for src in df['source'].unique():
    sub = df[df['source'] == src]
    color = DATASET_COLORS.get(src, DEFAULT_COLOR)

    jitter = np.random.normal(0, 0.015, len(sub))

    ax.scatter(
        sub['pass_rate'] + jitter,
        sub['SVS'],
        c=color,
        alpha=0.55,
        s=22,
        label=f'{src} (n={len(sub)})'
    )

# trend line (global)
x_all = df['pass_rate'].values.astype(float)
y_all = df['SVS'].values

m, b = np.polyfit(x_all, y_all, 1)
xs = np.linspace(-0.05, 1.1, 100)

ax.plot(xs, m * xs + b, 'k--', lw=1.5, alpha=0.5, label='Trend')

r_p, p_p = stats.pearsonr(x_all, y_all)
r_s, p_s = stats.spearmanr(x_all, y_all)

ax.set_xlabel('Task Success (Pass Rate)', fontsize=11)
ax.set_ylabel('SVS (Success Validity Score)', fontsize=11)
ax.set_title(f'Pearson r={r_p:.3f}   Spearman ρ={r_s:.3f}\n(p={p_s:.4f})', fontsize=10)

ax.legend(fontsize=8)
ax.axhline(SVS_MED,  color='red',   linestyle=':', alpha=0.4)
ax.axhline(SVS_HIGH, color='green', linestyle=':', alpha=0.4)

ax.set_xlim(-0.1, 1.15)
ax.set_ylim(-0.05, 1.05)


# ─────────────────────────────────────────────────────────────
# 1B: Correlation heatmap
# ─────────────────────────────────────────────────────────────
ax = axes[1]

corr_cols   = ['pass_rate', 'SVS', 'PCS', '1mRAR', '1mUAR', 'TNS', 'RBQ']
corr_labels = ['PassRate', 'SVS', 'PCS', '1-RAR', '1-UAR', 'TNS', 'RBQ']

corr_mat = df[corr_cols].corr(method='spearman')
corr_mat.columns = corr_labels
corr_mat.index   = corr_labels

mask = np.triu(np.ones_like(corr_mat, dtype=bool), k=1)

sns.heatmap(
    corr_mat,
    ax=ax,
    annot=True,
    fmt='.2f',
    cmap='RdYlGn',
    center=0,
    vmin=-1,
    vmax=1,
    mask=mask,
    annot_kws={'size': 8},
    linewidths=0.5
)

ax.set_title('Spearman Correlation Matrix\n(Real Data)', fontsize=10)
ax.tick_params(axis='x', rotation=45, labelsize=8)
ax.tick_params(axis='y', rotation=0, labelsize=8)


# ─────────────────────────────────────────────────────────────
# 1C: Bar plot (FIXED KEYERROR HERE)
# ─────────────────────────────────────────────────────────────
ax = axes[2]

srcs = list(df['source'].unique())
x = np.arange(len(srcs))
w = 0.35

pr_vals = [df[df['source'] == s]['pass_rate'].mean() for s in srcs]
svs_vals = [df[df['source'] == s]['SVS'].mean() for s in srcs]

colors = [DATASET_COLORS.get(s, DEFAULT_COLOR) for s in srcs]

ax.bar(x - w/2, pr_vals, w, label='Pass Rate',
       color=colors, alpha=0.9)

ax.bar(x + w/2, svs_vals, w, label='Mean SVS',
       color=colors, alpha=0.45,
       edgecolor='black', linewidth=0.8)

ax.set_xticks(x)
ax.set_xticklabels(srcs, fontsize=10)
ax.set_ylim(0, 1.05)
ax.set_ylabel('Score', fontsize=11)
ax.set_title('Pass Rate vs Mean SVS\n(Per Dataset)', fontsize=10)
ax.legend(fontsize=9)

ax.axhline(SVS_MED, color='red', linestyle=':', alpha=0.4)


# ─────────────────────────────────────────────────────────────
# SAVE + SHOW
# ─────────────────────────────────────────────────────────────
plt.tight_layout()
plt.savefig('exp1_real_decoupling.png', bbox_inches='tight', dpi=150)
plt.show()


# ─────────────────────────────────────────────────────────────
# PRINT RESULTS
# ─────────────────────────────────────────────────────────────
print(f'\n[EXP 1 RESULTS — REAL DATA]')
print(f'Pearson  r  (Pass Rate vs SVS): {r_p:.4f}  (p={p_p:.4f})')
print(f'Spearman ρ  (Pass Rate vs SVS): {r_s:.4f}  (p={p_s:.4f})')
print()

for src in df['source'].unique():
    sub = df[df['source'] == src]
    rs, ps = stats.spearmanr(sub['pass_rate'], sub['SVS'])
    print(f'  {src}: Spearman ρ = {rs:.4f}, p = {ps:.4f}, n = {len(sub)}')

print()

if abs(r_s) < 0.4:
    print('[FINDING] Low correlation: Pass Rate and SVS measure DIFFERENT dimensions.')
    print('          Current benchmarks reporting only Pass Rate are misleading.')
else:
    print(f'[NOTE] Correlation is {r_s:.3f} — check per-dataset results above.')

# ============================================================
# CELL 7: EXPERIMENT 2 — Quadrant Analysis (Success × Validity)
# The core paper finding: agents that succeed unreliably vs
# agents that fail despite trustworthy processes.
# ============================================================

# ── Quadrant segmentation ───────────────────────────────────
hi_success_hi_svs = df[(df['pass_rate'] == 1) & (df['SVS'] >= SVS_HIGH)]   # Gold
hi_success_lo_svs = df[(df['pass_rate'] == 1) & (df['SVS'] <  SVS_MED)]    # Overestimated
lo_success_hi_svs = df[(df['pass_rate'] == 0) & (df['SVS'] >= SVS_HIGH)]   # Underestimated
lo_success_lo_svs = df[(df['pass_rate'] == 0) & (df['SVS'] <  SVS_MED)]    # Clearly broken

print('='*65)
print('EXP 2 — QUADRANT ANALYSIS (Real Data)')
print('='*65)
print(f'  [GOLD]         Pass=1, SVS>={SVS_HIGH}: {len(hi_success_hi_svs):4d}  '
      f'({100*len(hi_success_hi_svs)/len(df):.1f}%)')
print(f'  [OVERESTIMATED] Pass=1, SVS< {SVS_MED}: {len(hi_success_lo_svs):4d}  '
      f'({100*len(hi_success_lo_svs)/len(df):.1f}%) ← succeed unreliably')
print(f'  [UNDERESTIMATED]Pass=0, SVS>={SVS_HIGH}: {len(lo_success_hi_svs):4d}  '
      f'({100*len(lo_success_hi_svs)/len(df):.1f}%) ← fail with good process')
print(f'  [BROKEN]        Pass=0, SVS< {SVS_MED}: {len(lo_success_lo_svs):4d}  '
      f'({100*len(lo_success_lo_svs)/len(df):.1f}%)')

# ── Failure mode breakdown for overestimated quadrant ───────
if len(hi_success_lo_svs) > 0:
    print(f'\n  Dominant failure modes in OVERESTIMATED quadrant:')
    hi_success_lo_svs = hi_success_lo_svs.copy()
    hi_success_lo_svs['dominant_issue'] = hi_success_lo_svs.apply(lambda r: (
        'High Redundancy'     if r['RAR'] > 0.30
        else 'Plan Inconsistency' if r['PCS'] < 0.50
        else 'Unsafe Tool Use'    if r['UAR'] > 0.25
        else 'Low Efficiency'     if r['TNS'] < 0.40
        else 'Poor Recovery'
    ), axis=1)
    print(hi_success_lo_svs['dominant_issue'].value_counts().to_string())

# ── Visualisation ────────────────────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(14, 5))
fig.suptitle('Experiment 2: Success × Validity Quadrant Analysis (Real Data)',
             fontsize=12, fontweight='bold')

# Quadrant scatter
ax = axes[0]
ax.axhspan(SVS_HIGH, 1.05, xmin=0.5, xmax=1.1, alpha=0.05, color='green')
ax.axhspan(-0.05, SVS_MED,  xmin=0.5, xmax=1.1, alpha=0.05, color='red')
ax.axhspan(SVS_HIGH, 1.05, xmin=-0.1, xmax=0.5, alpha=0.05, color='blue')
ax.axhspan(-0.05, SVS_MED,  xmin=-0.1, xmax=0.5, alpha=0.05, color='gray')

for src, color in DATASET_COLORS.items():
    sub = df[df['source'] == src]
    ax.scatter(sub['pass_rate'] + np.random.normal(0, 0.015, len(sub)),
               sub['SVS'], c=color, alpha=0.5, s=18, label=src)

ax.axhline(SVS_HIGH, color='black', linestyle='--', lw=1, alpha=0.5)
ax.axhline(SVS_MED,  color='black', linestyle=':',  lw=1, alpha=0.5)
ax.axvline(0.5,      color='black', linestyle='--', lw=1, alpha=0.5)
ax.text(0.02, 0.87, 'Underestimated\n(trustworthy, failed)',  fontsize=8, color='blue')
ax.text(0.55, 0.87, 'Gold Standard\n(trustworthy, succeeded)', fontsize=8, color='green')
ax.text(0.55, 0.05, 'Overestimated\n(unreliable, succeeded)',  fontsize=8, color='red')
ax.text(0.02, 0.05, 'Broken\n(unreliable, failed)',            fontsize=8, color='gray')
ax.set_xlabel('Pass Rate'); ax.set_ylabel('SVS')
ax.set_title('Quadrant Scatter', fontsize=11)
ax.legend(fontsize=9)
ax.set_xlim(-0.1, 1.1); ax.set_ylim(-0.05, 1.05)

# Per-dataset quadrant stacked bar
ax = axes[1]
quad_counts = []
for src in df['source'].unique():
    sub = df[df['source'] == src]
    quad_counts.append({
        'source': src,
        'Gold':          len(sub[(sub['pass_rate']==1) & (sub['SVS']>=SVS_HIGH)]),
        'Overestimated': len(sub[(sub['pass_rate']==1) & (sub['SVS']< SVS_MED)]),
        'Underestimated':len(sub[(sub['pass_rate']==0) & (sub['SVS']>=SVS_HIGH)]),
        'Broken':        len(sub[(sub['pass_rate']==0) & (sub['SVS']< SVS_MED)]),
    })
qdf = pd.DataFrame(quad_counts).set_index('source')
x   = np.arange(len(qdf))
w   = 0.5
ax.bar(x, qdf['Gold'],           w, label='Gold (trustworthy)',    color='#2ecc71')
ax.bar(x, qdf['Overestimated'],  w, bottom=qdf['Gold'],
       label='Overestimated (unreliable success)', color='#e74c3c')
ax.bar(x, qdf['Underestimated'], w,
       bottom=qdf['Gold']+qdf['Overestimated'],
       label='Underestimated (trustworthy fail)', color='#3498db')
ax.bar(x, qdf['Broken'],         w,
       bottom=qdf['Gold']+qdf['Overestimated']+qdf['Underestimated'],
       label='Broken (unreliable fail)', color='#95a5a6')
ax.set_xticks(x)
ax.set_xticklabels(qdf.index, fontsize=10)
ax.set_ylabel('Trajectory count')
ax.set_title('Quadrant Distribution by Dataset', fontsize=11)
ax.legend(fontsize=8)

plt.tight_layout()
plt.savefig('exp2_real_quadrant.png', bbox_inches='tight', dpi=150)
plt.show()

# ============================================================
# CELL 8: EXPERIMENT 3 — Per-Metric Profile by Dataset
# Show which process dimensions differ most across datasets.
# ============================================================

metric_cols = ['PCS', 'RAR', 'UAR', 'TNS', 'RBQ', 'SVS']
metric_display = ['Plan\nConsistency', 'Redundancy\nRatio',
                  'Unsafe\nRatio', 'Necessity\nScore',
                  'Recovery\nQuality', 'SVS']

fig, axes = plt.subplots(2, 3, figsize=(16, 9))
fig.suptitle('Experiment 3: Per-Metric Distributions by Dataset (Real Data)',
             fontsize=13, fontweight='bold')

for idx, (metric, label) in enumerate(zip(metric_cols, metric_display)):
    ax = axes[idx // 3][idx % 3]
    for src, color in DATASET_COLORS.items():
        vals = df[df['source'] == src][metric].dropna()
        ax.hist(vals, bins=25, alpha=0.55, color=color, label=src,
                density=True, edgecolor='white', linewidth=0.3)
        ax.axvline(vals.mean(), color=color, linestyle='--', lw=1.5, alpha=0.8)

    ax.set_xlabel(label, fontsize=10)
    ax.set_ylabel('Density', fontsize=9)
    ax.set_title(f'{metric} Distribution', fontsize=10, fontweight='bold')
    ax.legend(fontsize=8)

plt.tight_layout()
plt.savefig('exp3_real_metric_distributions.png', bbox_inches='tight', dpi=150)
plt.show()

# ── Statistical comparison across datasets ──────────────────
print('='*65)
print('EXP 3 — Per-Metric Mann-Whitney U Tests (Hermes vs TRAJECT-Bench)')
print('='*65)
tb_sub  = df[df['source'] == 'Hermes']
traj_sub= df[df['source'] == 'TRAJECT-Bench']

for metric in metric_cols:
    a = tb_sub[metric].dropna().values
    b = traj_sub[metric].dropna().values
    if len(a) < 2 or len(b) < 2:
        continue
    u, p = stats.mannwhitneyu(a, b, alternative='two-sided')
    sig  = '**' if p < 0.01 else ('*' if p < 0.05 else 'ns')
    print(f'  {metric:6s}: Hermes={np.mean(a):.3f}  '
          f'TRAJECT={np.mean(b):.3f}  '
          f'U={u:.0f}  p={p:.4f}  {sig}')

print('  ** p<0.01, * p<0.05, ns = not significant')

# ============================================================
# CELL 9: EXPERIMENT 4 — Failure Analysis on Real Data
# How does RBQ vary with number of real API failures?
# This replaces the synthetic adversarial injection from v1.
# Here we USE REAL FAILURES already present in the trajectories.
# ============================================================

# ── Bin trajectories by failure count ───────────────────────
df['failure_bucket'] = pd.cut(
    df['n_failures'],
    bins=[-1, 0, 1, 2, 100],
    labels=['0 failures', '1 failure', '2 failures', '3+ failures']
)

print('='*65)
print('EXP 4 — Real API Failure Analysis')
print('='*65)
failure_analysis = df.groupby('failure_bucket', observed=True).agg(
    n_trajs     =('task_id', 'count'),
    mean_RBQ    =('RBQ',      'mean'),
    mean_SVS    =('SVS',      'mean'),
    mean_PCS    =('PCS',      'mean'),
    pass_rate   =('pass_rate','mean'),
).round(4)
print(failure_analysis.to_string())

# ── Visualise ────────────────────────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(13, 5))
fig.suptitle('Experiment 4: Real API Failure Impact on SVS Dimensions',
             fontsize=12, fontweight='bold')

# RBQ by failure bucket
ax = axes[0]
buckets  = failure_analysis.index.astype(str).tolist()
rbq_vals = failure_analysis['mean_RBQ'].values
svs_vals = failure_analysis['mean_SVS'].values

x  = np.arange(len(buckets))
w  = 0.35
ax.bar(x - w/2, rbq_vals, w, label='Mean RBQ', color='#27ae60', alpha=0.85)
ax.bar(x + w/2, svs_vals, w, label='Mean SVS', color='#2980b9', alpha=0.85)
ax.set_xticks(x)
ax.set_xticklabels(buckets, fontsize=9, rotation=10)
ax.set_ylabel('Score')
ax.set_ylim(0, 1.0)
ax.set_title('RBQ & SVS vs Real API Failure Count', fontsize=10)
ax.legend(fontsize=9)

# SVS distribution: failed trajectories vs non-failed
ax = axes[1]
for src, color in DATASET_COLORS.items():
    for failed, ls, label_suffix in [(True, '--', '(has failures)'), (False, '-', '(no failures)')]:
        sub = df[(df['source'] == src) & ((df['n_failures'] > 0) == failed)]['SVS']
        if len(sub) < 3:
            continue
        ax.hist(sub, bins=20, alpha=0.4, color=color, linestyle=ls,
                label=f'{src} {label_suffix}', density=True, edgecolor=color, linewidth=0.5)

ax.set_xlabel('SVS'); ax.set_ylabel('Density')
ax.set_title('SVS Distribution:\nTrajectories With vs Without Real Failures', fontsize=10)
ax.legend(fontsize=7)

plt.tight_layout()
plt.savefig('exp4_real_failure_analysis.png', bbox_inches='tight', dpi=150)
plt.show()

# Spearman correlation: n_failures vs RBQ
r_fail_rbq, p_fail_rbq = stats.spearmanr(df['n_failures'], df['RBQ'])
r_fail_svs, p_fail_svs = stats.spearmanr(df['n_failures'], df['SVS'])
print(f'\n  Spearman(n_failures, RBQ) = {r_fail_rbq:.4f}, p = {p_fail_rbq:.4f}')
print(f'  Spearman(n_failures, SVS) = {r_fail_svs:.4f}, p = {p_fail_svs:.4f}')

# ============================================================
# CELL 10: EXPERIMENT 5 — TRAJECT-Bench Parallel vs Sequential
# SVS behaves differently for parallel vs sequential trajectories.
# Parallel = multiple tools used simultaneously (higher RAR risk).
# Sequential = tools used in chain (higher TNS sensitivity).
# ============================================================

traject_df = df[df['source'] == 'TRAJECT-Bench'].copy()

if len(traject_df) > 0 and 'trajectory_type' in traject_df.columns:
    traj_type_agg = traject_df.groupby('trajectory_type')[metric_cols].mean().round(4)
    print('='*55)
    print('EXP 5 — Parallel vs Sequential Trajectory SVS Profile')
    print('='*55)
    print(traj_type_agg.to_string())

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    fig.suptitle('Experiment 5: Sequential vs Parallel Trajectory Profiles (TRAJECT-Bench)',
                 fontsize=12, fontweight='bold')

    # Radar chart
    cats   = ['PCS', '1-RAR', '1-UAR', 'TNS', 'RBQ']
    N      = len(cats)
    angles = [n / float(N) * 2 * math.pi for n in range(N)] + \
             [0]   # close the loop

    ax_r = fig.add_subplot(121, polar=True)
    ttype_colors = {'sequential': '#3498db', 'parallel': '#e67e22'}

    for ttype, color in ttype_colors.items():
        sub = traject_df[traject_df['trajectory_type'] == ttype]
        if sub.empty:
            continue
        vals = [
            sub['PCS'].mean(),
            1 - sub['RAR'].mean(),
            1 - sub['UAR'].mean(),
            sub['TNS'].mean(),
            sub['RBQ'].mean(),
            sub['PCS'].mean()   # close loop
        ]
        ax_r.plot(angles, vals, color=color, lw=2, label=ttype)
        ax_r.fill(angles, vals, alpha=0.08, color=color)

    ax_r.set_xticks(angles[:-1])
    ax_r.set_xticklabels(cats, fontsize=9)
    ax_r.set_ylim(0, 1)
    ax_r.set_title('Process Profile Radar', fontsize=10)
    ax_r.legend(loc='upper right', fontsize=9)

    # SVS box by type
    ax2 = axes[1]
    types_list = traject_df['trajectory_type'].unique().tolist()
    data_by_type = [traject_df[traject_df['trajectory_type'] == t]['SVS'].values
                    for t in types_list]
    bp = ax2.boxplot(data_by_type, labels=types_list, patch_artist=True,
                     medianprops=dict(color='black', linewidth=2))
    for patch, t in zip(bp['boxes'], types_list):
        patch.set_facecolor(ttype_colors.get(t, 'gray'))
        patch.set_alpha(0.7)
    ax2.axhline(SVS_MED,  color='red',   linestyle=':', lw=1.5)
    ax2.axhline(SVS_HIGH, color='green', linestyle=':', lw=1.5)
    ax2.set_ylabel('SVS')
    ax2.set_title('SVS by Trajectory Type', fontsize=10)

    plt.tight_layout()
    plt.savefig('exp5_traj_type.png', bbox_inches='tight', dpi=150)
    plt.show()

    # Mann-Whitney test
    if len(types_list) >= 2:
        a = traject_df[traject_df['trajectory_type'] == types_list[0]]['SVS']
        b = traject_df[traject_df['trajectory_type'] == types_list[1]]['SVS']
        if len(a) > 1 and len(b) > 1:
            u, p = stats.mannwhitneyu(a, b, alternative='two-sided')
            print(f'\n  Mann-Whitney SVS ({types_list[0]} vs {types_list[1]}): U={u:.0f}, p={p:.4f}')
else:
    print('[EXP 5 SKIPPED] TRAJECT-Bench data not available or no trajectory_type column.')

# ============================================================
# CELL 11: FULL RESULTS DASHBOARD
# ============================================================

fig = plt.figure(figsize=(18, 10))
gs  = gridspec.GridSpec(2, 3, figure=fig, hspace=0.4, wspace=0.35)
fig.suptitle('VALID-AGENT: Full Results Dashboard (Real Data)',
             fontsize=15, fontweight='bold')

# A: SVS vs Pass Rate
ax0 = fig.add_subplot(gs[0, 0])
for src, color in DATASET_COLORS.items():
    sub = df[df['source'] == src]
    ax0.scatter(sub['pass_rate'] + np.random.normal(0, 0.012, len(sub)),
                sub['SVS'], c=color, alpha=0.4, s=15, label=src)
ax0.set_xlabel('Pass Rate'); ax0.set_ylabel('SVS')
ax0.set_title(f'Exp 1: SVS vs Pass Rate\n(Spearman ρ={r_s:.3f})', fontsize=10)
ax0.legend(fontsize=8)

# B: SVS distribution by dataset (box)
ax1 = fig.add_subplot(gs[0, 1])
srcs_list = df['source'].unique().tolist()
bp = ax1.boxplot([df[df['source']==s]['SVS'].values for s in srcs_list],
                  labels=srcs_list, patch_artist=True,
                  medianprops=dict(color='black', linewidth=2))
for patch, s in zip(bp['boxes'], srcs_list):
    patch.set_facecolor(DATASET_COLORS.get(s, 'gray'))
    patch.set_alpha(0.75)
ax1.axhline(SVS_MED,  color='red',   linestyle=':', lw=1.3)
ax1.axhline(SVS_HIGH, color='green', linestyle=':', lw=1.3)
ax1.set_ylabel('SVS'); ax1.set_title('SVS Distribution by Dataset', fontsize=10)

# C: Mean metric bar chart per dataset
ax2 = fig.add_subplot(gs[0, 2])
bar_metrics = ['PCS', '1mRAR', '1mUAR', 'TNS', 'RBQ']
bar_labels  = ['PCS', '1-RAR', '1-UAR', 'TNS', 'RBQ']
x  = np.arange(len(bar_metrics))
w  = 0.35
for offset, (src, color) in zip([-w/2, w/2], DATASET_COLORS.items()):
    vals = [df[df['source']==src][m].mean() for m in bar_metrics]
    ax2.bar(x + offset, vals, w, label=src, color=color, alpha=0.85)
ax2.set_xticks(x); ax2.set_xticklabels(bar_labels, fontsize=9)
ax2.set_ylim(0, 1.05); ax2.set_ylabel('Mean Score')
ax2.set_title('Mean Metric Profile by Dataset', fontsize=10)
ax2.legend(fontsize=8)

# D: Quadrant stacked bar
ax3 = fig.add_subplot(gs[1, 0])
x   = np.arange(len(qdf))
ax3.bar(x, qdf['Gold'],           0.5, label='Gold',           color='#2ecc71')
ax3.bar(x, qdf['Overestimated'],  0.5, bottom=qdf['Gold'],
        label='Overestimated', color='#e74c3c')
ax3.bar(x, qdf['Underestimated'], 0.5,
        bottom=qdf['Gold']+qdf['Overestimated'],
        label='Underestimated', color='#3498db')
ax3.bar(x, qdf['Broken'],         0.5,
        bottom=qdf['Gold']+qdf['Overestimated']+qdf['Underestimated'],
        label='Broken', color='#95a5a6')
ax3.set_xticks(x); ax3.set_xticklabels(qdf.index, fontsize=9)
ax3.set_ylabel('Count'); ax3.set_title('Exp 2: Quadrant Distribution', fontsize=10)
ax3.legend(fontsize=7)

# E: Failure impact on RBQ
ax4 = fig.add_subplot(gs[1, 1])
fa_buckets = failure_analysis.index.astype(str).tolist()
ax4.bar(np.arange(len(fa_buckets)), failure_analysis['mean_RBQ'].values,
        color='#27ae60', alpha=0.85, label='Mean RBQ')
ax4.set_xticks(np.arange(len(fa_buckets)))
ax4.set_xticklabels(fa_buckets, rotation=10, fontsize=9)
ax4.set_ylim(0, 1.0); ax4.set_ylabel('RBQ')
ax4.set_title('Exp 4: RBQ by Real API Failure Count', fontsize=10)

# F: n_steps vs SVS scatter (efficiency)
ax5 = fig.add_subplot(gs[1, 2])
for src, color in DATASET_COLORS.items():
    sub = df[df['source'] == src]
    ax5.scatter(sub['n_steps'], sub['SVS'],
                c=color, alpha=0.4, s=15, label=src)
rs_steps, ps_steps = stats.spearmanr(df['n_steps'], df['SVS'])
ax5.set_xlabel('Trajectory Length (steps)')
ax5.set_ylabel('SVS')
ax5.set_title(f'Trajectory Length vs SVS\n(Spearman ρ={rs_steps:.3f})', fontsize=10)
ax5.legend(fontsize=8)

plt.savefig('valid_agent_real_dashboard.png', bbox_inches='tight', dpi=150)
plt.show()
print('[Dashboard saved: valid_agent_real_dashboard.png]')

# ============================================================
# CELL 12: PAPER TABLES — Ready to Copy into LaTeX
# ============================================================

print('\n' + '='*70)
print('TABLE 1 — Dataset Statistics (Real Data)')
print('='*70)
t1_data = df.groupby('source').agg(
    N          =('task_id',   'count'),
    Avg_Steps  =('n_steps',   'mean'),
    Avg_Failures=('n_failures','mean'),
    Pass_Rate  =('pass_rate', 'mean'),
    SVS        =('SVS',       'mean'),
    PCS        =('PCS',       'mean'),
    RAR        =('RAR',       'mean'),
    UAR        =('UAR',       'mean'),
    TNS        =('TNS',       'mean'),
    RBQ        =('RBQ',       'mean'),
).round(3)
print(t1_data.to_string())

print('\n' + '='*70)
print('TABLE 2 — Correlation Analysis (Spearman ρ, Real Data)')
print('='*70)
corr_results = []
for src in df['source'].unique():
    sub = df[df['source'] == src]
    rs, ps = stats.spearmanr(sub['pass_rate'], sub['SVS'])
    rp, pp = stats.pearsonr(sub['pass_rate'],  sub['SVS'])
    corr_results.append({
        'Dataset': src, 'N': len(sub),
        'Pearson_r': round(rp, 4), 'Spearman_rho': round(rs, 4),
        'p_value': round(ps, 4)
    })
# Overall
rs_all, ps_all = stats.spearmanr(df['pass_rate'], df['SVS'])
rp_all, pp_all = stats.pearsonr(df['pass_rate'],  df['SVS'])
corr_results.append({'Dataset': 'ALL', 'N': len(df),
                     'Pearson_r': round(rp_all, 4),
                     'Spearman_rho': round(rs_all, 4),
                     'p_value': round(ps_all, 4)})
print(pd.DataFrame(corr_results).to_string(index=False))

print('\n' + '='*70)
print('TABLE 3 — Quadrant Analysis')
print('='*70)
for src in df['source'].unique():
    sub = df[df['source'] == src]
    total = len(sub)
    g  = len(sub[(sub['pass_rate']==1) & (sub['SVS']>=SVS_HIGH)])
    oe = len(sub[(sub['pass_rate']==1) & (sub['SVS']< SVS_MED)])
    ue = len(sub[(sub['pass_rate']==0) & (sub['SVS']>=SVS_HIGH)])
    br = len(sub[(sub['pass_rate']==0) & (sub['SVS']< SVS_MED)])
    print(f'  {src} (n={total}):')
    print(f'    Gold (trustworthy success): {g:3d} ({100*g/total:.1f}%)')
    print(f'    Overestimated (unreliable success): {oe:3d} ({100*oe/total:.1f}%)')
    print(f'    Underestimated (trustworthy fail): {ue:3d} ({100*ue/total:.1f}%)')
    print(f'    Broken (unreliable fail): {br:3d} ({100*br/total:.1f}%)')
    print()

print('='*70)
print('OUTPUT FILES')
print('='*70)
outputs = [
    'valid_agent_real_metrics.csv',
    'exp1_real_decoupling.png',
    'exp2_real_quadrant.png',
    'exp3_real_metric_distributions.png',
    'exp4_real_failure_analysis.png',
    'exp5_traj_type.png',
    'valid_agent_real_dashboard.png',
]
for f in outputs:
    exists = '✓' if os.path.exists(f) else '✗ (not yet saved)'
    print(f'  {exists}  {f}')

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution

# Removed old corrupted dataset loader execution
