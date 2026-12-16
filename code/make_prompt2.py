"""Write the one shared zero-shot instruction (with the full label lists) for every zero-shot arm
of case study 2 (Claude Sonnet/Opus and the qwen3.5 base), plus the JSON schema.

Usage: python3 -I make_prompt2.py <labels.json> <out_dir>
Writes prompt_system.txt, output_schema.json.
"""
import json
import pathlib
import sys

HEAD = """You code medical device adverse event reports for a device manufacturer's complaint-handling team.

Read the event description and choose exactly one label for each of the four fields below, using only the labels listed. Trade secrets in the text are masked as (b)(4) and personal or medical details as (b)(6).

- event_type: the most serious outcome reported (Death, Injury, Malfunction, or Other).
- device_problem: the FDA device problem that best describes what went wrong with the device. If none of the listed problems fits, choose "Other device problem".
- patient_problem: the FDA patient problem that best describes the effect on the patient. If none fits, choose "Other patient problem".
- specialty: the medical specialty review panel of the device involved. Choose "Unknown" if it cannot be told.

Answer with JSON only, in this form:
{"event_type": "<event type>", "device_problem": "<device problem>", "patient_problem": "<patient problem>", "specialty": "<specialty>"}
"""

NAMES = {"event_type": "Event types", "device_problem": "Device problems", "patient_problem": "Patient problems", "specialty": "Specialties"}


def main():
    labels = json.load(open(sys.argv[1], encoding="utf-8"))
    out = pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    parts = [HEAD]
    for k in ("event_type", "device_problem", "patient_problem", "specialty"):
        parts.append(f"\n{NAMES[k]}:\n")
        parts += [f"  - {v}\n" for v in labels[k]]
    (out / "prompt_system.txt").write_text("".join(parts), encoding="utf-8")
    schema = {
        "type": "object",
        "properties": {k: {"type": "string", "enum": labels[k]} for k in ("event_type", "device_problem", "patient_problem", "specialty")},
        "required": ["event_type", "device_problem", "patient_problem", "specialty"],
        "additionalProperties": False,
    }
    (out / "output_schema.json").write_text(json.dumps(schema, indent=1, ensure_ascii=False), encoding="utf-8")
    print(len("".join(parts)), "chars;", {k: len(v) for k, v in labels.items()})


if __name__ == "__main__":
    main()
