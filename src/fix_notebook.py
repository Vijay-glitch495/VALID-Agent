import json
import sys

with open('2 data set.ipynb', 'r') as f:
    nb = json.load(f)

# Step 1: Add global import
found_import = False
for cell in nb['cells']:
    if cell['cell_type'] == 'code':
        source = "".join(cell['source'])
        if "login(\"hf_REDACTED_TOKEN\")" in source:
            if "from datasets import load_dataset" not in source:
                cell['source'].append("\nfrom datasets import load_dataset\n")
            found_import = True
            break

# Step 2: Remove the corrupted "CELL 2" for the old toolbench code
# and update "sources = ['Hermes', 'Hermes', 'TRAJECT-Bench']"
new_cells = []
skip = False
for cell in nb['cells']:
    if cell['cell_type'] == 'markdown':
        if "CELL 2:" in "".join(cell['source']) and "Load Hermes — Real Data Only" in "".join(cell['source']):
            skip = True
    
    if skip:
        # Keep skipping until we hit CELL 3 or something else (but it was at the end, so we can just skip the rest)
        # Wait, the rest of the notebook is huge (metrics, etc). We can't skip the rest.
        # "CELL 2" was originally at the bottom in test_updated_code2.py, but where is it in the notebook?
        pass

    source = "".join(cell['source'])
    if "sources = ['Hermes', 'Hermes', 'TRAJECT-Bench']" in source:
        source = source.replace("sources = ['Hermes', 'Hermes', 'TRAJECT-Bench']", "sources = ['Hermes', 'Glaive', 'TRAJECT-Bench']")
        cell['source'] = [line + '\n' for line in source.split('\n')]
        if cell['source'] and cell['source'][-1].endswith('\n\n'):
            cell['source'][-1] = cell['source'][-1].strip('\n') + '\n'
            
    # if it's the old corrupted CELL 2 code, just empty it
    if "HERMES_HF_ID  = 'NousResearch/hermes-function-calling-v1'" in source and "HERMES_SPLITS = ['g1_instruction', 'g2_instruction', 'g3_instruction']" in source:
        cell['source'] = ["# Removed old corrupted dataset loader\n"]
        skip = False # we just empty this one cell
        
    if "print('Loading Hermes (real data)...')" in source and "hermes_trajs = load_hermes(HERMES_N)" in source:
        cell['source'] = ["# Removed old corrupted dataset loader execution\n"]

    new_cells.append(cell)

nb['cells'] = new_cells

with open('2 data set.ipynb', 'w') as f:
    json.dump(nb, f, indent=2)

print("Fixed notebook.")
