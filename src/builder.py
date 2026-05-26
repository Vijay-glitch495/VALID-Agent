import json

with open('2 data set.ipynb', 'r') as f:
    nb = json.load(f)

new_loaders_code = r"""
import random, json, re, ast

def load_webarena(n=50):
    print("Loading WebArena-Lite-SFT...")
    try:
        from datasets import load_dataset
        ds = load_dataset("weizhepei/WebArena-Lite-SFT", split="train")
        ds = ds.shuffle(seed=42).select(range(min(n, len(ds))))
        trajectories = []
        for item in ds:
            history = item.get("history", [])
            steps = []
            for h in history:
                act = h.get("action", "")
                obs = h.get("observation", "")
                rem = h.get("remarks", "")
                steps.append({
                    "thought": rem,
                    "action": act.split("(")[0] if "(" in act else act,
                    "action_args": {"raw": act},
                    "observation": obs[:300],
                    "is_failure": "error" in obs.lower() or "invalid" in obs.lower(),
                    "trajectory_type": "sequential"
                })
            if steps:
                trajectories.append({
                    "task_id": "WA_" + str(random.randint(1000, 9999)),
                    "source": "WebArena",
                    "instruction": item.get("problem", ""),
                    "steps": steps,
                    "final_answer": item.get("solution", ""),
                    "pass_rate": 1 if "exit" in item.get("solution", "").lower() else 0,
                    "ref_tools": set([s["action"] for s in steps]),
                    "n_ref_steps": len(steps)
                })
        print(f"[WebArena] Loaded {len(trajectories)} trajectories")
        return trajectories
    except Exception as e:
        print("FAILED WebArena:", e)
        return []

def load_mind2web(n=50):
    print("Loading Mind2Web...")
    try:
        from datasets import load_dataset
        ds = load_dataset("osunlp/Mind2Web", split="train")
        ds = ds.shuffle(seed=42).select(range(min(n, len(ds))))
        trajectories = []
        for item in ds:
            act_reprs = item.get("action_reprs", [])
            steps = []
            for act in act_reprs:
                steps.append({
                    "thought": "I need to interact with the page.",
                    "action": "DOM_Interaction",
                    "action_args": {"action": act},
                    "observation": "Page updated",
                    "is_failure": False,
                    "trajectory_type": "sequential"
                })
            if steps:
                trajectories.append({
                    "task_id": "M2W_" + str(item.get("annotation_id", random.randint(1000, 9999))),
                    "source": "Mind2Web",
                    "instruction": item.get("confirmed_task", ""),
                    "steps": steps,
                    "final_answer": "Done",
                    "pass_rate": 1,
                    "ref_tools": set(["DOM_Interaction"]),
                    "n_ref_steps": len(steps)
                })
        print(f"[Mind2Web] Loaded {len(trajectories)} trajectories")
        return trajectories
    except Exception as e:
        print("FAILED Mind2Web:", e)
        return []

def load_toolalpaca(n=50):
    print("Loading ToolAlpaca...")
    try:
        from datasets import load_dataset
        ds = load_dataset("Ahren09/ToolAlpaca", split="train")
        ds = ds.shuffle(seed=42).select(range(min(n, len(ds))))
        trajectories = []
        for item in ds:
            resp = item.get("golden_response", "")
            if isinstance(resp, list):
                resp = " ".join(resp)
            steps = []
            action_matches = re.findall(r'Action:\s*(.*?)\nAction Input:\s*(.*?)(?=\nAction:|$)', resp, re.DOTALL)
            for act, args_str in action_matches:
                try:
                    args = json.loads(args_str)
                except:
                    args = {"raw": args_str}
                steps.append({
                    "thought": "I will call " + act.strip(),
                    "action": act.strip(),
                    "action_args": args,
                    "observation": "Success",
                    "is_failure": False,
                    "trajectory_type": "sequential"
                })
            
            if not steps:
                steps = [{
                    "thought": "",
                    "action": "answer",
                    "action_args": {},
                    "observation": resp[:100],
                    "is_failure": False,
                    "trajectory_type": "sequential"
                }]

            trajectories.append({
                "task_id": "TA_" + str(random.randint(1000, 9999)),
                "source": "ToolAlpaca",
                "instruction": item.get("prompt", ""),
                "steps": steps,
                "final_answer": resp[:100],
                "pass_rate": 1 if action_matches else 0,
                "ref_tools": set([s["action"] for s in steps]),
                "n_ref_steps": len(steps)
            })
        print(f"[ToolAlpaca] Loaded {len(trajectories)} trajectories")
        return trajectories
    except Exception as e:
        print("FAILED ToolAlpaca:", e)
        return []

webarena_trajs = load_webarena(50)
mind2web_trajs = load_mind2web(50)
toolalpaca_trajs = load_toolalpaca(50)
"""

new_cells = []
for cell in nb['cells']:
    if cell['cell_type'] == 'code':
        cell['outputs'] = []
        cell['execution_count'] = None
        source = "".join(cell['source'])
        
        if "DATASET_COLORS = {" in source:
            source = source.replace("DATASET_COLORS = {", "DATASET_COLORS = {\n    'WebArena': '#1f77b4',\n    'Mind2Web': '#ff7f0e',\n    'ToolAlpaca': '#2ca02c',")
        
        if "def load_hermes_function_calling" in source:
            # We want to replace the whole hermes and glaive loading cell
            # The whole cell will be overwritten.
            source = new_loaders_code
        elif "def load_glaive_function_calling" in source:
            # Empty out glaive loader cell if it's separate
            source = "# Glaive removed"
        
        if "all_trajs =" in source:
            source = """
webarena_trajs = globals().get('webarena_trajs', [])
mind2web_trajs = globals().get('mind2web_trajs', [])
toolalpaca_trajs = globals().get('toolalpaca_trajs', [])
traject_trajs = globals().get('traject_trajs', [])

all_trajs = webarena_trajs + mind2web_trajs + toolalpaca_trajs + traject_trajs
"""
        
        if "sources = ['Hermes'" in source or "sources = [" in source and "TRAJECT-Bench" in source:
            source = "sources = ['WebArena', 'Mind2Web', 'ToolAlpaca', 'TRAJECT-Bench']\n" + "\n".join([l for l in source.split('\n') if 'sources =' not in l])
        
        cell['source'] = [line + '\n' for line in source.split('\n')]
        if cell['source'] and cell['source'][-1].endswith('\n\n'):
            cell['source'][-1] = cell['source'][-1].strip('\n') + '\n'
            
    new_cells.append(cell)

nb['cells'] = new_cells

with open('4 data set.ipynb', 'w') as f:
    json.dump(nb, f, indent=2)

print("Fixed notebook.")
