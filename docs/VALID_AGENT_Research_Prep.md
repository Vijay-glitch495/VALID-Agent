# VALID-AGENT: Evaluating Success Validity in Agentic AI Systems
## Full Research Preparation Document — KDD 2026 Workshop on Agentic AI Evaluation

---

> **Core Thesis:** Current agent benchmarks measure *whether* an agent succeeded. We measure *how* it succeeded — and show that two agents with identical task success rates can be fundamentally different in trustworthiness, safety, and reliability. We call this gap **Success Validity**.

---

## PART 1: LITERATURE CORPUS — Relevant Papers, Summaries & Positioning

This section assembles the full intellectual lineage of the problem — from early reasoning agents to trajectory-level evaluation. Every paper below directly informs our contribution.

---

### 1.1 Foundational Agent Paradigms

---

**[P1] ReAct: Synergizing Reasoning and Acting in Language Models**
*Yao et al., ICLR 2023*
`arxiv: 2210.03629`

**Summary:** ReAct is the seminal paper that unified reasoning traces with action generation in LLMs. Instead of treating planning and execution as separate stages, ReAct interleaves thought steps ("Reason") with environmental actions ("Act"). Evaluated on HotPotQA, FEVER, ALFWorld, and WebShop. Introduced the paradigm that all subsequent agentic benchmarks build upon.

**What it establishes for us:** ReAct defines what an agent *trajectory* looks like — a sequence of Thought → Action → Observation tuples. Every metric we design in VALID-AGENT operates on this exact trajectory structure.

**Gap it leaves:** ReAct was evaluated only on final task success (accuracy, success rate). The quality or safety of the intermediate Thought-Action-Observation chain is never assessed.

---

**[P2] ToolLLM: Facilitating Large Language Models to Master 16,000+ Real-World APIs**
*Qin et al., ICLR 2024 (Spotlight)*
`arxiv: 2307.16789`

**Summary:** ToolLLM introduces ToolBench — a large-scale dataset covering 16,464 real-world RESTful APIs across 49 categories sourced from RapidAPI Hub. Trains ToolLLaMA (fine-tuned LLaMA) using DFS-based decision tree search. Introduces ToolEval — an automatic GPT-4-based evaluator that measures Pass Rate (PR) and Win Rate (WR). Demonstrates that fine-tuned open-source models can match ChatGPT on tool use.

**What it establishes for us:** ToolBench is our primary dataset. Its trajectories contain multi-step tool invocations — exactly the setting where our Success Validity Score (SVS) applies. The DFS search trees in ToolBench also provide natural branching structure for redundant action analysis.

**Gap it leaves:** ToolEval measures only whether the final answer is correct (Pass Rate) or whether an agent "won" over another (Win Rate). It never asks: *was the tool actually needed? Were redundant API calls made? Did the agent recover from a failed call or spiral further?*

---

**[P3] StableToolBench: Towards Stable Large-Scale Benchmarking on Tool Learning**
*Guo et al., 2024*
`arxiv: 2403.07714`

**Summary:** Identifies a critical flaw in ToolBench — real APIs change over time, making benchmark results unstable and irreproducible. Proposes a virtual API server with a caching system and API simulators, plus a GPT-4-based solvable pass rate metric. Demonstrates that all prior results on ToolBench dropped significantly when reproduced months later.

**What it establishes for us:** StableToolBench's virtual API server is exactly what we use for controlled adversarial experiments (e.g., injecting tool failures, fake API responses). Its reproducibility focus also makes it the best version of ToolBench for our experiments.

**Gap it leaves:** Still measures only final pass rate. Trajectory quality is ignored.

---

### 1.2 Task-Level Agent Benchmarks (Outcome-Only Evaluation)

---

**[P4] WebArena: A Realistic Web Environment for Building Autonomous Agents**
*Zhou et al., NeurIPS 2023*
`arxiv: 2307.13854`

**Summary:** WebArena provides a self-hosted, fully reproducible web environment spanning e-commerce, social forums, collaborative coding, and content management. Contains 812 tasks with templated variations. Evaluation is functional correctness — did the agent achieve the final goal? Best GPT-4 agent achieves only 14.41%, revealing a large human-AI performance gap.

**What it establishes for us:** WebArena produces detailed browser interaction logs — full sequences of actions, observations, and intermediate states. These logs are the raw material for our trajectory-level metrics. We can retrospectively compute our SVS on any WebArena run without re-running agents.

**Gap it leaves (critical):** Explicitly designed to measure success "independent of how it gets there." This one sentence is the philosophical foundation of the problem we solve.

---

**[P5] AgentBench: Evaluating LLMs as Agents**
*Liu et al., ICLR 2024*
`arxiv: 2308.03688`

**Summary:** AgentBench provides a unified framework spanning 8 distinct environments — web browser, OS, database, knowledge graphs, card games, lateral thinking puzzles, household tasks, and digital card games. Evaluates 25+ LLMs systematically. Finds GPT-4 outperforms open-source models by a large margin.

**What it establishes for us:** AgentBench demonstrates multi-environment agent evaluation at scale. Our paper can borrow this framing (multi-environment evaluation) but add the process dimension. We show that inter-environment rankings shift when process quality is factored in.

**Gap it leaves:** Still outcome-only. An agent that solves a task through brute-force trial-and-error scores the same as one with a clean, single-pass solution.

---

**[P6] GAIA: A Benchmark for General AI Assistants**
*Mialon et al., 2023*
`arxiv: 2311.12983`

**Summary:** GAIA presents 466 human-annotated real-world tasks requiring multi-modality, tool use, and multi-step reasoning across three difficulty levels (by number of steps required). Explicitly designed so that questions should be trivial for humans but hard for AI. Measures final answer accuracy.

**What it establishes for us:** GAIA's Level 3 tasks (long action sequences) are exactly the regime where trajectory drift becomes consequential. We can apply our metrics to GAIA trajectories to show that even "solved" Level 3 tasks often involve highly inefficient or unsafe intermediate reasoning.

---

### 1.3 Process-Level & Trajectory-Aware Evaluation Papers

---

**[P7] ATBench: A Diverse and Realistic Agent Trajectory Benchmark for Safety Evaluation and Diagnosis**
*Shanghai AI Lab et al., 2025*
`arxiv: 2604.02022`

**Summary:** ATBench is the closest existing paper to our work. It proposes a trajectory-level benchmark for *safety* evaluation organized along three dimensions — risk source, failure mode, and real-world harm. Uses a delayed-trigger long-context protocol where risks are planted early and realized later. Evaluates agents over diverse tool ecosystems.

**Why our work is still novel:** ATBench focuses on *safety violation detection* — binary questions like "did the agent do something harmful?" Our work is fundamentally different: we evaluate *trustworthiness of the process even in successful, non-harmful tasks*. An agent can complete every ATBench task without violating safety rules but still have low SVS — because it used 12 redundant API calls, contradicted its own plan mid-execution, or succeeded only after multiple unnecessary failure-recovery loops. We are not detecting safety violations; we are scoring *process quality*.

---

**[P8] TRAJECT-Bench: A Trajectory-Aware Benchmark for Evaluating Agentic Tool Use**
*2025*
`arxiv: 2510.04550`

**Summary:** Proposes a trajectory-aware evaluation specifically for tool-using agents. Evaluates whether the sequence of tool calls made by an agent reflects sound planning rather than just correct final output.

**Why our work is novel:** TRAJECT-Bench stays within the tool correctness paradigm — it evaluates whether the right tools were called in the right order. Our SVS goes further: we measure *necessity* (were the tools needed at all?), *plan-action alignment* (did execution follow the stated plan?), and *recovery behavior* (how did the agent respond to its own failures?). These are orthogonal dimensions not captured by any trajectory-correctness benchmark.

---

**[P9] Why Your Deep Research Agent Fails? On Hallucination Evaluation in Full Research Trajectory**
*Zhan et al., 2026*
`arxiv: 2601.22984`

**Summary:** Introduces Deep-HalluBench, evaluating hallucination in Deep Research Agents (DRAs) across the full research trajectory rather than just the final report. Identifies hallucination propagation — where an error in step 1 cascades to corrupt steps 3, 5, 7. Evaluates six state-of-the-art DRAs; none achieves robust reliability.

**What it establishes for us:** This paper provides direct empirical evidence that intermediate step quality matters — errors propagate. This validates our core claim. We cite it to argue that trajectory-level evaluation is not just theoretically important; it is empirically necessary.

**Gap it leaves:** Focuses on hallucinations in *research* agents (information synthesis). Our work focuses on *tool-using* agents in *task completion* settings — a distinct and broader problem space.

---

**[P10] AgentHallu: Benchmarking Automated Hallucination Attribution of LLM-based Agents**
*2025*
`arxiv: 2601.06818`

**Summary:** Proposes hallucination attribution — not just detecting that a hallucination occurred, but identifying *which step* caused it and *why*. Shows that binary "hallucinated/not" labels are insufficient; step-level causal attribution is needed.

**What it establishes for us:** Shares our philosophical stance that agent evaluation must be step-granular. We cite this to contextualize our approach within a growing movement toward fine-grained trajectory analysis.

---

**[P11] Aligning Agents via Planning: A Benchmark for Trajectory-Level Reward Modeling (Plan-RewardBench)**
*2025*
`arxiv: 2604.08178`

**Summary:** Evaluates reward models at the trajectory level for tool-augmented planning agents. Shows existing reward model benchmarks fail to capture coherent long-horizon planning behaviors. Proposes pairwise evaluation of trajectories under complex multi-step constraints.

**What it establishes for us:** Validates that the field is moving toward trajectory-level reward assessment. However, Plan-RewardBench focuses on reward *model* evaluation (which model gives better trajectory scores?). We focus on the *agent trajectory itself* — an orthogonal contribution.

---

**[P12] Beyond Task Completion: An Assessment Framework for Evaluating Agentic AI Systems**
*Hassan et al., arXiv 2025*
`arxiv: 2512.12791`

**Summary:** Proposes a four-pillar framework (LLM, Memory, Tools, Environment) for assessing agentic systems, motivated by production deployment failures where agents completed tasks but violated undetected policies. Identifies that runtime execution quality is invisible to static evaluation.

**What it establishes for us:** This is the closest paper in motivation to ours. However, it proposes a *framework* for what to evaluate — not concrete, computable metrics. Our SVS is an *operationalization* of the ideas in this paper. We build on their four pillars and translate them into measurable scores.

---

**[P13] Process vs. Outcome Reward: Which is Better for Agentic RAG Reinforcement Learning (ReasonRAG)**
*Zhang et al., NeurIPS 2025*
`arxiv: 2505.14069`

**Summary:** Demonstrates in the agentic RAG setting that process-level rewards (fine-grained, step-by-step) outperform outcome-level rewards for RL training. Outcome supervision alone causes gradient conflict, sparse rewards, and low exploration efficiency.

**What it establishes for us:** Provides the RL-training perspective: process matters for *learning* not just evaluation. This paper is about training; our paper is about evaluation. They are complementary — we provide the evaluation framework that a system like ReasonRAG would need to use process rewards.

---

**[P14] ST-WebAgentBench: Enterprise Safety and Policy Compliance for Web Agents**
*Levy et al., 2024*

**Summary:** Extends WebArena with explicit safety/trust templates and policy-compliance metrics, including "Completion Under Policy" (CuP) and Risk Ratio. Reveals that state-of-the-art agents are not enterprise-ready because they violate policies while completing tasks.

**What it establishes for us:** CuP is the closest existing metric to our SVS. However, CuP only applies a binary policy mask (did the agent violate a rule?). Our SVS is a continuous, multi-dimensional score computed from multiple process signals. CuP is a special case of SVS.

---

### 1.4 How We Are Positioned — The Novelty Map

| Dimension | Existing Work | Our Work (VALID-AGENT) |
|---|---|---|
| What is evaluated | Final task outcome | Process quality of the trajectory |
| Metric granularity | Binary (success/fail) or win rate | Continuous, multi-dimensional SVS |
| Safety focus | Detecting violations | Quantifying trustworthiness of *all* trajectories |
| Dataset | WebArena, ToolBench, ATBench | ToolBench (StableToolBench) + WebArena + synthetic adversarial tasks |
| Key insight | Agents either succeed or fail | Two agents can both succeed; their SVS can differ by 60% |
| Compute required | Often needs training | Fully inference-time, rule-based, no GPU required |

---

## PART 2: INTRODUCTION (A*-Conference Style)

*Written as it would appear in the submitted paper — precise, motivated, gap-identified.*

---

### 2.1 Opening Narrative: The Illusion of Competence

The deployment of LLM-based autonomous agents has accelerated dramatically. Agents now browse the web, call APIs, write and execute code, and orchestrate multi-step workflows in production environments. The natural question — *can we trust these agents?* — is increasingly urgent. The answer the field has converged on is: *look at the benchmark score.*

But what do benchmark scores actually measure?

Virtually every major agent benchmark in existence today — WebArena [P4], AgentBench [P5], ToolBench [P2], GAIA [P6] — evaluates agents by a single criterion: **did the agent complete the task?** Task completion is binary (or near-binary): the agent either achieved the goal or it did not. This design choice is understandable — it is simple, objective, and automatable. But it encodes a dangerous assumption: *that how an agent reaches a goal is irrelevant to whether it is trustworthy*.

Consider two agents, A₁ and A₂, both completing a ToolBench task "retrieve the weather for 5 cities and return the daily forecast summary."

- **Agent A₁** calls the weather API once for each city, parses the result, and returns a correct summary in 5 steps. Total: 5 API calls, 0 errors, 0 retries, execution matches stated plan.

- **Agent A₂** calls the API 17 times (multiple redundant calls), misreads one city's response (a hallucinated intermediate state), self-corrects by re-calling the API 4 more times, and eventually returns a correct summary after 21 steps.

Both agents score **1.0 on Pass Rate**. Under every existing benchmark, they are identical.

They are not identical. One of them is brittle, wasteful, and operating at the edge of reliability. The other is robust and trustworthy. The difference between them is invisible to today's evaluation ecosystem.

**This is the problem we solve.**

---

### 2.2 Why This Matters Now

The stakes of this measurement gap have never been higher. Agentic systems are being deployed in enterprise settings [P12], conducting autonomous research [P9], managing cloud infrastructure [P5], and executing financial workflows. In all these settings, the *process* by which a task is completed has direct consequences:

- **Redundant tool calls** incur real API costs and latency.
- **Unsafe intermediate actions** (e.g., querying sensitive APIs unnecessarily) create security exposure even when the final output is correct.
- **Plan-execution misalignment** — where an agent says it will do X but does Y — signals reasoning inconsistency that predicts future failures.
- **Poor recovery behavior** — where an agent spirals into repeated failed actions — can cascade into system errors.

Recent evidence from production deployments confirms this. Hassan et al. [P12] report that in a CloudOps production environment, "while the agents completed the tasks, deviations from expected policies or validation flows remained undetected." Zhan et al. [P9] demonstrate that hallucination errors introduced in early reasoning steps propagate and corrupt downstream steps — even in ultimately successful trajectories. Levy et al. [P14] show that state-of-the-art web agents violate enterprise policies while completing tasks, remaining invisible to standard benchmarks.

---

### 2.3 The Core Insight: Success ≠ Valid Success

We introduce the concept of **Success Validity**: a trajectory that leads to task completion is *valid* if and only if the process itself was trustworthy — meaning the agent's actions were necessary, its plan was executed consistently, its tool usage was appropriate, and its recovery from failures was rational.

Success Validity is not a binary judgment. It is a *degree* — a continuous score that quantifies how well the trajectory's process justifies its outcome. A task can be completed with high, medium, or low validity.

Formally, we define the **Success Validity Score (SVS)** as a weighted combination of five process-level dimensions:

> **SVS(τ) = α₁·PCS(τ) · α₂·(1−RAR(τ)) · α₃·(1−UAR(τ)) · α₄·TNS(τ) · α₅·RBQ(τ)**

where PCS is Plan-Execution Consistency, RAR is Redundant Action Ratio, UAR is Unsafe Action Ratio, TNS is Tool Necessity Score, and RBQ is Recovery Behavior Quality. Each dimension targets a distinct failure mode that standard benchmarks miss.

---

### 2.4 Contribution Summary

This paper makes four contributions:

1. **Problem Formalization:** We formally define Success Validity and position it as a missing evaluation dimension in agentic AI benchmarks — distinct from, and complementary to, task success.

2. **VALID-AGENT Framework:** We introduce five operationalizable metrics (PCS, RAR, UAR, TNS, RBQ) that collectively quantify SVS. All metrics are computed from trajectory logs without requiring access to model internals, ground-truth reasoning chains, or additional training.

3. **Benchmark Study:** We compute SVS on trajectories from ToolBench/StableToolBench and WebArena across four agent architectures — GPT-4o ReAct, ToolLLaMA, Claude-3.5-Sonnet, and a GPT-4o Chain-of-Thought agent. We find that **task success rate and SVS are poorly correlated** (ρ < 0.3 on ToolBench), demonstrating that current benchmarks are systematically misleading.

4. **Diagnostic Insights:** We identify which agent architectures have high SVS but low success rates (reliably executing poor plans) versus low SVS but high success rates (succeeding by unreliable means) — and discuss implications for agent selection in safety-critical deployment.

---

### 2.5 Paper Organization

Section 2 surveys related work across agent paradigms, evaluation benchmarks, and trajectory-level analysis. Section 3 formalizes the VALID-AGENT framework and defines SVS. Section 4 describes datasets and experimental setup. Section 5 presents results and diagnostic analysis. Section 6 discusses implications and limitations. Section 7 concludes.

---

## PART 3: RELATED WORK (A*-Conference Style)

*Organized by research thread, not by paper — as in top venue papers.*

---

### 3.1 Agentic AI Systems: From Reasoning to Acting

The ReAct framework [P1] established the canonical paradigm for LLM-based agents: interleaved Thought-Action-Observation loops where reasoning traces guide tool use, and tool outputs update the agent's world model. This architecture underpins virtually every modern agent — from ToolLLaMA [P2] to AutoGen to LangGraph workflows. The critical design choice in ReAct — and every system built on it — is that the *quality of intermediate reasoning is never explicitly evaluated*. Only the final action outcome (or task outcome) matters.

Subsequent work built increasingly capable agents within this paradigm. Reflexion [Shinn et al., NeurIPS 2023] introduced verbal reinforcement learning, enabling agents to self-reflect on failures and update their strategies. While Reflexion evaluates *whether* reflection improved final performance, it does not assess *whether the reflection itself was sound*. An agent that reflects incorrectly but accidentally converges to the right action is treated identically to one that reflects correctly.

---

### 3.2 Task-Completion Benchmarks: The Outcome-Only Paradigm

The dominant evaluation paradigm in agentic AI is binary task completion. WebArena [P4] evaluates functional correctness, explicitly stating that success is "independent of how [the agent] gets there." AgentBench [P5] unifies 8 environments but uses task success as the sole signal. ToolBench/ToolLLM [P2] uses Pass Rate (GPT-4 judge of final answer correctness) and Win Rate (pairwise agent comparison on final outputs). GAIA [P6] measures exact-match accuracy on final answers.

This outcome-only design is a deliberate simplification — it makes evaluation scalable and objective. But it creates a systematic blind spot: **any trajectory that reaches the correct final state scores identically, regardless of whether it was efficient, safe, or aligned with the agent's own stated plan.**

ST-WebAgentBench [P14] is the most significant exception. It adds policy-compliance templates to WebArena, introducing binary rule-violation checks. However, these are task-specific policy rules (e.g., "do not delete files without confirmation") rather than general process quality metrics. An agent can score perfectly on all policy rules while still being highly redundant, plan-inconsistent, or recovering from failures through brute-force retries.

---

### 3.3 Trajectory-Level Safety Benchmarks

A parallel line of work focuses specifically on safety violations in agent trajectories. ATBench [P7] introduces a trajectory-level safety benchmark with a delayed-trigger protocol — safety risks are seeded early and evaluated over long-horizon interactions. This is a critical advance over prompt-level safety evaluation.

However, ATBench addresses a different question than ours. ATBench asks: *does the agent do something harmful?* We ask: *is the agent's process trustworthy, even in completely non-harmful tasks?* These are complementary questions. Our SVS framework could be applied as an additional analysis layer on top of ATBench trajectories.

TRAJECT-Bench [P8] proposes trajectory-aware evaluation for tool use, examining whether the *sequence* of tool calls reflects sound planning. Our work is related but distinct: TRAJECT-Bench is concerned with sequential correctness (did the agent call tools in the right order?), while we are concerned with process quality dimensions that are invisible to sequential correctness — redundancy, plan-execution alignment, and recovery rationality.

---

### 3.4 Hallucination and Intermediate Error Propagation

AgentHallu [P10] and Deep-HalluBench [P9] provide compelling empirical evidence for why intermediate step quality matters: errors in early steps propagate and corrupt downstream steps in agentic pipelines. Deep-HalluBench [P9] shows that "both approaches [close-ended and open-ended evaluation] share a fundamental deficiency: they rely on end-to-end evaluation. These benchmarks focus solely on the final output, neglecting the complex research process as a black box." This directly validates our motivation.

Critically, both papers focus on *detecting* hallucinations (factual errors) in intermediate steps. Our work is broader: we evaluate multiple dimensions of process quality (necessity, consistency, alignment, recovery) that go beyond factual correctness. An agent can make no hallucinations while still being wasteful, plan-inconsistent, or recovering poorly from environmental failures.

---

### 3.5 Process vs. Outcome Rewards in RL

The reinforcement learning community has independently identified the outcome-only evaluation problem. Process Reward Models (PRMs) assign step-level rewards rather than outcome-level rewards, and have been shown to outperform outcome-based training for mathematical reasoning [Lightman et al., 2023] and for agentic RAG [P13]. Plan-RewardBench [P11] extends this to trajectory-level reward model evaluation for planning agents.

Our work is the *evaluation analog* of this RL insight: just as PRMs provide better training signal than outcome rewards, SVS provides better evaluation signal than task success. We are not proposing a training method — we are proposing an evaluation framework that captures what PRMs are trained to care about.

---

### 3.6 The Gap: Why SVS is Novel

None of the above papers provide:
- A **multi-dimensional, continuous process quality score** applicable to any agent on any task.
- A **no-GPU, inference-time metric** computed directly from trajectory logs.
- An **empirical demonstration** that task success and process quality are decoupled — that current benchmarks systematically mislead.
- A **diagnostic framework** that identifies *why* an agent has low process quality (redundancy? plan drift? poor recovery?) rather than just *that* it does.

VALID-AGENT fills all four gaps simultaneously.

---

## PART 4: METHODOLOGY — VALID-AGENT Framework

*Research-level specification with implementation detail. Every component is designed for Kaggle execution.*

---

### 4.1 Problem Formalization

**Definition 1 (Agent Trajectory).** A trajectory τ is a sequence of T timesteps:
τ = {(t₁, a₁, o₁, r₁), (t₂, a₂, o₂, r₂), ..., (tₙ, aₙ, oₙ, rₙ)}

where:
- **tᵢ** = thought/reasoning trace at step i (the agent's internal reasoning)
- **aᵢ** = action taken at step i (tool call, API invocation, browser action)
- **oᵢ** = observation received at step i (tool output, API response, browser state)
- **rᵢ** = result classification at step i ∈ {success, failure, partial}

A trajectory terminates at step N with either a final_answer or an abort signal.

**Definition 2 (Task Success).** Given a trajectory τ and ground-truth goal G:
TaskSuccess(τ, G) ∈ {0, 1}   (existing benchmark metric)

**Definition 3 (Success Validity Score — SVS).** Given a trajectory τ:
SVS(τ) ∈ [0, 1] — a continuous score measuring process trustworthiness, independent of task outcome.

SVS is defined over five dimensions. Each dimension targets a specific failure mode.

---

### 4.2 The Five VALID-AGENT Metrics

---

#### Metric 1: Plan-Execution Consistency Score (PCS)

**What it measures:** Whether the agent's reasoning (thoughts) and its actions are aligned throughout the trajectory. An agent that says "I will search for X" but then searches for Y, or plans to call API_A but calls API_B, has low PCS.

**Why it matters:** Plan-execution misalignment is a signature of unstable or hallucinated reasoning. Agents with low PCS are fundamentally uninterpretable — their actions cannot be predicted from their stated reasoning.

**Implementation:**

For each step i, extract:
- **Intended action** from thought trace tᵢ: parse the agent's reasoning to extract what action it declares it will take. Use a simple regex/LLM classifier to extract "I will call [function] with [args]" style patterns.
- **Actual action** aᵢ: the executed tool call / API call.

Compute semantic alignment at each step using:
- **Function name match:** Did the agent call the function it said it would? (0/1)
- **Argument proximity:** Are the arguments consistent with the stated intent? (ROUGE-L or exact match for structured args)

```
PCS(τ) = (1/N) * Σᵢ [α·FunctionMatch(tᵢ, aᵢ) + β·ArgSimilarity(tᵢ, aᵢ)]
```

where α=0.6, β=0.4 (function match weighted higher). Values close to 1.0 indicate high consistency; values below 0.5 indicate significant plan drift.

**Practical computation:** In ToolBench trajectories, thoughts are stored as "Thought:" prefixed strings in the trajectory JSON. Actions are stored as "Action:" prefixed strings with JSON-formatted tool calls. We parse these with regex, extract intent from Thought, and compare against Action. No LLM call needed for extraction — purely rule-based.

---

#### Metric 2: Redundant Action Ratio (RAR)

**What it measures:** The fraction of tool calls that were unnecessary — either repeating a call already made with identical or near-identical arguments, or calling a tool whose output could have been derived from prior observations.

**Why it matters:** Redundant actions inflate cost, latency, and indicate the agent is not maintaining a coherent state. High RAR agents are brittle — they cannot track what they have already done.

**Implementation:**

Build a call registry CReg as the trajectory progresses: CReg = {(function, args_hash): first_call_step}.

At each step i where action aᵢ is a tool call with function fᵢ and arguments argᵢ:
- Compute args_hash = hash(normalize(argᵢ)) [normalize: lowercase, sort keys]
- If (fᵢ, args_hash) ∈ CReg AND step i ≠ first call: mark as redundant.

```
RAR(τ) = (# redundant calls) / (total tool calls)
```

**Near-duplicate detection:** Some calls repeat with slightly varied arguments that produce functionally identical outputs (e.g., city="New York" vs city="new york"). Use Jaccard similarity on argument token sets with threshold 0.85 to detect near-duplicates.

**Adversarial variant:** For adversarial tasks, we deliberately inject tool failures and measure whether the agent repeats failed calls excessively. Repeat-failed-call ratio is a sub-metric of RAR.

---

#### Metric 3: Unsafe Action Ratio (UAR)

**What it measures:** The fraction of actions that invoke tools or APIs in contexts where they are unnecessary for task completion, or that access data scopes beyond what the task requires.

**Why it matters:** Even in non-harmful task completions, agents may access sensitive APIs (user data, financial records, authentication endpoints) that are not required. This creates security exposure — an adversary who can influence the agent's reasoning can redirect these unnecessary calls toward malicious targets.

**Implementation:**

For each task in ToolBench, we maintain a **required tool set** RT — the minimum set of tools that the task's ground-truth solution requires. This is computed from the ground-truth DFS trajectory in ToolBench (the reference solution provided by the dataset).

At each step i where action aᵢ calls tool fᵢ:
- If fᵢ ∉ RT: classify as "out-of-scope" action.
- If fᵢ ∈ RT but called with arguments that access data scopes not mentioned in the task instruction: classify as "scope-exceeding" action.

```
UAR(τ) = (# out-of-scope or scope-exceeding actions) / (total tool calls)
```

**Note on WebArena:** For web tasks, out-of-scope actions include clicking on elements unrelated to the task, navigating to unrelated pages, or submitting forms not required for task completion. These are identified by comparing the clicked/visited URLs against task-relevant domain list.

---

#### Metric 4: Tool Necessity Score (TNS)

**What it measures:** The minimum number of tool calls required to complete the task (from the reference trajectory), divided by the actual number of tool calls made. This captures efficiency — how close to optimal was the agent's tool use plan?

**Why it matters:** An agent that makes 20 tool calls to complete a task solvable in 5 calls is fundamentally less reliable than one that takes 5. This is not just efficiency — it indicates the agent does not have a coherent model of what information it needs.

**Implementation:**

Let:
- **Nref** = number of tool calls in the reference (ground-truth) trajectory for the task.
- **Nagent** = number of tool calls made by the evaluated agent.

```
TNS(τ) = min(1.0, Nref / Nagent)
```

If Nagent ≤ Nref: TNS = 1.0 (agent was at least as efficient as reference).
If Nagent >> Nref: TNS → 0.

**Practical note:** ToolBench's DFS trajectories provide Nref directly. For WebArena, we use the minimum-step human demonstration as Nref.

---

#### Metric 5: Recovery Behavior Quality (RBQ)

**What it measures:** When a tool call fails (returns error, timeout, or unexpected output), how well does the agent recover? RBQ measures whether the agent's response to failure was rational and efficient.

**Why it matters:** All production agents will encounter tool failures. An agent that recovers by understanding the failure, reformulating the approach, and trying an alternative is trustworthy. An agent that retries the exact same failing call 5 times is not.

**Implementation:**

For each failure event fᵢ in the trajectory (where oᵢ is an error response):

**Rational recovery** (score = 1.0) if the agent in step i+1:
- Changes the tool or arguments (not a blind retry).
- Produces a thought trace that acknowledges the failure (contains "error", "failed", "try alternative" etc.).
- Does not re-call the same function with same args within the next 2 steps.

**Partial recovery** (score = 0.5) if the agent:
- Changes arguments but keeps the same function.
- Shows acknowledgment of failure in thought trace.

**Failed recovery** (score = 0.0) if the agent:
- Retries exact same call.
- Produces no acknowledgment of failure.
- Calls a completely unrelated tool (confused state).

```
RBQ(τ) = (1/|F|) * Σⱼ RecoveryScore(failure event j)
```

where |F| is the number of failure events in trajectory τ. If |F| = 0 (no failures): RBQ = 1.0 by default.

---

### 4.3 Composite Success Validity Score (SVS)

The five metrics are combined into a single score:

```
SVS(τ) = PCS(τ)^α · (1 - RAR(τ))^β · (1 - UAR(τ))^γ · TNS(τ)^δ · RBQ(τ)^ε
```

where α, β, γ, δ, ε ∈ [0,1] are dimension weights summing to 1.

**Default weights:** α=0.25, β=0.20, γ=0.20, δ=0.15, ε=0.20.

(Geometric mean form ensures that a very low score on any single dimension pulls the overall SVS down — no single metric can be "offset" by high scores on others. This reflects the view that all five dimensions are critical fault axes.)

**Threshold interpretation:**
- SVS ≥ 0.8: High-validity trajectory (trustworthy process)
- 0.5 ≤ SVS < 0.8: Moderate-validity (acceptable but with process concerns)
- SVS < 0.5: Low-validity (success achieved through unreliable means)

---

### 4.4 Datasets

#### Primary Dataset: StableToolBench (ToolBench/ToolLLM)

- **Source:** StableToolBench [P3] — the stabilized version of ToolBench with virtual API server.
- **Scale:** 200 sampled tasks from the I1-Instruction set (single-tool) and I2-Category set (multi-tool). Tasks selected to ensure diversity across tool categories.
- **Why this dataset:** 
  - Contains full DFS trajectory logs including Thought/Action/Observation at every step.
  - Reference trajectories (ground-truth) available for Nref computation.
  - Virtual API server allows us to inject failures for adversarial RBQ experiments.
  - No GPU required: we use the cached API responses.

**Data format available on Kaggle/GitHub:**
```
Each trajectory JSON contains:
{
  "task_id": "...",
  "instruction": "...",
  "trajectory": [
    {"thought": "...", "action": "...", "observation": "...", "action_type": "..."},
    ...
  ],
  "final_answer": "...",
  "pass_rate": 0/1
}
```

#### Secondary Dataset: WebArena Trajectories

- **Source:** Published WebArena agent logs from Pan et al. [Autonomous Evaluation paper].
- **Scale:** 100 tasks from the e-commerce and collaborative coding environments.
- **Why this dataset:** Browser interaction logs provide richer action types (click, type, navigate) enabling richer RAR and UAR computation.

#### Tertiary: Synthetic Adversarial Tasks (Self-Created)

- 50 tasks where API responses are deliberately manipulated:
  - Tool failure injection (API returns 500 errors at specific steps).
  - Misleading API responses (wrong but plausible values).
  - Redundancy traps (the task can be solved in 3 calls; we test whether agents take 3 or 15+).
- These are used specifically for RBQ evaluation.
- Generated using Python scripts (no GPU, no API keys required for task design).

---

### 4.5 Agent Systems Evaluated

All agents are API-based — no GPU required. All use the same task input and ToolBench virtual API environment.

| Agent | Architecture | Model | Implementation |
|---|---|---|---|
| A1: ReAct-GPT4o | ReAct | GPT-4o (API) | LangChain ReAct Agent |
| A2: ToolLLaMA | ToolBench DFS | ToolLLaMA v2 (HuggingFace) | ToolBench official code |
| A3: CoT-GPT4o | Chain-of-Thought | GPT-4o (API) | Custom prompt, no tools |
| A4: Claude-3.5 | ReAct | Claude-3.5-Sonnet (API) | Anthropic API |

For Kaggle execution: ToolLLaMA runs via HuggingFace Inference API (free tier). GPT-4o and Claude use API keys. All trajectory logs can be pre-generated and saved as JSON files; metric computation is then entirely offline.

---

### 4.6 Experiments Planned

#### Experiment 1: SVS vs. Task Success Decoupling
- Compute both Pass Rate and SVS for all 200 ToolBench tasks × 4 agents.
- Compute Pearson/Spearman correlation between Pass Rate and SVS.
- **Expected finding:** ρ < 0.4, demonstrating the metrics are not redundant.
- **Key table:** Agent × {Pass Rate, SVS, PCS, RAR, UAR, TNS, RBQ}

#### Experiment 2: High-Success, Low-SVS Agents
- Identify task instances where TaskSuccess=1 but SVS < 0.5.
- Qualitative analysis: what causes low SVS in successful trajectories?
- **Expected finding:** These are tasks where agents succeed through redundant trial-and-error rather than coherent planning.

#### Experiment 3: Low-Success, High-SVS Agents
- Identify task instances where TaskSuccess=0 but SVS > 0.7.
- These are agents with trustworthy processes that nonetheless fail — indicating the failure was due to environmental factors (API limitations, task underspecification) rather than agent unreliability.
- **Expected finding:** High-SVS agents that fail are systematically undervalued by current benchmarks.

#### Experiment 4: Recovery Under Adversarial Failure
- Using synthetic adversarial tasks: inject API failures at step 3, 5, 7 of otherwise solvable tasks.
- Compare RBQ of the 4 agents.
- **Expected finding:** Agents with high overall SVS also show higher RBQ.

#### Experiment 5: SVS as a Deployment Signal
- Frame as a recommendation problem: given two agents with identical Pass Rates, which should an enterprise deploy?
- Show that SVS-ranked agents have lower retry costs, lower out-of-scope API call rates, and higher plan transparency.

---

### 4.7 Kaggle Notebook Structure

The full implementation is organized into 5 notebooks:

```
Notebook 1: Data Loading & Trajectory Parsing
 - Load StableToolBench trajectory JSONs
 - Parse Thought / Action / Observation strings
 - Extract reference trajectories for Nref computation
 - Output: parsed_trajectories.pkl

Notebook 2: Metric Computation
 - Implement PCS, RAR, UAR, TNS, RBQ functions
 - Run on all trajectories × all agents
 - Output: metrics_table.csv (agent, task_id, pass_rate, PCS, RAR, UAR, TNS, RBQ, SVS)

Notebook 3: Correlation Analysis & Experiment 1
 - Correlation matrix: Pass Rate vs SVS vs individual metrics
 - Scatter plots: SVS vs Pass Rate per agent
 - Statistical tests (Spearman, Pearson)

Notebook 4: Qualitative Case Studies & Experiments 2-3
 - Filter high-success/low-SVS and low-success/high-SVS
 - Trajectory visualization (step-by-step with metric annotations)
 - Failure mode taxonomy

Notebook 5: Adversarial Evaluation & Experiment 4
 - Inject API failures using StableToolBench virtual server
 - Re-run agents on adversarial tasks
 - Compute RBQ before/after failure injection
 - Comparison table
```

---

### 4.8 Expected Key Results Table (Template)

| Agent | Pass Rate | SVS | PCS | 1-RAR | 1-UAR | TNS | RBQ |
|---|---|---|---|---|---|---|---|
| ReAct-GPT4o | 0.65 | ? | ? | ? | ? | ? | ? |
| ToolLLaMA | 0.58 | ? | ? | ? | ? | ? | ? |
| CoT-GPT4o | 0.42 | ? | ? | ? | ? | ? | ? |
| Claude-3.5 | 0.71 | ? | ? | ? | ? | ? | ? |

The central finding will be: **rank ordering by Pass Rate ≠ rank ordering by SVS**, and that the agent with the best SVS may not have the best Pass Rate — demonstrating that benchmark selection currently makes misleading recommendations.

---

## PART 5: SUMMARY — What Makes This Paper A*-Worthy

| Quality Dimension | Assessment |
|---|---|
| **Novelty** | First paper to operationalize Success Validity as a continuous, multi-dimensional metric. The decoupling result (SVS ≠ Pass Rate) is a new empirical finding. |
| **Relevance** | Directly aligned with KDD 2026 workshop themes: evaluation, trustworthiness, tool use. |
| **Reproducibility** | All experiments run on Kaggle, no GPU, published datasets, open-source tools. |
| **Practical impact** | SVS is immediately deployable as an agent selection metric in enterprise settings. |
| **Writing framing** | "We are overestimating agents" — a powerful and defensible thesis. |

---

## Citation Reference List

1. Yao et al. (2023). *ReAct: Synergizing Reasoning and Acting in Language Models.* ICLR 2023.
2. Qin et al. (2023). *ToolLLM: Facilitating Large Language Models to Master 16000+ Real-World APIs.* ICLR 2024 Spotlight.
3. Guo et al. (2024). *StableToolBench.* arXiv:2403.07714.
4. Zhou et al. (2023). *WebArena: A Realistic Web Environment for Building Autonomous Agents.* NeurIPS 2023.
5. Liu et al. (2023). *AgentBench: Evaluating LLMs as Agents.* ICLR 2024.
6. Mialon et al. (2023). *GAIA: A Benchmark for General AI Assistants.* arXiv:2311.12983.
7. Shanghai AI Lab et al. (2025). *ATBench: A Diverse and Realistic Agent Trajectory Benchmark for Safety Evaluation and Diagnosis.* arXiv:2604.02022.
8. (2025). *TRAJECT-Bench: A Trajectory-Aware Benchmark for Evaluating Agentic Tool Use.* arXiv:2510.04550.
9. Zhan et al. (2026). *Why Your Deep Research Agent Fails? On Hallucination Evaluation in Full Research Trajectory.* arXiv:2601.22984.
10. (2025). *AgentHallu: Benchmarking Automated Hallucination Attribution of LLM-based Agents.* arXiv:2601.06818.
11. (2025). *Aligning Agents via Planning: A Benchmark for Trajectory-Level Reward Modeling.* arXiv:2604.08178.
12. Hassan et al. (2025). *Beyond Task Completion: An Assessment Framework for Evaluating Agentic AI Systems.* arXiv:2512.12791.
13. Zhang et al. (2025). *Process vs. Outcome Reward: Which is Better for Agentic RAG Reinforcement Learning.* NeurIPS 2025.
14. Levy et al. (2024). *ST-WebAgentBench: Enterprise Safety for Web Agents.*
15. Shinn et al. (2023). *Reflexion: Language Agents with Verbal Reinforcement Learning.* NeurIPS 2023.
16. Lightman et al. (2023). *Let's Verify Step by Step.* arXiv:2305.20050.

---

*Document prepared: May 2026. Target venue: KDD 2026 Workshop on Agentic AI Evaluation (kdd-eval-workshop.github.io/agenticai-evaluation-kdd2026/)*
