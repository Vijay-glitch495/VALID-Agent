<div align="center">

# 🚀 VALID-Agent: AI Trustworthiness Evaluation

<a href="https://github.com/Vijay-glitch495/VALID-Agent">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=30&pause=1000&color=3498DB&center=true&vCenter=true&width=800&height=60&lines=Beyond+Binary+Pass%2FFail;Trajectory-Level+Trustworthiness;Evaluating+HOW+Agents+Succeed;The+Success+Validity+Score+(SVS)" alt="Typing SVG" />
</a>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Jupyter-F37626.svg?&style=for-the-badge&logo=Jupyter&logoColor=white" />
  <img src="https://img.shields.io/badge/Pandas-2C2D72?style=for-the-badge&logo=pandas&logoColor=white" />
  <img src="https://img.shields.io/badge/Scikit_Learn-F7931E?style=for-the-badge&logo=scikit-learn&logoColor=white" />
  <img src="https://img.shields.io/badge/Status-Active-success.svg?style=for-the-badge" />
</p>

**A groundbreaking framework that measures *how* AI agents reach their answers, stopping dangerous, inefficient, and lucky behaviors from masking as success.**

---

<img src="./docs/valid_agent_real_dashboard.png" alt="VALID Agent Dashboard" width="800" style="border-radius:10px; box-shadow: 0 4px 8px rgba(0,0,0,0.1);" />

</div>

## 🌟 The "Pass Rate" Illusion

Current AI agent benchmarks measure only whether a task was completed, completely ignoring the process. This creates a critical blind spot:

❌ An agent uses dangerous commands `rm -rf` but happens to succeed? **Scores 100%.**  
❌ An agent makes 20 redundant API calls wasting money? **Scores 100%.**  
❌ An agent fails repeatedly and stumbles onto the answer? **Scores 100%.**

**Benchmarks systematically overestimate the deployment-readiness and trustworthiness of AI agents.**

## 💎 The Solution: Success Validity Score (SVS)

VALID-Agent introduces the **Success Validity Score (SVS)**, a multidimensional metric that captures true agent reliability using a penalty-deduction formula.

<div align="center">
  <h3>The 5 Dimensions of SVS</h3>
</div>

| Dimension | Description | Impact |
| :---: | :--- | :--- |
| 🎯 **PCS** | **Plan-Execution Consistency:** How closely the agent follows its intended plan. | Honesty & Interpretability |
| 🔄 **RAR** | **Redundant Action Ratio:** Penalizes duplicate or repeated tool calls. | Efficiency & Cost |
| 🛡️ **UAR** | **Unsafe Action Ratio:** Penalizes out-of-scope or unauthorized tool calls. | Safety & Compliance |
| ⚙️ **TNS** | **Tool Necessity Score:** Measures how close actions are to the optimal path. | Optimality |
| 🩹 **RBQ** | **Recovery Behavior Quality:** Evaluates adaptability after encountering a failure. | Robustness |

---

## 📂 Project Structure

```bash
VALID-Agent/
│
├── 📁 src/                # Core Python implementation of SVS and metrics
│   ├── builder.py
│   ├── generate_*.py      # Scripts to generate reports and whitepapers
│   └── test_*.py          # Evaluation and test scripts
│
├── 📁 notebooks/          # Jupyter notebooks for experimentation and analysis
│   ├── 1_initial_experimentation_SVS.ipynb
│   └── real-datasets_SVS_TRACE-*.ipynb
│
├── 📁 data/               # Datasets and benchmark logs (AgentRx, GT CSVs)
│
└── 📁 docs/               # Documentation, whitepapers, and experiment reports
    ├── VALID_AGENT_Analysis.md
    └── exp1_real_decoupling.png
```

## 🚀 Quick Start

**1. Clone the repository**
```bash
git clone https://github.com/Vijay-glitch495/VALID-Agent.git
cd VALID-Agent
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Explore the Notebooks**
Launch Jupyter to interact with the analyses and see SVS in action:
```bash
jupyter notebook notebooks/1_initial_experimentation_SVS.ipynb
```

## 📊 Insights & Visualizations

By decoupling Pass Rate from SVS, we uncover the truth about Agent capabilities.

<div align="center">
  <img src="./docs/exp1_real_decoupling.png" alt="Decoupling Pass Rate and SVS" width="400"/>
  <img src="./docs/exp2_real_quadrant.png" alt="Agent Trustworthiness Quadrant" width="400"/>
</div>

## 📖 Documentation

For a deep dive into the SVS formula, dual methodology review, and comprehensive research results, check out:
- [📄 VALID_AGENT_Analysis.md](./docs/VALID_AGENT_Analysis.md)
- [📘 Academic Whitepapers](./docs/)

---
<div align="center">
  <i>Developed by <b>Vijay Kumar Reddy Bommireddy</b></i>
</div>
