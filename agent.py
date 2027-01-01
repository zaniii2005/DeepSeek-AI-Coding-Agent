import json
import time
from openai import OpenAI
from tools import (
    TOOLS_SCHEMA,
    list_directory,
    preprocess_architecture_to_json,
    read_file,
    write_file,
)

SYSTEM_PROMPT = """You are an autonomous Code Agent implementing the Space Fractions project.
Use the preprocessed JSON containing documentation_sections and uml_diagrams to generate files with write_file.
Always call write_file to create the files on disk—do not only describe them in text.
Write ONE concise file per write_file call so outputs never get truncated.

Required outputs:
1. Desktop UI game (desktop_game/app.py using Python tkinter + JSON question bank, supporting Play Game, Pause/Resume, View Score, View Help, Ending Feedback, and Admin Update Questions).
2. Architecture artifacts from Section L: openapi.yaml, internal.proto, sql/game_ddl.sql, k8s/spacefractions-deployment.yaml, traceability_matrix.csv.
3. requirements.txt, README.md (including how to run desktop_game/app.py), and tests/test_game.py (unittest).

Keep code concise and complete so total token usage stays well under budget. Call list_directory before finishing.
"""


def _approx_tokens(messages: list[dict]) -> int:
    total_chars = sum(len(json.dumps(m, ensure_ascii=False)) for m in messages)
    return total_chars // 4


def _call_with_retry(
    client: OpenAI,
    model: str,
    messages: list,
    log_callback,
    tool_choice: str = "auto",
    max_tokens: int = 8192,
    retries: int = 3,
):
    delay = 3
    for attempt in range(1, retries + 1):
        try:
            return client.chat.completions.create(
                model=model,
                messages=messages,
                tools=TOOLS_SCHEMA,
                tool_choice=tool_choice,
                max_tokens=max_tokens,
            )
        except Exception as exc:
            text = str(exc)
            if attempt < retries and ("429" in text or "rate" in text.lower() or "timeout" in text.lower()):
                log_callback(f"[Retry {attempt}/{retries}] Waiting {delay}s...")
                time.sleep(delay)
                delay *= 2
                continue
            raise


def run_code_agent(
    api_key: str,
    base_url: str,
    model_name: str,
    doc_path: str,
    view_path: str,
    output_dir: str,
    task_prompt: str,
    log_callback,
    max_steps: int = 16,
    max_approx_tokens: int = 180_000,
):
    headers = {}
    if "openrouter.ai" in base_url:
        headers = {
            "HTTP-Referer": "https://localhost",
            "X-OpenRouter-Title": "SpaceFractionsCodeAgent",
        }

    client = OpenAI(
        api_key=api_key,
        base_url=base_url.rstrip("/"),
        default_headers=headers or None,
    )

    log_callback("[1/3] Preprocessing Space Fractions Markdown & PlantUML into JSON...")
    spec_json = preprocess_architecture_to_json(doc_path, view_path, task_prompt)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Architecture JSON:\n```json\n{spec_json}\n```"},
    ]

    log_callback(f"[2/3] Starting agent on {base_url} ({model_name})...")
    wrote_any_file = False
    length_nudges = 0
    max_length_nudges = 3

    for step in range(1, max_steps + 1):
        est_tokens = _approx_tokens(messages)
        if est_tokens > max_approx_tokens:
            log_callback(f"[Stop] Approx token budget reached ({est_tokens}).")
            break

        choice = "required" if (step == 1 or not wrote_any_file) else "auto"
        resp = _call_with_retry(
            client,
            model_name,
            messages,
            log_callback,
            tool_choice=choice,
            max_tokens=8192,
        )
        msg = resp.choices[0].message
        finish_reason = resp.choices[0].finish_reason
        tool_calls = msg.tool_calls or []

        log_callback(f"  [Step {step}] finish_reason={finish_reason}, tool_calls={len(tool_calls)}")

        entry = {"role": "assistant", "content": msg.content or ""}
        if tool_calls:
            entry["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in tool_calls
            ]
        messages.append(entry)

        if msg.content:
            log_callback(f"[Agent]: {msg.content.strip()}")

        if not tool_calls:
            if finish_reason == "length" and length_nudges < max_length_nudges:
                length_nudges += 1
                log_callback(
                    f"  -> Truncated before tool_calls (nudge {length_nudges}/{max_length_nudges}); "
                    "retrying with shorter single-file instruction."
                )
                messages.append({
                    "role": "user",
                    "content": (
                        "Your previous response hit the token limit before producing tool calls. "
                        "Call write_file now for ONE concise file only (start with README.md or requirements.txt)."
                    ),
                })
                continue

            if not wrote_any_file and msg.content:
                write_file(output_dir, "AGENT_SUMMARY.md", msg.content.strip())
                log_callback("  -> Saved AGENT_SUMMARY.md (model returned text instead of write_file calls)")
            log_callback(f"[3/3] Done. Approx cumulative tokens: ~{est_tokens}")
            return

        length_nudges = 0

        for tc in tool_calls:
            fn = tc.function.name
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError as exc:
                result = f"ERROR: Bad JSON args: {exc}"
                args = {}

            rel_path = str(args.get("rel_path", "")).lstrip("/\\")
            sub_path = str(args.get("sub_path", "")).lstrip("/\\")
            log_callback(f"  -> Step {step}: {fn}({rel_path or sub_path})")

            try:
                if fn == "write_file":
                    if "content" not in args or not rel_path:
                        result = "ERROR: Missing rel_path or content"
                    else:
                        result = write_file(output_dir, rel_path, args["content"])
                        wrote_any_file = True
                elif fn == "read_file":
                    result = read_file(output_dir, rel_path)
                elif fn == "list_directory":
                    result = list_directory(output_dir, sub_path)
                else:
                    result = f"ERROR: Unknown tool {fn}"
            except Exception as exc:
                result = f"ERROR: {exc}"

            log_callback(f"     {result}")
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})

    log_callback(f"[3/3] Done (max steps reached). Approx cumulative tokens: ~{_approx_tokens(messages)}")
