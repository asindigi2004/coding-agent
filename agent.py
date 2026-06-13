import os
import subprocess
import json
import re
import ollama

def get_issue(repo, issue_number):
    result = subprocess.run(
        ["gh", "issue", "view", str(issue_number), "--repo", repo, "--json",
         "title,body,labels,comments"],
        capture_output=True, text=True
    )
    return json.loads(result.stdout)


def get_repo_structure(repo_path):
    files = []
    for root, dirs, filenames in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in ['.git', 'node_modules', 'venv', '__pycache__']]
        for filename in filenames:
            filepath = os.path.join(root, filename)
            files.append(os.path.relpath(filepath, repo_path))
    return "\n".join(files)


def read_file(repo_path, filepath):
    full_path = os.path.join(repo_path, filepath)
    try:
        with open(full_path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return f"File not found: {filepath}"


def write_file(repo_path, filepath, content):
    full_path = os.path.join(repo_path, filepath)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content)


def run_command(command, cwd):
    result = subprocess.run(
        command, shell=True, capture_output=True, text=True, cwd=cwd
    )
    return result.stdout, result.stderr, result.returncode


def ask_ollama(prompt):
    response = ollama.chat(
        model="llama3.2",
        messages=[{"role": "user", "content": prompt}],
        options={"num_predict": 2000, "temperature": 0.1}
    )
    text = response["message"]["content"].strip()

    json_match = re.search(r'\{.*\}', text, re.DOTALL)
    if not json_match:
        print("No JSON found. Raw output:")
        print(text)
        return None

    try:
        return json.loads(json_match.group())
    except json.JSONDecodeError as e:
        print(f"JSON parse error: {e}")
        print("Raw output:", text)
        return None


def solve_issue(repo, issue_number, repo_path):
    print(f"\n1. Fetching issue #{issue_number}...")
    issue = get_issue(repo, issue_number)
    print(f"   Title: {issue['title']}")

    print("\n2. Reading repo structure...")
    structure = get_repo_structure(repo_path)
    print(f"   {structure}")

    print("\n3. Planning the fix...")
    plan = ask_ollama(f"""You are a software engineer. Respond with ONLY valid JSON, no other text.

ISSUE: {issue['title']}
DETAILS: {issue['body']}
FILES IN REPO: {structure}

Respond in this exact format:
{{"approach": "one sentence describing the fix", "files_to_read": ["calculator.py"]}}""")

    if not plan:
        return

    print(f"   Approach: {plan['approach']}")
    print(f"   Files to read: {plan['files_to_read']}")

    print("\n4. Reading relevant files...")
    file_contents = {}
    for filepath in plan["files_to_read"]:
        content = read_file(repo_path, filepath)
        file_contents[filepath] = content
        print(f"   Read: {filepath}")

    print("\n5. Generating the fix...")
    files_context = "\n\n".join(
        [f"--- {path} ---\n{content}" for path, content in file_contents.items()]
    )

    fix = ask_ollama(f"""You are a software engineer. Respond with ONLY valid JSON, no other text.

ISSUE: {issue['title']}
DETAILS: {issue['body']}

CURRENT FILE:
{files_context}

Respond in this exact format:
{{"changes": [{{"path": "calculator.py", "content": "full corrected python file content here"}}], "pr_description": "brief description of what was fixed"}}""")

    if not fix:
        return

    print("\n6. Applying changes...")
    for change in fix["changes"]:
        write_file(repo_path, change["path"], change["content"])
        print(f"   Updated: {change['path']}")

    print("\n7. Creating branch and opening PR...")
    branch_name = f"fix/issue-{issue_number}"

    commands = [
        f"git checkout -b {branch_name}",
        "git add -A",
        f"git commit -m \"fix: {issue['title']}\"",
        f"git push origin {branch_name}",
    ]

    for cmd in commands:
        stdout, stderr, code = run_command(cmd, repo_path)
        status = "ok" if code == 0 else f"FAILED — {stderr.strip()}"
        print(f"   {cmd}: {status}")

    pr_result = subprocess.run(
        ["gh", "pr", "create", "--repo", repo,
         "--title", f"Fix #{issue_number}: {issue['title']}",
         "--body", fix["pr_description"],
         "--head", branch_name],
        capture_output=True, text=True, cwd=repo_path
    )

    if pr_result.returncode == 0:
        print(f"\n   PR created: {pr_result.stdout.strip()}")
    else:
        print(f"\n   PR failed: {pr_result.stderr.strip()}")

    print("\nDone.")


if __name__ == "__main__":
    repo = input("GitHub repo (e.g. username/repo-name): ").strip()
    issue_number = int(input("Issue number to fix: ").strip())
    repo_path = input("Full path to local repo: ").strip()
    solve_issue(repo, issue_number, repo_path)