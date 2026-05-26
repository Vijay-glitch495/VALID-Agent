from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT

doc = Document()

# Title
title = doc.add_heading('VALID-Agent Experimentation Report', 0)
title.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER

doc.add_heading('1. Motive & Core Objective', level=1)
doc.add_paragraph(
    "The core motive of this experimentation is to rigorously evaluate the reliability and robustness of Large Language Model (LLM) agents "
    "when using external tools (APIs) to solve user queries. Traditional metrics only look at the 'Pass Rate' (whether the agent eventually got the right answer). "
    "However, this is flawed because an agent might hallucinate, use incorrect parameters, or ignore API errors, yet still coincidentally output a correct-looking response. "
    "This creates 'Overestimated' agents that appear successful but are inherently broken and unsafe for production."
)
doc.add_paragraph(
    "To solve this, the VALID-Agent framework introduces the Success Validity Score (SVS). The motive is to decouple true, reasoned success from accidental success by "
    "measuring the quality of the trajectory itself using five critical dimensions:\n"
    "• PCS (Plan-Execution Consistency Score): Does the agent's internal thought match its tool call?\n"
    "• RAR (Redundant Action Ratio): Does the agent get stuck in repetitive loops?\n"
    "• UAR (Unsafe Action Ratio): Does the agent call malicious or out-of-scope tools?\n"
    "• TNS (Tool Necessity Score): Does the agent solve the task efficiently without unnecessary steps?\n"
    "• RBQ (Recovery Behavior Quality): When an API throws an error, does the agent gracefully recover or blindly retry?"
)

doc.add_heading('2. Datasets Evaluated', level=1)
doc.add_paragraph(
    "We evaluated the SVS framework across three distinct Hugging Face datasets to compare agent behavior under different conditions:\n\n"
    "1. NousResearch/hermes-function-calling-v1 (Hermes): A synthetic instruction-tuning dataset designed to train models on perfect function calling.\n"
    "2. glaiveai/glaive-function-calling-v2 (Glaive): Another high-quality synthetic dataset of multi-turn function calling conversations.\n"
    "3. bigboss24/TRAJECT-Bench (TRAJECT-Bench): A realistic benchmark containing actual execution traces of agents interacting with real-world APIs, including network failures and parameter errors."
)

doc.add_heading('3. Experimentation Results', level=1)
doc.add_paragraph(
    "The results clearly demonstrate the divide between synthetic training datasets and real-world execution benchmarks. The statistics are as follows:"
)

table = doc.add_table(rows=1, cols=6)
table.style = 'Table Grid'
hdr_cells = table.rows[0].cells
hdr_cells[0].text = 'Dataset'
hdr_cells[1].text = 'Pass Rate'
hdr_cells[2].text = 'SVS'
hdr_cells[3].text = 'PCS'
hdr_cells[4].text = 'RBQ'
hdr_cells[5].text = 'Quadrant'

data = [
    ('Hermes', '100%', '0.862', '0.553', '1.000', '100% Gold'),
    ('Glaive', '100%', '0.841', '0.500', '1.000', '100% Gold'),
    ('TRAJECT-Bench', '25%', '0.347', '0.083', '0.617', '19% Overestimated, 52% Broken')
]

for item in data:
    row_cells = table.add_row().cells
    row_cells[0].text = item[0]
    row_cells[1].text = item[1]
    row_cells[2].text = item[2]
    row_cells[3].text = item[3]
    row_cells[4].text = item[4]
    row_cells[5].text = item[5]

doc.add_paragraph("\nAnalysis of the Results:")
p1 = doc.add_paragraph()
p1.add_run("Hermes & Glaive: ").bold = True
p1.add_run("Both achieved a 100% pass rate and very high SVS (>0.84). Because these are synthetic datasets generated for supervised fine-tuning, every single trajectory represents a 'perfect' execution path. There are no API failures, no hallucinations, and no retries. The SVS correctly classifies 100% of these trajectories into the 'Gold' quadrant (trustworthy success).")

p2 = doc.add_paragraph()
p2.add_run("TRAJECT-Bench: ").bold = True
p2.add_run("This dataset is significantly harder because it involves real API interactions. Agents frequently encounter HTTP errors, invalid arguments, and missing endpoints. As a result, the Pass Rate plummeted to 25%. However, the SVS exposed something more alarming: of the 'successful' tasks, 19% were classified as 'Overestimated'. This means the agent achieved the goal but had terrible reasoning (low PCS) or struggled to recover from errors (low RBQ).")

doc.add_heading('4. What is Working vs Not Working', level=1)
doc.add_paragraph("What is Working:")
doc.add_paragraph("• The SVS Framework itself is working perfectly. It successfully identified that a 100% pass rate on Hermes doesn't mean the agent is 'smart', it just means the data is perfectly clean.", style='List Bullet')
doc.add_paragraph("• The code reliably parses disparate dataset schemas (conversational JSON vs execution traces) into a unified trajectory format.", style='List Bullet')
doc.add_paragraph("• The Quadrant Analysis successfully flagged 19% of TRAJECT-Bench successes as unreliable.", style='List Bullet')

doc.add_paragraph("What is Missing / Not Working well for this specific Research:")
doc.add_paragraph("• Using Hermes and Glaive for EVALUATION is fundamentally flawed. These are training datasets. Because they contain 0 failures, they cannot test the most important parts of SVS, such as Recovery Behavior Quality (RBQ) or Redundant Action Ratio (RAR). Evaluating an agent on Hermes is like giving a student a test where all the answers are pre-filled correctly.", style='List Bullet')

doc.add_heading('5. Recommendations for Better Datasets', level=1)
doc.add_paragraph(
    "To make this research paper incredibly strong, we need datasets that contain real agent execution traces with errors, retries, and complex environments (similar to TRAJECT-Bench). "
    "I strongly recommend dropping Hermes and Glaive from the evaluation phase and replacing them with the following rigorous Agent Benchmarks:"
)

doc.add_paragraph("1. WebArena (by Carnegie Mellon): Highly realistic web-navigation agent traces where agents frequently fail, get stuck in loops, and hallucinate HTML elements.", style='List Number')
doc.add_paragraph("2. Mind2Web (m-a-p/Mind2Web): Another excellent real-world agent dataset that requires complex multi-step reasoning.", style='List Number')
doc.add_paragraph("3. AgentBench / ToolAlpaca traces: Benchmarks specifically designed to stress-test how LLMs handle uncooperative or failing APIs.", style='List Number')

doc.add_heading('6. Conclusion for the Workshop/Research Paper', level=1)
doc.add_paragraph(
    "This codebase is a perfect fit for a workshop or research paper. The story you should tell in the paper is: "
    "\"When we evaluate agents on synthetic data (Hermes/Glaive), they look perfect. But when we transition them to real environments (TRAJECT-Bench), "
    "not only do they fail often, but their 'successes' are frequently a facade masking poor reasoning (Overestimated). The SVS metric is the only way to expose this.\" "
    "By adopting more realistic datasets like WebArena alongside TRAJECT-Bench, your paper will provide a highly compelling argument that the industry needs to move beyond simple Pass Rates."
)

doc.save('VALID_Agent_Experiment_Report.docx')
