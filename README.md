# SpaceFractionsAgent

A Python desktop application that uses a Tkinter GUI and an OpenAI-compatible chat-completions API (configured by default for DeepSeek) to generate files for the Space Fractions project. The agent preprocesses two architecture Markdown files, gives the model file-operation tools, and writes generated files into a user-selected output directory.

## Project Structure

```text
space-fractions-agent/
├── main.py
├── agent.py
├── tools.py
├── requirements.txt
├── .env.example
├── .gitignore
├── build_exe.bat
├── README.md
├── specs/
│   ├── Architecture_Documentation.md
│   └── Architecture_View.md
└── generated_starter/
    ├── desktop_game/
    │   ├── app.py
    │   ├── game_logic.py
    │   └── questions.json
    ├── tests/
    │   └── test_game.py
    ├── openapi.yaml
    ├── internal.proto
    ├── sql/
    │   └── game_ddl.sql
    ├── k8s/
    │   └── spacefractions-deployment.yaml
    └── traceability_matrix.csv
```

`main.py`, `agent.py`, and `tools.py` are the coding-agent application. The `specs/` directory contains the architecture inputs. `generated_starter/` contains a starter game and example architecture artifacts; it is separate from the files the agent generates during a run.

## Main Components

### `main.py` — Tkinter GUI

The desktop window provides fields for:

- API key
- API base URL
- Model ID
- Task prompt
- Architecture documentation file
- Architecture view file
- Output directory

The GUI starts the agent in a background thread and displays log messages in the window. The API key can be entered in the GUI or supplied through the `DEEPSEEK_API_KEY` environment variable.

The API key, base URL, model ID, both architecture file paths, and output directory are required before starting a run. The task prompt can be left empty; the agent then uses its default task description.

### `agent.py` — Agent orchestration

The agent:

- Creates an OpenAI Python SDK client using the supplied API key and base URL.
- Sends chat-completions requests with the file-tool definitions.
- Processes model tool calls for writing, reading, and listing files.
- Uses a maximum of 16 agent steps by default.
- Uses `max_tokens=8192` for each API request.
- Estimates token use locally as serialized message characters divided by four; this is an estimate, not the provider's billing usage.
- Stops when the approximate message-token ceiling of 180,000 is exceeded.
- Retries selected errors containing `429`, `rate`, or `timeout`, with waits of 3 seconds and then 6 seconds (up to three attempts in total).
- Adds up to three continuation nudges when a response ends with `finish_reason="length"` and contains no tool calls.

The system prompt asks the model to create a Tkinter Space Fractions game, a JSON question bank, Section L architecture artifacts, `requirements.txt`, `README.md`, and `tests/test_game.py`. It also asks the model to call `list_directory` before finishing. The application does not independently verify that every requested file was created.

If the model returns text without tool calls and no file has yet been written, the agent saves that text as `AGENT_SUMMARY.md`. This fallback does not run if a file has already been written.

### `tools.py` — Architecture preprocessing and file tools

The module provides:

- `preprocess_architecture_to_json()`
- `write_file`
- `read_file`
- `list_directory`
- The tool schemas sent to the model

The preprocessing function reads the selected Markdown files, groups the documentation text under level-one Markdown headings, extracts fenced code blocks labelled `plantuml`, and includes the raw architecture-view Markdown in the JSON context.

The file operations resolve paths under the selected output directory. The path check is intended to prevent a requested relative path from escaping that directory. Files are read and written as UTF-8 text.

## Requirements

- Python 3.10 or newer is recommended for the supplied type-annotated code.
- Tkinter must be available in the Python installation.
- Internet access is required for API requests.
- A valid API key for DeepSeek or another compatible provider is required.

The repository's `requirements.txt` specifies:

```text
openai>=1.30.0
pyinstaller>=6.6.0
```

## Setup and Run

### Windows PowerShell

1. Open PowerShell in the repository directory.
2. Check Python and Tkinter:

```powershell
python --version
python -m tkinter
```

3. (Recommended) Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

4. Install the dependencies:

```powershell
python -m pip install -r requirements.txt
```

5. Start the application:

```powershell
python main.py
```

### Configure a run

The GUI defaults are:

- **Base URL:** `https://api.deepseek.com`
- **Model ID:** `deepseek-v4-pro`
- **Task prompt:** `Generate desktop tkinter Space Fractions game with UI + Section L artifacts`

To run the agent:

1. Enter your API key in the API Key field, or set `DEEPSEEK_API_KEY` in the current PowerShell session:

```powershell
$env:DEEPSEEK_API_KEY = "YOUR_API_KEY"
```

2. Select `specs/Architecture_Documentation.md` in the architecture documentation field.
3. Select `specs/Architecture_View.md` in the architecture view field.
4. Choose an output directory. A new or empty directory is recommended so that previous generated files are not mixed with the new run.
5. Review the task prompt and click **Run Code Agent**.
6. Monitor the GUI log. After the run, inspect the output directory and its files manually.

The `.env.example` file contains empty placeholders. The application does not automatically load `.env` files; use the GUI field or set the environment variable yourself. Do not commit real API keys.

## Generated Output Requested by the Agent

The system prompt asks the model to create the following structure in the output directory:

```text
output_directory/
├── desktop_game/
│   ├── app.py
│   └── questions.json
├── tests/
│   └── test_game.py
├── openapi.yaml
├── internal.proto
├── sql/
│   └── game_ddl.sql
├── k8s/
│   └── spacefractions-deployment.yaml
├── traceability_matrix.csv
├── requirements.txt
└── README.md
```

This is the requested output structure, not a guarantee that every file will be generated in every run. The run is limited by the agent step and approximate-token limits, API behavior, and model output. Check the actual output directory before treating a task as complete.

## Starter Game and Tests

The repository also includes an example starter project under `generated_starter/`. It is not the same as a newly generated output directory.

To run the starter game's tests on Windows PowerShell:

```powershell
cd generated_starter
python -m unittest discover -s tests -v
```

To launch the starter Tkinter game from the repository root:

```powershell
python generated_starter\desktop_game\app.py
```

The starter UI requires a working Tkinter installation. Review the starter files before using or extending them.

## Build the Coding Agent Executable

The repository includes `build_exe.bat`. On Windows, after installing the requirements, run:

```powershell
.\build_exe.bat
```

The batch file invokes PyInstaller to build a one-file, windowed executable named `SpaceFractionsAgent` from `main.py`. PyInstaller places build output in its standard `build/` and `dist/` directories.

## Architecture Input Note

The supplied architecture documentation describes a web-oriented microservices design, including technologies such as Node.js, Express, PostgreSQL, Redis, RabbitMQ, and Elasticsearch. The default task prompt asks the model to generate a Python Tkinter desktop game. These are different implementation directions. The agent passes the selected architecture documents to the model as context; it does not automatically resolve or reconcile this mismatch.

## Limitations and Verification

- A GUI message saying generation completed does not prove that all requested files exist or are correct.
- The agent's approximate token counter is not an exact provider usage or cost report.
- The `list_directory` tool is available to the model, and the system prompt asks for it before finishing, but the application does not enforce a final directory listing.
- The retry handler applies only to selected errors whose text contains `429`, `rate`, or `timeout`.
- The architecture preprocessor extracts fenced `plantuml` blocks. It also passes the raw architecture-view Markdown text to the model.
- The application does not automatically load `.env` files.
- A generated project should be reviewed and tested separately before it is used or packaged.

Before considering a generated project complete, check that the expected files exist, inspect the Python code and JSON question bank, confirm that test imports match the generated folder structure, and run the tests and game on the target machine. No successful live API run or test result is claimed by this README.
