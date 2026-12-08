"""Write reports/prompts-all-arms.md: the prompt of every arm, assembled from the constants the runs used.

  python -m experiment.fraudus.prompts_doc

No model is called and no filing is read. Placeholders in braces stand for what each case fills in.
"""
import json

from ..docfinqa import pilot as dq
from ..edinet import llm
from . import audit_agent as aa      # importing it switches pilot to the original filings (MARKS_FULL)
from . import pilot

OUT = "reports/prompts-all-arms.md"
T = "{t}"                            # target fiscal year
FMT = pilot.FORMAT.format(t=T)
TASK = pilot.TASK.format(t=T)
FILES = "FY{t-4}.txt, FY{t-3}.txt, FY{t-2}.txt, FY{t-1}.txt, FY{t}.txt"


def block(text):
    return "```text\n" + text + "\n```\n"


def flags(f):
    return "`" + " ".join(x if x else '""' for x in f) + "`"


def pilot_arms():
    lc = FMT[0].lower() + FMT[1:]
    docs5 = "\n\n".join(f'<report file="FY{{{y}}}.txt">\n[full text of that annual report]\n</report>'
                        for y in ("t-4", "t-3", "t-2", "t-1", "t"))
    return [
        ("single_1y", "one call, no tools; the year-T report is pasted into the prompt", llm.OFFLINE,
         pilot.P_1Y.format(t=T, docs="[full text of the fiscal-{t} annual report]", task=TASK, fmt=FMT)),
        ("single_5y", "one call, no tools; the five reports are pasted into the prompt. If they do not fit, a "
         "sentence saying how many were left out is put in front (see pilot.build_prompt)", llm.OFFLINE,
         pilot.P_5Y.format(y0="{t-4}", t=T, docs=docs5, task=TASK, fmt=FMT)),
        ("agent_5y", "one agent session; the five reports are files it reads with Grep/Read; python3 allowed",
         dq.AGENT_FLAGS, pilot.P_AGENT.format(y0="{t-4}", t=T, files=FILES, ext="", task=TASK, fmt=lc)),
        ("agent_ext", "as agent_5y, plus three peer companies' reports in peers/", dq.AGENT_FLAGS,
         pilot.P_AGENT.format(y0="{t-4}", t=T, files=FILES, task=TASK, fmt=lc,
                              ext=pilot.P_EXT.format(t1="{t-1}", t=T, peers="{peer file names}"))),
        ("agent_v2", "as agent_5y, with a six-step checklist written into the one prompt", dq.AGENT_FLAGS,
         pilot.P_V2.format(y0="{t-4}", t=T, files=FILES, task=TASK, fmt=lc)),
        ("name_only", "one call, no tools, no filings; {name} is the company name in the header of the original "
         "fiscal-{t} filing (pilot.company_name)", llm.OFFLINE, pilot.P_NAME.format(name="{name}", t=T)),
    ]


def audit_steps():
    ctx = aa.CONTEXT.format(y0="{t-4}", t=T, files=FILES, marks=pilot.MARKS_FULL)
    role = aa.ROLE.format(t=T)
    s8_keys = {"red_flags": "a short list of the most important warning signs you found, possibly empty",
               "reasoning": "brief",
               "prob": "a number between 0 and 1 with two decimals: your probability that the fiscal-{t} "
                       "statements were fraudulently misstated".replace("{t}", "{{t}}")}
    base = ("company_profile (S1 answer), expectations (S2), comparison (S4), the ratio table computed by the "
            "program from S3, and segments / industry_specific / changed_prior_year_figures (S3)")
    tests = "risk_factors, hypotheses and revenue_rebuttal (S5), and all S6 answers"
    steps = [
        ("S1", "understand the company", True, None, aa.S1, aa.S1_KEYS),
        ("S2", "write expectations", False, "company_profile (S1 answer)", aa.S2.format(y0="{t-4}", t=T),
         aa.S2_KEYS),
        ("S3", "extract figures", True, None, aa.S3.format(y0="{t-4}", t=T, fields=", ".join(aa.FIELDS)),
         aa.S3_KEYS),
        ("S4", "compare with expectations", False, "company_profile (S1) and expectations (S2)",
         aa.S4.format(table="{ratio table computed by the program from the S3 figures}\n\n"
                            "{segments, industry_specific, changed_prior_year_figures from S3}"), aa.S4_KEYS),
        ("S5", "fraud brainstorming and risk factors", True, base, aa.S5.format(t=T), aa.S5_KEYS),
        ("S7", "revise the assessment", False, base + "; plus " + tests, aa.S7.format(n=aa.MAX_FURTHER),
         aa.S7_KEYS),
        ("S8", "overall evaluation (must Grep or Read at least once)", True,
         base + "; plus " + tests + " (including the S6 tests of S7's further hypotheses) and revision "
         "(S7 contradictions)", aa.S8.format(t=T), s8_keys),
    ]
    out = []
    for name, what, files, notes, body, keys in steps:
        p = (ctx if files else "") + role + (aa.NOTES.format(notes="{" + notes + "}") if notes else "") + body + \
            aa.JSON_END.format(keys=aa.keys_text(keys))
        out.append((name, what, files, p))
    s6 = []
    for area, proc in aa.PROCEDURES.items():
        p = ctx + role + aa.NOTES.format(notes="{" + base + "}") + \
            aa.S6.format(hypothesis="{one hypothesis from S5 (or S7), as JSON}", procedure=proc) + \
            aa.JSON_END.format(keys=aa.keys_text(aa.S6_KEYS))
        s6.append((area, p))
    return out, s6


def main():
    L = ["# Prompts of every arm (U.S. fraud pilot)\n",
         "Generated by `python -m experiment.fraudus.prompts_doc` from the constants in "
         "`experiment/fraudus/pilot.py` and `experiment/fraudus/audit_agent.py` (no model called). "
         "Words in braces, such as `{t}` and `{name}`, are filled in per case.\n",
         "Every call: `claude -p --model " + pilot.MODEL + " --system-prompt \"" + llm.SYSTEM + "\"`, plus the tool "
         "flags given for each arm below.\n",
         "Results reported in this project come from the original SEC filings (`results/fraudus/pilot_full/`: "
         "single_5y, agent_5y, name_only, agent_audit). The earlier run on the processed text "
         "(`results/fraudus/pilot/`: single_1y, single_5y, agent_5y, agent_ext, agent_v2) used the same prompts "
         "except one clause on how the files are laid out:\n",
         "- processed text: `" + pilot.MARKS_CORPUS + "`",
         "- original filings (shown below): `" + pilot.MARKS_FULL + "`\n",
         "## Shared pieces\n", "TASK (used by single_1y, single_5y, agent_5y, agent_ext, agent_v2):\n", block(TASK),
         "FORMAT (the same arms; in the agent arms it follows \"When you are done, \" with a lower-case first "
         "letter):\n", block(FMT)]
    for i, (arm, how, f, p) in enumerate(pilot_arms(), 1):
        L += [f"## {i}. {arm}\n", f"How it runs: {how}.\n", f"Tool flags: {flags(f)}\n", block(p)]
    steps, s6 = audit_steps()
    L += ["## 7. agent_audit (step-by-step audit agent, version 3)\n",
          "Each step is a separate call. Steps marked \"reads files\" get the five reports as files and the agent "
          f"tool flags {flags(dq.AGENT_FLAGS)}; the others get no files and {flags(llm.OFFLINE)}. "
          "If the code rejects an answer, the same prompt is sent once more with this sentence added at the "
          "end: `Your previous answer was rejected: {reason}. Answer again.` The `<notes>` hold the earlier "
          "steps' answers as JSON; what goes in is described in braces.\n",
          "Order: S1 → S2 → S3 → (program computes ratios) → S4 → S5 → S6 once per hypothesis (at most "
          f"{aa.MAX_TESTS}) → S7 → S6 once per further hypothesis (at most {aa.MAX_FURTHER}) → S8.\n"]
    for name, what, files, p in steps:
        if name == "S7":
            L += ["### S6 test one hypothesis (reads files)\n",
                  "The prompt is the same for every hypothesis except the procedure paragraph, which depends on "
                  "the hypothesis's area. Shown in full for the area `revenue`; for the other areas only the "
                  "procedure paragraph is given.\n", block(s6[0][1])]
            for area, proc in aa.PROCEDURES.items():
                if area != s6[0][0]:
                    L += [f"Procedure paragraph for area `{area}`:\n", block(proc)]
        L += [f"### {name} {what}" + (" (reads files)" if files and name != "S8" else "") + "\n", block(p)]
    open(OUT, "w", encoding="utf-8").write("\n".join(L))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
