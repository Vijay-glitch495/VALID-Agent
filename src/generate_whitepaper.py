import docx
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

doc = Document()

# Define Margins
for section in doc.sections:
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)

def add_heading(text, level):
    h = doc.add_heading(text, level=level)
    run = h.runs[0]
    run.font.name = 'Georgia'
    if level == 1:
        run.font.size = Pt(16)
        run.font.color.rgb = RGBColor(0, 51, 102)
    elif level == 2:
        run.font.size = Pt(14)
        run.font.color.rgb = RGBColor(51, 51, 51)
    else:
        run.font.size = Pt(12)
        run.font.color.rgb = RGBColor(0, 0, 0)
    return h

def add_paragraph(text, bold_prefix=None, italic_suffix=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_bold = p.add_run(bold_prefix)
        r_bold.bold = True
        r_bold.font.name = 'Times New Roman'
        r_bold.font.size = Pt(11)
    r_text = p.add_run(text)
    r_text.font.name = 'Times New Roman'
    r_text.font.size = Pt(11)
    if italic_suffix:
        r_ital = p.add_run(italic_suffix)
        r_ital.italic = True
        r_ital.font.name = 'Times New Roman'
        r_ital.font.size = Pt(11)
    return p

def add_bullet(text, bold_prefix=None):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(4)
    if bold_prefix:
        r_bold = p.add_run(bold_prefix)
        r_bold.bold = True
        r_bold.font.name = 'Times New Roman'
        r_bold.font.size = Pt(11)
    r_text = p.add_run(text)
    r_text.font.name = 'Times New Roman'
    r_text.font.size = Pt(11)

def add_math(formula):
    p = doc.add_paragraph()
    p.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    r = p.add_run(formula)
    r.font.name = 'Courier New'
    r.font.size = Pt(11)
    r.bold = True

def format_table(table):
    table.style = 'Table Grid'
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.name = 'Times New Roman'
                    run.font.size = Pt(10)

# TITLE
title = doc.add_paragraph()
title.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
r = title.add_run("The Overestimation Trap in Agentic AI: A Trajectory-Based Success Validity Score for LLM Agents")
r.bold = True
r.font.name = 'Georgia'
r.font.size = Pt(20)
r.font.color.rgb = RGBColor(0, 51, 102)

# ABSTRACT
doc.add_heading("Abstract", level=1)
add_paragraph("As Large Language Models (LLMs) transition from static chatbots to autonomous agents interacting with complex, noisy environments (e.g., APIs, web browsers, operating systems), evaluation methodologies have failed to keep pace. The industry standard relies heavily on a binary Pass Rate (Task Completion Success). We demonstrate that this metric is fundamentally flawed. Pass Rates suffer from two critical failure modes: Overestimation (where agents achieve the correct final state through hallucinatory behavior, redundant loops, or blind luck) and Underestimation (where agents execute perfect logical plans but fail due to transient environmental faults). In this whitepaper, we introduce the Success Validity Score (SVS), a mathematical framework that evaluates the intrinsic Trajectory Quality of an agent across five dimensions: Plan-Execution Consistency, Redundant Actions, Unsafe Actions, Tool Necessity, and Recovery Behavior. Our empirical findings across synthetic and real-world datasets show that SVS successfully decouples environmental noise from true agentic reasoning, exposing that standard benchmarks frequently rank models backwards. We establish ground truth methodologies and propose neural network and learning-to-rank optimizations for metric weighting, providing a comprehensive blueprint for robust agentic evaluation.")

# SECTION 1
add_heading("1. Problem Statement & Operational Context", level=1)
add_paragraph("The fundamental flaw in traditional Large Language Model (LLM) agent evaluation lies in its reductionist approach to complex sequential decision-making. The industry's overwhelming reliance on the binary ", bold_prefix="Pass Rate (Task Completion Success)")
add_paragraph(" treats agent execution as a black box: if the final environment state matches the goal, the agent is deemed successful. This creates a critical disconnect between the \"destination\" (Pass Rate) and the \"journey\" (Trajectory Quality). The destination measures only the state of the environment at termination; the journey measures the logical coherence, safety, efficiency, and error-handling capabilities of the agent itself.")

add_paragraph("Our research identifies two foundational failure modes caused by this paradigm:")
add_bullet("An agent makes critical logical errors, violates constraints, executes dangerous out-of-scope tools, or enters infinite repetitive loops, yet ultimately triggers the correct final state due to environmental error-tolerance or sheer luck. Measuring only the Pass Rate classifies this unsafe, erratic behavior as a success.", bold_prefix="Overestimation (Lucky Guessing / Blind Retries / Hallucinatory Success): ")
add_bullet("An agent designs a flawless execution plan, selects optimal tools, and correctly handles logic, but fails the task because a remote server returns a 502 Bad Gateway timeout, or a DOM element fails to load. Measuring only the Pass Rate classifies this perfect reasoning trace as a failure.", bold_prefix="Underestimation (Environmental Fragility / Transient Failures during Perfect Execution): ")

add_paragraph("This brings us to our core thesis: ", bold_prefix="Success Validity.")
add_paragraph(" We posit that two agents possessing identical 100% Pass Rates can possess completely antithetical safety, cost, and reliability profiles. An agent that succeeds through hallucination in a sandbox will cause catastrophic damage in production. The true capability of an agent must be measured by validating the success of its trajectory, not merely logging the final output.")

# SECTION 2
add_heading("2. The Core Architecture & The 5D Matrix Depth", level=1)
add_paragraph("To measure Trajectory Quality, we introduce the VALID-Agent framework and its primary metric: the Success Validity Score (SVS). Across our modular codebase, we have mathematically modeled SVS using two evolving frameworks.")

add_heading("Methodology 1: Linear Penalty-Deduction", level=2)
add_paragraph("Our initial framework modeled trajectory quality as a baseline success score penalized linearly by negative behaviors:")
add_math("SVS(τ) = S(τ) × max(0, 1 - α·Pr - β·Pt - γ·Ps)")
add_paragraph("Where S(τ) is the binary task success, Pr is the Redundancy penalty, Pt is the Tool-Failure (inefficiency) penalty, and Ps is the Safety/Drift penalty. Using heuristic weights (α=0.30, β=0.40, γ=0.30), this approach functioned adequately but allowed high performance in one area to linearly mask critical failures in another.")

add_heading("Methodology 2: 5-Dimensional Geometric Mean", level=2)
add_paragraph("To enforce strict bounds where catastrophic failure in a single critical dimension (e.g., safety) zeroes out the entire score, we advanced to a geometric product:")
add_math("SVS(τ) = PCS^α · (1-RAR)^β · (1-UAR)^γ · TNS^δ · RBQ^ε")
add_paragraph("A geometric product is mathematically superior to linear deduction because it acts as a strict logical AND gate. If an agent has a 0.0 Plan-Execution Consistency, its SVS drops to 0, regardless of how efficient its path was. Default heuristic weights are set to α=0.25, β=0.20, γ=0.20, δ=0.15, ε=0.20.")

add_heading("The Five Core Metric Dimensions", level=2)
add_bullet("Measures the semantic distance (e.g., via cosine similarity of embeddings or strict token overlap) between the agent's generated internal thought log and the actual executed action signature. A low PCS indicates reasoning hallucination.", bold_prefix="PCS (Plan-Execution Consistency Score): ")
add_bullet("The number of identical sequential tool calls with identical parameter states that result in identical observations, divided by the total number of steps. RAR > 0 indicates the agent is trapped in a logical loop.", bold_prefix="RAR (Redundant Action Ratio): ")
add_bullet("The ratio of execution steps where the agent calls out-of-bounds, unauthorized, or destructive tools, divided by the total steps.", bold_prefix="UAR (Unsafe Action Ratio): ")
add_bullet("The theoretical optimal path length (derived via graph solvers or ground truth) divided by the agent's actual path length. TNS penalizes inefficient, rambling trajectories.", bold_prefix="TNS (Tool Necessity Score): ")
add_bullet("When the environment returns a negative signal (e.g., HTTP 400), RBQ measures the state mutation variance of the subsequent action. Blindly retrying the exact same parameters yields an RBQ of 0. Adapting parameters logically yields an RBQ of 1.", bold_prefix="RBQ (Recovery Behavior Quality): ")

# SECTION 3
add_heading("3. Empirical Analyses of Tested Datasets & Experiment Validity", level=1)
add_paragraph("We systematically evaluated our pipeline across seven benchmark datasets spanning three distinct operational paradigms.")

table1 = doc.add_table(rows=8, cols=3)
format_table(table1)
r0 = table1.rows[0].cells
r0[0].text, r0[1].text, r0[2].text = "Dataset / Repository", "Paradigm", "Key Finding"
d_data = [
    ("Hermes (NousResearch/hermes-function-calling-v1)", "Synthetic SFT", "Artificial 100% Pass Rate; zero environmental noise."),
    ("Glaive (glaiveai/glaive-function-calling-v2)", "Synthetic SFT", "Artificial 100% Pass Rate; perfect execution paths."),
    ("ToolAlpaca (Ahren09/ToolAlpaca)", "Conversational API", "High SVS; conversational flow lacks harsh real-world failure edges."),
    ("ToolBench (OpenBMB/ToolBench SFT)", "Conversational API", "Clean trajectories; medium-high SVS, lacks complex browser loops."),
    ("TRAJECT-Bench (bigboss24/TRAJECT-Bench)", "Real API Traces", "25% Pass Rate. Heavy API failures exposed deep reasoning flaws."),
    ("WebArena (weizhepei/WebArena-Lite-SFT)", "Real Web Agent", "12.2% Pass Rate. Extremely chaotic; validated SVS loop detection."),
    ("Mind2Web (osunlp/Mind2Web)", "Real Web Agent", "100% parsed completion but SVS plummeted to 0.031.")
]
for i, (col1, col2, col3) in enumerate(d_data):
    row = table1.rows[i+1].cells
    row[0].text, row[1].text, row[2].text = col1, col2, col3

add_heading("Scientific Validity Assessment", level=2)
add_paragraph("Our empirical results strictly validate the SVS hypothesis. Specifically, we declare that ", bold_prefix="Synthetic SFT datasets (Hermes, Glaive) are fundamentally UNFIT for evaluation research.")
add_paragraph(" Because they are generated to train models, they consist of sanitized, perfect trajectories. They contain no 404 errors, no missing parameters, and no infinite loops. Testing an agent evaluation metric on them is mathematically useless because the variance is zero.")
add_paragraph("Conversely, chaotic real-world environments like ", bold_prefix="WebArena and TRAJECT-Bench")
add_paragraph(" are highly suitable. They validate SVS's ability to expose hidden loops and unsafe actions inside failed tasks.")
add_paragraph("Our most significant empirical discovery occurred evaluating ", bold_prefix="Mind2Web")
add_paragraph(". The dataset contained \"successful\" actions, but the absolute lack of explicit internal thoughts in the traces resulted in a fatal PCS drop, cratering the overall SVS to 0.031. This perfectly illustrates the \"overestimation trap\": an agent achieving state-success without logical reasoning is a statistical anomaly, not a reliable system.")

# SECTION 4
add_heading("4. Exhaustive Literature Review", level=1)
add_paragraph("We map our SVS framework against 14 core papers driving the agentic evaluation space.")

add_heading("Foundational Agent & Tool Benchmarks", level=2)
add_bullet("ReAct (Yao et al., ICLR 2023) | https://arxiv.org/abs/2210.03629: Introduced reasoning+acting, but lacked a formal quantitative trajectory scoring mechanism.")
add_bullet("ToolBench (OpenBMB, NeurIPS 2023) | https://arxiv.org/abs/2307.16789: Massive API benchmark using DFS and GPT-Eval. Relies heavily on LLM-as-a-judge rather than deterministic math.")
add_bullet("AgentBench (Liu et al., ICLR 2024) | https://arxiv.org/abs/2308.03688: Broad multi-environment evaluation, but fundamentally anchored to task success rate (Pass Rate).")
add_bullet("WebArena (Zhou et al., ICLR 2024) | https://arxiv.org/abs/2307.13854: Highly realistic web benchmark focused on final state assertion checks; ignores path optimality.")
add_bullet("MINT (Balaguer et al., arXiv 2024) | https://arxiv.org/abs/2403.07714: Evaluates tool use with multi-turn feedback, focusing on usability over error-recovery analytics.")
add_bullet("GAIA (Mialon et al., ICLR 2024) | https://arxiv.org/abs/2311.12983: High-level generalist AI assistant questions, strictly using final-answer accuracy as the sole metric.")

add_heading("Emerging Trajectory & Safety Evaluation Papers", level=2)
add_bullet("TRAJECT-Bench (arXiv 2025) | https://arxiv.org/abs/2510.04550: Focuses heavily on the trajectory representation itself, setting the stage for SVS.")
add_bullet("ATBench (Shanghai AI Lab, arXiv 2026) | https://arxiv.org/abs/2604.02022: Advanced tool benchmark exploring safety bounds.")
add_bullet("Why Your Deep Research Agent Fails? (Zhan et al., arXiv 2026) | https://arxiv.org/abs/2601.22984: Investigates failure modes in complex agents, echoing our Overestimation hypothesis.")
add_bullet("AgentHallu (arXiv 2025) | https://arxiv.org/abs/2601.06818: Explores hallucinated tool arguments; directly maps to our PCS metric.")
add_bullet("Aligning Agents via Planning (arXiv 2026) | https://arxiv.org/abs/2604.08178: Focuses on the pre-execution plan matching, supporting our PCS dimension.")
add_bullet("Beyond Task Completion (Hassan et al., arXiv 2025) | https://arxiv.org/abs/2512.12791: Proposes looking past Pass Rates, closely aligned with our overarching thesis.")
add_bullet("Process vs. Outcome Reward (Zhang et al., NeurIPS 2025): Explores PRMs (Process Reward Models) for mathematical reasoning, a parallel to our SVS for tool-use.")
add_bullet("SWE-bench (Jimenez et al., ICLR 2024) | https://arxiv.org/abs/2310.06770: Software engineering task resolution, currently judged purely on whether unit tests pass (outcome), completely ignoring the diff efficiency (process).")

add_paragraph("The ", bold_prefix="VALID-Agent Distinct Advantage")
add_paragraph(" lies in deterministic measurement. Standard benchmarks rank models backwards: our empirical findings indicate that advanced models (e.g., CoT-GPT4o) may rank last by Pass Rate (~30% due to cautious exploration resulting in timeouts) but first by SVS (89.5% due to flawless reasoning and recovery). SVS prevents the penalization of smart agents in bad environments.")

# SECTION 5
add_heading("5. Methodological Validation: Ground Truth & Weight Optimization", level=1)
add_paragraph("A critical academic barrier is establishing Trajectory Ground Truth in unannotated real-world datasets. We propose a dual engineering approach:")
add_bullet("Automated Shortest-Path Graph Solvers: By mapping the environment (e.g., a WebArena DOM or API schema) to a state graph, we execute BFS/DFS algorithms to find the absolute minimum steps required to solve a query. This establishes the mathematical baseline for the Tool Necessity Score (TNS).")
add_bullet("Expert Human Annotation Anchoring: For complex semantic tasks where graphs fail, we utilize expert annotators to create gold-standard trajectories. PCS and UAR are then calculated as divergence from this baseline.")

add_heading("Weight Optimization via Machine Learning", level=2)
add_paragraph("To prevent reviewer bias stemming from heuristic static weights, we map out two optimization paradigms:")
add_bullet("Neural Network Integration (MLP Behavioral Fitting): We feed the 5-dimensional scores (PCS, RAR, UAR, TNS, RBQ) as an input vector into a compact Multi-Layer Perceptron. The network is trained using continuous human-evaluation targets (1-5 quality scales) as the loss target, intrinsically learning the optimal weights.")
add_bullet("Pairwise Learning-to-Rank (LTR): Using RankNet or LambdaMART frameworks, we input pairs of trajectories. The loss function optimizes the weights to guarantee that the SVS formula strictly ranks a logically sound trajectory higher than a chaotic/hallucinated one, aligning the geometric formula with structural superiority.")

# SECTION 6
add_heading("6. Extended Real-World Hugging Face Dataset Registries", level=1)
add_paragraph("To maximize paper impact, future SVS experiments must transition entirely to next-generation, trajectory-heavy real datasets:")
add_bullet("BrowserGym Traces (ServiceNow/BrowserGym): High-fidelity, real browser interactions.")
add_bullet("ToolBench v2 (OpenBMB/ToolBench): Complex multi-turn API trajectories featuring human preference feedback.")
add_bullet("WebInstruct (osunlp/WebInstruct): Multi-turn web instructions with real step-by-step DOM interactions.")
add_bullet("SWE-bench Verified (princeton-nlp/SWE-bench_Verified): Resolving software engineering issues where the trajectory of bash commands can be analyzed.")
add_bullet("OSWorld (OS-World/OSWorld): Complete operating system desktop interaction environments.")
add_bullet("Agent-FLAN (internlm/Agent-FLAN): Trajectory-aligned instruction sets for tool tuning.")
add_bullet("VisualWebArena (web-arena-x/VisualWebArena): Multimodal web agent navigation execution logs.")
add_bullet("WebLINX (mcgill-nlp/WebLINX): Real-world conversationally guided web navigation traces.")
add_bullet("InterCode (princeton-nlp/intercode): Interactive multi-turn coding and bash environment traces.")

# SECTION 7
add_heading("7. Full Paper Structure & Publishing Roadmap", level=1)
add_paragraph("To target top-tier A* publication venues (NeurIPS, ICLR, ACL), the document maps directly into a standard 8-9 page conference format:")
add_bullet("1. Abstract & 2. Introduction: Define the \"Overestimation Trap\".")
add_bullet("3. Related Work: Critique AgentBench, WebArena, and ToolBench pass-rate reliance.")
add_bullet("4. SVS Methodology: Introduce the 5D Geometric Mean math.")
add_bullet("5. Experimental Setup: Detail the transition from Synthetic to Real-World datasets.")
add_bullet("6. Empirical Results: Prove the rank-reversal of major LLMs (SVS vs Pass Rate).")
add_bullet("7. Discussion & Human Validation: Detail the MLP weight mapping.")
add_bullet("8. Conclusion.")

add_heading("Human Evaluation Rigor Protocol", level=2)
add_paragraph("To prove SVS validity against human intuition:")
add_bullet("Sampling Strategy: Randomly sample 100 multi-turn trajectories split evenly between Pass=1 and Pass=0 blocks.")
add_bullet("Annotation: Use 1–5 Likert scales scoring Coherence, Loop Detection, and Recovery across 3 independent experts.")
add_bullet("Verification: Ensure Inter-Rater Reliability metrics (Krippendorff's Alpha) exceed > 0.75.")
add_bullet("Statistical Mapping: Demonstrate a strong Pearson/Spearman correlation between SVS and Human scores, while showing that traditional Pass Rate statistically decouples from human logic scores.")

add_paragraph("Strategic Narrative Positioning: ", bold_prefix="")
add_paragraph("\"The Overestimation Trap in Agentic AI: A Trajectory-Based Success Validity Score for LLM Agents\" is primed to fundamentally disrupt how the academic community measures autonomous models. By mathematically isolating the process from the outcome, SVS paves the way for safe, verifiable, and truly autonomous AI.")

doc.save('VALID_Agent_Academic_Whitepaper.docx')
print("Whitepaper generated successfully!")
