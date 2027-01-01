import json
import os
import re
from pathlib import Path


def _extract_plantuml_blocks(md_text: str) -> list[dict]:
    pattern = re.compile(r"```plantuml\s*(.*?)```", re.DOTALL | re.IGNORECASE)
    blocks = []
    for idx, match in enumerate(pattern.findall(md_text), start=1):
        body = match.strip()
        name_match = re.search(r"@startuml\s+([A-Za-z0-9_-]+)", body)
        blocks.append({
            "index": idx,
            "name": name_match.group(1) if name_match else f"Diagram{idx}",
            "plantuml": body,
        })
    return blocks


def preprocess_architecture_to_json(doc_path: str, view_path: str, task_prompt: str = "") -> str:
    doc_text = Path(doc_path).read_text(encoding="utf-8") if doc_path and os.path.exists(doc_path) else ""
    view_text = Path(view_path).read_text(encoding="utf-8") if view_path and os.path.exists(view_path) else ""

    doc_sections = {}
    current_heading = "preamble"
    doc_sections[current_heading] = []
    for line in doc_text.splitlines():
        if line.startswith("# "):
            current_heading = line[2:].strip()
            doc_sections.setdefault(current_heading, [])
        else:
            doc_sections[current_heading].append(line)

    payload = {
        "project": "Space Fractions",
        "task_override": task_prompt.strip() or (
            "Generate the architecture artifacts specified in Architecture_Documentation.md "
            "plus a runnable Python tkinter desktop Space Fractions game with UI (intro, menu, "
            "questions, pause/resume, score, help, and admin question editor)."
        ),
        "documentation_sections": {k: "\n".join(v).strip() for k, v in doc_sections.items()},
        "uml_diagrams": _extract_plantuml_blocks(view_text),
        "raw_architecture_view_md": view_text,
    }
    return json.dumps(payload, indent=2)


def _safe_resolve(output_dir: str, rel_path: str) -> Path:
    base = Path(output_dir).resolve()
    target = (base / rel_path).resolve()
    if base != target and base not in target.parents:
        raise ValueError(f"Path escapes output directory: {rel_path}")
    return target


def write_file(output_dir: str, rel_path: str, content: str) -> str:
    full_path = _safe_resolve(output_dir, rel_path)
    full_path.parent.mkdir(parents=True, exist_ok=True)
    full_path.write_text(content, encoding="utf-8")
    return f"OK: wrote {rel_path} ({len(content)} chars)"


def read_file(output_dir: str, rel_path: str) -> str:
    full_path = _safe_resolve(output_dir, rel_path)
    if not full_path.exists():
        return f"ERROR: {rel_path} does not exist."
    return full_path.read_text(encoding="utf-8")


def list_directory(output_dir: str, sub_path: str = "") -> str:
    base = Path(output_dir).resolve()
    target = _safe_resolve(output_dir, sub_path) if sub_path else base
    if not target.exists():
        return "Directory does not exist."
    files = []
    for root_dir, _, filenames in os.walk(target):
        for name in sorted(filenames):
            files.append(str(Path(root_dir, name).relative_to(base)))
    return "\n".join(files) if files else "(empty)"


TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create or overwrite a file inside the output directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "rel_path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["rel_path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read an existing file inside the output directory.",
            "parameters": {
                "type": "object",
                "properties": {"rel_path": {"type": "string"}},
                "required": ["rel_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "List generated files inside the output directory.",
            "parameters": {
                "type": "object",
                "properties": {"sub_path": {"type": "string"}},
            },
        },
    },
]
