# Autonomous Coding Agent

An agent that reads a GitHub issue, figures out what needs to change, writes the fix, and opens a pull request. You give it an issue number, it ships the solution.

Built this to understand how autonomous coding pipelines actually work under the hood, not just use Claude Code as a black box.

---

## What it does

- Fetches a GitHub issue using the GitHub CLI
- Scans the repo structure to understand the codebase
- Plans which files to read and why
- Reads those files and generates a fix using a local LLM
- Applies the changes, creates a branch, commits, and opens a PR

The whole thing runs locally. No Anthropic API, no OpenAI, nothing paid.

## How it works

There are three stages.

**Planning** — the agent sends the issue title, body, and repo file structure to a local LLM and asks it to identify which files need to change and why.

**Fixing** — it reads those files and sends the contents back to the LLM along with the issue details. The model returns the corrected file content.

**Shipping** — the agent writes the fixed files to disk, creates a new git branch, commits the changes, pushes, and opens a PR via the GitHub CLI.

The LLM never touches git directly. The agent handles all the shell commands itself, which means you can see exactly what it's doing at every step.

## Stack

| Component | Tool |
|---|---|
| LLM | Ollama + Llama 3.2 (local, free) |
| GitHub automation | GitHub CLI |
| Language | Python |

No LangChain, no agent frameworks. The planning and fix loop is just two LLM calls with structured JSON responses, parsed and executed step by step.

## Setup

**Requirements:** Python 3.10+, [Ollama](https://ollama.com) installed, [GitHub CLI](https://cli.github.com) installed and authenticated

```bash
# Clone and set up environment
git clone https://github.com/asindigi2004/coding-agent
cd coding-agent
python -m venv venv
source venv/Scripts/activate  # Windows Git Bash
# source venv/bin/activate    # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Pull the local LLM (one time, ~2GB)
ollama pull llama3.2

# Authenticate GitHub CLI (one time)
gh auth login
```

## Usage

```bash
python agent.py
```

It'll ask for:
- GitHub repo in `username/repo-name` format
- Issue number to fix
- Full local path to the repo (Windows: use `pwd -W` in Git Bash to get the correct path)

Then watch it work through the pipeline and open a PR.

## What I learned

- How to chain LLM calls where the output of one becomes the input of the next
- Why structured JSON responses matter in agentic pipelines — if the model goes off format, the whole thing breaks
- How the GitHub CLI works programmatically via subprocess
- Why local models are less reliable than hosted ones for structured output, and how to work around it with tighter prompts and lower temperature
- The difference between an agent that "uses AI" and one where you actually understand every decision being made

## Project structure

```
coding-agent/
├── agent.py          # full agent pipeline
├── requirements.txt
└── README.md
```

## Known limitations

Llama 3.2 occasionally produces malformed JSON, especially on longer responses. If the agent prints "No JSON found", just run it again — it usually works on the second try. A paid model like Claude or GPT-4 would be more reliable here, but the tradeoff is cost vs reliability and for learning purposes this is fine.
