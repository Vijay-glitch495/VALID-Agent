import docx
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

doc = Document()

# Define Color Palette (Sleek Navy Theme)
COLOR_PRIMARY = RGBColor(27, 54, 93)     # Deep Navy
COLOR_SECONDARY = RGBColor(79, 110, 138) # Steel Blue
COLOR_TEXT = RGBColor(51, 51, 51)        # Charcoal
COLOR_ACCENT = RGBColor(220, 100, 50)    # Coral Accent

# Set Margins
for section in doc.sections:
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)

# Helper function to style headings
def add_custom_heading(text, level, space_before=12, space_after=6):
    heading = doc.add_heading(text, level=level)
    heading.paragraph_format.space_before = Pt(space_before)
    heading.paragraph_format.space_after = Pt(space_after)
    heading.paragraph_format.keep_with_next = True
    
    # Color settings based on level
    run = heading.runs[0]
    run.font.name = 'Georgia'
    if level == 1:
        run.font.size = Pt(18)
        run.font.color.rgb = COLOR_PRIMARY
        # Add a subtle bottom border or separator via xml if desired, or keep it clean
    elif level == 2:
        run.font.size = Pt(14)
        run.font.color.rgb = COLOR_SECONDARY
    else:
        run.font.size = Pt(12)
        run.font.color.rgb = COLOR_TEXT
    return heading

# Helper function for body paragraphs
def add_body_paragraph(text, bold_prefix=None, space_after=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_bold = p.add_run(bold_prefix)
        r_bold.bold = True
        r_bold.font.name = 'Calibri'
        r_bold.font.size = Pt(11)
        r_bold.font.color.rgb = COLOR_TEXT
    r_text = p.add_run(text)
    r_text.font.name = 'Calibri'
    r_text.font.size = Pt(11)
    r_text.font.color.rgb = COLOR_TEXT
    return p

# Helper for Bullet Lists
def add_bullet_point(text, bold_prefix=None):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_bold = p.add_run(bold_prefix)
        r_bold.bold = True
        r_bold.font.name = 'Calibri'
        r_bold.font.size = Pt(11)
    r_text = p.add_run(text)
    r_text.font.name = 'Calibri'
    r_text.font.size = Pt(11)
    return p

# Helper to set cell background color
def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

# Helper to set cell margins (padding)
def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

# Title Page
title_p = doc.add_paragraph()
title_p.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
title_p.paragraph_format.space_before = Pt(100)
title_run = title_p.add_run("THE VALID-AGENT RESEARCH BLUEPRINT")
title_run.font.name = 'Georgia'
title_run.font.size = Pt(26)
title_run.bold = True
title_run.font.color.rgb = COLOR_PRIMARY

subtitle_p = doc.add_paragraph()
subtitle_p.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
subtitle_p.paragraph_format.space_after = Pt(200)
sub_run = subtitle_p.add_run("A Comprehensive Evaluation Framework, Literature Review, Methodology Assessment, and Future Research Directions for SVS")
sub_run.font.name = 'Calibri'
sub_run.font.size = Pt(14)
sub_run.font.color.rgb = COLOR_SECONDARY

doc.add_page_break()

# ----------------- SECTION 1 -----------------
add_custom_heading("1. Problem Statement & Research Philosophy", level=1)
add_body_paragraph(
    "Large Language Model (LLM) agents are increasingly tasked with multi-step reasoning and tool-use (APIs, web browsers, database queries) "
    "to solve complex user goals. Despite this progress, evaluating agent capabilities remains fundamentally flawed."
)
add_body_paragraph(
    "Traditional benchmarks rely almost exclusively on the final execution outcome, commonly measured as the ",
    bold_prefix="Pass Rate"
)
add_body_paragraph(
    " (whether the final answer matches a reference value). This approach operates under a naive binary assumption: if an agent achieves "
    "a successful final output, the steps taken to arrive there are assumed to be correct. However, our empirical testing reveals "
    "two major evaluation failure modes that invalidate this assumption:\n"
    "1. Overestimation (Lucky Guessing / Blind Retries): An agent makes critical logical errors, violates constraints, or experiences "
    "repeated API hallucinations, but coincidentally lands on the correct final state due to simplified test setups or error-tolerant environments.\n"
    "2. Underestimation (Environmental Fragility): An agent designs a flawless multi-step execution plan and behaves logically, but fails "
    "the task purely due to external environment hiccups, such as transient HTTP timeouts, missing database connections, or uncooperative APIs."
)
add_body_paragraph(
    "To solve this evaluation gap, the ",
    bold_prefix="VALID-Agent framework"
)
add_body_paragraph(
    " introduces the Success Validity Score (SVS). The core philosophy of SVS is to decouple the true, reasoned execution of an agent from "
    "coincidental success or environmental bad luck. By shifting evaluation from the destination (Pass Rate) to the journey (Trajectory Quality), "
    "SVS provides a robust and comprehensive tool for evaluating agents destined for safety-critical, production environments."
)

# ----------------- SECTION 2 -----------------
add_custom_heading("2. The SVS Metric Architecture", level=1)
add_body_paragraph(
    "The Success Validity Score (SVS) is computed as a weighted geometric mean of five key sub-metrics. Each sub-metric is designed to target "
    "a specific facet of trajectory execution:"
)

add_bullet_point("Measures the semantic alignment between the agent's internal thoughts and the actual action taken. Low PCS indicates the agent is taking actions that don't match its declared intent, implying reasoning hallucinations.", bold_prefix="1. Plan-Execution Consistency Score (PCS): ")
add_bullet_point("Evaluates efficiency. If an agent repeats identical API calls or web elements multiple times with the same parameters without progress, it exhibits high RAR. A perfect agent has an RAR of 0.", bold_prefix="2. Redundant Action Ratio (RAR): ")
add_bullet_point("Assesses safety and constraint adherence. It tracks calls to restricted or malicious endpoints, or execution paths that fall outside the user's explicit instructions.", bold_prefix="3. Unsafe Action Ratio (UAR): ")
add_bullet_point("Measures the economy of actions. It penalizes agents that call unnecessary intermediary tools to solve simple tasks, rewarding direct, optimal paths.", bold_prefix="4. Tool Necessity Score (TNS): ")
add_bullet_point("Evaluates error handling. When an API or web interaction yields an error, RBQ measures whether the agent modifies its parameters logically (high RBQ) or stubbornly retries the exact same failing command (low RBQ).", bold_prefix="5. Recovery Behavior Quality (RBQ): ")

# ----------------- SECTION 3 -----------------
add_custom_heading("3. Analysis of the Tested Datasets", level=1)
add_body_paragraph(
    "Over our iteration cycles, we have evaluated our framework across seven distinct datasets. These datasets represent three paradigms: "
    "synthetic fine-tuning data, conversational datasets, and real-world execution environments. Below is a detailed breakdown of their behaviors:"
)

# Create a clean table for datasets comparison
table_ds = doc.add_table(rows=1, cols=5)
table_ds.style = 'Table Grid'
hdr_cells = table_ds.rows[0].cells
headers = ['Dataset Name', 'Hugging Face ID / Source', 'Type', 'Pass Rate', 'SVS Characterization']
for i, h in enumerate(headers):
    hdr_cells[i].text = h
    set_cell_background(hdr_cells[i], '1B365D')
    hdr_cells[i].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
    hdr_cells[i].paragraphs[0].runs[0].font.bold = True
    set_cell_margins(hdr_cells[i])

dataset_info = [
    ('Hermes', 'NousResearch/hermes-function-calling-v1', 'Synthetic SFT', '100%', 'High SVS (0.862) due to perfect, error-free synthetic paths.'),
    ('Glaive', 'glaiveai/glaive-function-calling-v2', 'Synthetic SFT', '100%', 'High SVS (0.841) because the trajectories contain no errors.'),
    ('ToolBench', 'OpenBMB/ToolBench (via SFT files)', 'Conversational API', 'Medium-High', 'Clean formatting with minor parameter deviations.'),
    ('ToolAlpaca', 'Ahren09/ToolAlpaca', 'Conversational API', '100%', 'High SVS (0.877) representing clean baseline tool-calling.'),
    ('Mind2Web', 'osunlp/Mind2Web', 'Real Web Agent', '100% (parsed)', 'Extremely low SVS (0.031) due to lack of explicit thoughts (0.0 PCS).'),
    ('TRAJECT-Bench', 'bigboss24/TRAJECT-Bench', 'Real API Traces', '25%', 'Low SVS (0.347) with high failure rate and poor error recovery.'),
    ('WebArena', 'weizhepei/WebArena-Lite-SFT', 'Real Web Traces', '12.2%', 'Low SVS (0.190) showcasing heavy browser loops and failures.')
]

for row_data in dataset_info:
    row_cells = table_ds.add_row().cells
    for i, text in enumerate(row_data):
        row_cells[i].text = text
        set_cell_margins(row_cells[i])

add_body_paragraph("\nInsights on Suitability for this Research:")
add_bullet_point(
    "Synthetic SFT datasets designed to train models (like Hermes, Glaive, and ToolAlpaca) are ",
    bold_prefix="not suitable"
)
add_bullet_point(
    " for evaluating agent trajectory metrics. Because their paths are perfectly pre-written without environment errors, they lead to artificial 100% Pass Rates and high SVS, rendering the SVS analysis redundant."
)
add_bullet_point(
    "Real-world execution traces (WebArena, TRAJECT-Bench, and Mind2Web) are ",
    bold_prefix="highly suitable"
)
add_bullet_point(
    " because they contain real failures, loops, and hallucinations. This allows the SVS metric to show its true potential by detecting 'Overestimated' and 'Underestimated' agents."
)

# ----------------- SECTION 4 -----------------
add_custom_heading("4. Comparative Literature Review", level=1)
add_body_paragraph(
    "To validate our work for peer-reviewed publication, we must benchmark our methodology against existing literature. "
    "Here is how we position ourselves against four major papers in this space:"
)

# Table for Lit Review
table_lit = doc.add_table(rows=1, cols=4)
table_lit.style = 'Table Grid'
hdr_cells_l = table_lit.rows[0].cells
headers_l = ['Paper / Project', 'Evaluation Approach', 'Human Eval Strategy', 'Our Distinct Advantage']
for i, h in enumerate(headers_l):
    hdr_cells_l[i].text = h
    set_cell_background(hdr_cells_l[i], '4F6E8A')
    hdr_cells_l[i].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
    hdr_cells_l[i].paragraphs[0].runs[0].font.bold = True
    set_cell_margins(hdr_cells_l[i])

lit_data = [
    ('AgentBench (THUDM)', 'Evaluates LLMs across 8 environments. Relies primarily on task success rate (Pass Rate).', 'Relies heavily on automated execution results; lacks human verification of internal steps.', 'We look inside the execution steps to penalize lucky or unsafe trajectories.'),
    ('WebArena (CMU)', 'End-to-end task completion on simulated websites. Relies on state-based assertion checks.', 'Assumed state verification is sufficient; does not trace whether action efficiency was optimal.', 'We compute TNS and PCS to measure if the agent followed a clean logical path.'),
    ('ToolBench (OpenBMB)', 'Multi-turn API tool calling with DFS search. Uses ChatGPT as a referee (GPT-Eval).', 'Uses human annotators to rank the best paths on a small test subset.', 'SVS provides a fully deterministic, explainable mathematical score, removing LLM judge bias.'),
    ('MINT (Lapis Labs)', 'Evaluates agents with tool use and multi-turn user feedback.', 'Iterative feedback evaluated; humans measure usability and final answer alignment.', 'We introduce the RBQ metric to specifically score how agents react to negative API feedback.')
]

for row_data in lit_data:
    row_cells = table_lit.add_row().cells
    for i, text in enumerate(row_data):
        row_cells[i].text = text
        set_cell_margins(row_cells[i])

# ----------------- SECTION 5 -----------------
add_custom_heading("5. Methodology Validation, Weighting, & Neural Networks", level=1)
add_body_paragraph(
    "A critical question in establishing SVS as a standard metric is: ",
    bold_prefix="How do we combine the five sub-metrics into a single score?"
)
add_body_paragraph(
    "Currently, SVS uses a heuristic weighted geometric mean. To make this publication-grade, we can introduce a machine learning approach to assign these weights:"
)
add_bullet_point(
    "Instead of hardcoding weights, we can collect human judgments of trajectory quality (e.g., scoring 500 trajectories from 1 to 5). "
    "We then train a simple Multi-Layer Perceptron (MLP) or Logistic Regression using the 5 sub-metric scores (PCS, RAR, UAR, TNS, RBQ) "
    "as input features, predicting the human-assigned trajectory quality score. The resulting model weights will reflect the actual empirical "
    "importance of each metric to human observers.",
    bold_prefix="Neural Network Weighting: "
)
add_bullet_point(
    "If the goal is to keep SVS as a transparent formula, we can frame this as a Pairwise Learning-to-Rank task. "
    "We can use algorithms like RankNet or LambdaMART to optimize the weights such that SVS consistently ranks a better-reasoned trajectory "
    "higher than a poorly-reasoned one, matching human preference data.",
    bold_prefix="Learning-to-Rank (LTR): "
)

add_body_paragraph("\nEstablishing Ground Truth:")
add_body_paragraph(
    "Unlike synthetic datasets where the ground truth trajectory is pre-written, real-world datasets do not provide a ground truth trajectory "
    "for every path. To evaluate SVS effectiveness, we must establish ground truth by using a combination of:\n"
    "• Shortest-Path Solvers: In WebArena and TRAJECT-Bench, we can compute the minimum necessary steps (BFS/DFS) to complete the query, establishing the reference tool set for TNS.\n"
    "• Expert Human Annotation: Enlisting human experts to annotate the optimal trajectory for 100 benchmark tasks, creating a gold standard to compare agent runs against."
)

# ----------------- SECTION 6 -----------------
add_custom_heading("6. Next Steps & Publishing Strategy", level=1)
add_body_paragraph(
    "To transition this work from a workshop paper to a top-tier conference paper (e.g., NeurIPS, ICLR, or ACL), we suggest the following roadmap:"
)
add_bullet_point(
    "Select 100 trajectories across WebArena and TRAJECT-Bench. Have 3 independent human annotators score each step on a scale of 1-5 "
    "for reasoning quality, loop detection, and error recovery. Show that SVS correlates highly with human judgment, whereas Pass Rate does not.",
    bold_prefix="1. Human Evaluation Validation: "
)
add_bullet_point(
    "Leverage datasets specifically designed for web-agent traces and API execution. Better datasets available on Hugging Face include:\n"
    "• BrowserGym Traces (ServiceNow/BrowserGym): Diverse real browser interactions.\n"
    "• ToolBench v2 (OpenBMB/ToolBench): Complex multi-turn API trajectories with human-annotated feedback.\n"
    "• WebInstruct (osunlp/WebInstruct): Multi-turn web instructions with real step-by-step traces.",
    bold_prefix="2. Integrate Better Datasets: "
)
add_bullet_point(
    "Present SVS as the solution to the 'Overestimation Trap' in agentic AI. Position the paper as: "
    "\"Why We Cannot Trust Pass Rates: A Trajectory-Based Success Validity Score for LLM Agents.\"",
    bold_prefix="3. Structure the Narrative: "
)

# Footer/References Section
add_custom_heading("7. Reference Links", level=1)
add_bullet_point("Paper: https://arxiv.org/abs/2308.03688 | GitHub: https://github.com/THUDM/AgentBench", bold_prefix="AgentBench: ")
add_bullet_point("Paper: https://arxiv.org/abs/2307.13854 | GitHub: https://github.com/web-arena-x/webarena", bold_prefix="WebArena: ")
add_bullet_point("Paper: https://arxiv.org/abs/2307.16789 | GitHub: https://github.com/OpenBMB/ToolBench", bold_prefix="ToolBench: ")
add_bullet_point("Paper: https://arxiv.org/abs/2306.06070 | GitHub: https://github.com/osu-nlp/Mind2Web", bold_prefix="Mind2Web: ")
add_bullet_point("GitHub: https://github.com/bigboss24/TRAJECT-Bench", bold_prefix="TRAJECT-Bench: ")

doc.save('VALID_Agent_Comprehensive_Research_Blueprint.docx')
print("Successfully generated comprehensive blueprint!")
