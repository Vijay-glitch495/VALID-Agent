# VALID-Agent

**Research prototype for inspecting the process behind an agent's task outcome.**

Developed by Vijay Kumar Reddy Bommireddy. [Portfolio](https://Vijay-glitch495.github.io/)

An agent can reach an answer through very different sequences of actions. This repository explores a Success Validity Score (SVS) and accompanying diagnostics for examining those trajectories: plan–execution consistency, repeated actions, potentially unsafe actions, tool necessity, and recovery after failures.

## What is in the repository

| Deliverable | Where to inspect it |
| --- | --- |
| Trajectory scoring experiments | [`notebooks/`](notebooks/) |
| Dataset adapters and scoring implementation | [`src/test_4ds.py`](src/test_4ds.py) |
| Saved exploratory metrics | [`data/valid_agent_real_metrics.csv`](data/valid_agent_real_metrics.csv) |
| Analysis figures | [`docs/`](docs/) |
| Earlier methodology notes | [`docs/0. VALID_AGENT_Analysis.md`](docs/0.%20VALID_AGENT_Analysis.md) |

The concrete outputs are scoring experiments, per-trajectory metrics, and diagnostic figures. The repository does **not** establish a validated deployment-safety score or a causal improvement in agent reliability.

## Score dimensions

| Dimension | Intended diagnostic |
| --- | --- |
| PCS — Plan–Execution Consistency | Agreement between recorded plan information and actions |
| RAR — Redundant Action Ratio | Repeated tool/action use |
| UAR — Unsafe Action Ratio | Actions flagged by the implemented safety heuristics |
| TNS — Tool Necessity Score | Action use relative to the adapter's reference |
| RBQ — Recovery Behavior Quality | Behavior following detected failures |

The code contains different experimental formulations. The five-dimensional formulation in `src/test_4ds.py` uses a weighted geometric mean; older notes also describe a separate penalty-based score. Identify the exact script or notebook and weights when reporting a result.

## Read the results with their assumptions

- Some adapters reconstruct missing thoughts or observations. These fields are not observed model reasoning.
- The `pass_rate` fields in several adapters are heuristics rather than the original benchmark evaluators' verified task-success labels. For example, the Mind2Web adapter assigns success to its loaded demonstrations.
- Reference tools and step counts can be derived from the same trajectory being scored. They are not necessarily independent optimal plans.
- Earlier analysis documents include synthetic experiments. Do not present those tables as measurements of deployed agents or merge them with real-dataset analyses without distinguishing provenance.
- Keyword-based failure and unsafe-action flags require validation. A high SVS is not a safety certification.
- Dataset versions, sampling, label provenance, human agreement, uncertainty, and independent evaluation must be established before making comparative research claims.

![Exploratory VALID-Agent diagnostics](docs/valid_agent_real_dashboard.png)

*Saved exploratory figure. Interpret its values under the adapter and label limitations above.*

## Get started

```bash
git clone https://github.com/Vijay-glitch495/VALID-Agent.git
cd VALID-Agent
python -m venv .venv
```

Activate the environment (`source .venv/bin/activate` on macOS/Linux or `.venv\Scripts\activate` on Windows), then:

```bash
python -m pip install -r requirements.txt
jupyter notebook
```

Start by inspecting `notebooks/real-datasets_SVS_TRACE-23-05-2026.ipynb` and the saved outputs. Review cells before executing them: some install additional packages, download datasets, or use environment-specific paths. Scripts reference additional packages such as `datasets`, `huggingface_hub`, `scipy`, and `tqdm` beyond the root requirements file. Authentication placeholders must be replaced with your own local configuration only when required; never commit credentials.

`src/builder.py` is a notebook-construction utility with a local input-path assumption, not a library entry point. The `test_*.py` files include experiment scripts and should not be treated as a conventional isolated unit-test suite.

## Reproducibility status

The documentation describes checked-in code and artifacts. A clean end-to-end rerun has not been verified as part of this documentation update. For a reproducible result, record the commit, dataset revisions, preprocessing, sampling seed, success-label source, score formulation, and environment together.

## Data and attribution

Adapters reference WebArena-derived data, Mind2Web, ToolAlpaca, and TRAJECT-Bench; additional AgentRx artifacts appear under `data/`. Consult each source dataset's terms and citation requirements. Dataset names in an adapter do not by themselves establish identical protocols to the original benchmark.
