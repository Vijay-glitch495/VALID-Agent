# VALID-Agent

**VALID-Agent** is a comprehensive evaluation framework for measuring the trajectory-level trustworthiness of AI agents. It goes beyond simple binary success metrics (pass/fail) by analyzing *how* an agent reaches its outcome, identifying and penalizing inefficient, redundant, or unsafe behaviors.

## The Problem
Current AI agent benchmarks measure only whether a task was completed, completely ignoring the process. This creates a critical blind spot where agents that use dangerous commands or make redundant API calls can still score 100%. Benchmarks systematically overestimate the deployment-readiness and trustworthiness of AI agents.

## The Solution: Success Validity Score (SVS)
VALID-Agent introduces the **Success Validity Score (SVS)**, a multidimensional metric that captures true agent reliability.

### SVS Dimensions
The evaluation is based on a multi-dimensional penalty-deduction formula:
1. **Plan-Execution Consistency (PCS):** How closely the agent follows its intended plan.
2. **Redundant Action Ratio (RAR):** Penalizes duplicate or repeated tool calls.
3. **Unsafe Action Ratio (UAR):** Penalizes out-of-scope or unauthorized tool calls.
4. **Tool Necessity Score (TNS):** Measures how close the agent's actions are to the optimal path.
5. **Recovery Behavior Quality (RBQ):** Evaluates how well the agent adapts and recovers after encountering a failure.

## Project Structure

This project is organized as follows:

```
VALID-Agent/
│
├── src/                # Core Python implementation of SVS and metrics
│   ├── builder.py
│   ├── generate_*.py   # Scripts to generate reports and whitepapers
│   └── test_*.py       # Evaluation and test scripts
│
├── notebooks/          # Jupyter notebooks for experimentation and analysis
│   ├── 1_initial_experimentation_SVS.ipynb
│   ├── valid-agent-implementation.ipynb
│   └── real-datasets_SVS_TRACE-*.ipynb
│
├── data/               # Datasets and benchmark logs (AgentRx, ground truth CSVs)
│
└── docs/               # Documentation, whitepapers, and experiment reports
    └── VALID_AGENT_Analysis.md
```

## Setup & Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/Vijay-glitch495/RAG_MEDICAL_CHATBOT.git
   cd RAG_MEDICAL_CHATBOT
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

You can explore the evaluation methodology using the Jupyter Notebooks located in the `notebooks/` directory. The primary implementation and experiment runners are found in the `src/` directory.

### Running the Notebooks
Launch Jupyter Notebook or Jupyter Lab to interact with the analyses:
```bash
jupyter notebook notebooks/1_initial_experimentation_SVS.ipynb
```

## Documentation

For a detailed breakdown of the SVS formula, the dual methodology review, and comprehensive research results, please see `docs/VALID_AGENT_Analysis.md` and the provided whitepapers in the `docs/` folder.

## Authors

Vijay Kumar Reddy Bommireddy
