import os, base64, mimetypes
from openai import OpenAI
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY)

TMP_DIR = Path("tmp/llm_attachments")
TMP_DIR.mkdir(parents=True, exist_ok=True)

def decode_attachments(attachments):
    """
    attachments: list of {name:"sample.png," url: "data:<mime>;base64,<b64>"}
    Saves files into /tmp/llm_attachments/<name>
    Returns list of dicts: {"name": name, "path": "/tmp/..", "mime": mime, "size": n}
    """
    saved = []
    for att in attachments or []:
        name = att.get("name") or "attachment"
        url = att.get("url", "")
        if not url.startswith("data:"):
            continue
        try:
            header, b64data = url.split(",", 1)
            mime = header.split(";")[0].replace("data:", "")
            data = base64.b64decode(b64data)
            path = TMP_DIR / name
            with open(path, "wb") as f:
                f.write(data)
            saved.append({
                "name": name,
                "path": str(path),
                "mime": mime,
                "size": len(data)
            })
        except Exception as e:
            print("Failed to decode attachment", name, e)
    return saved

def summarize_attachment_meta(saved):
    """
    saved is list from decode_attachments.
    Returns a short human-readable summary string for the prompt.
    """
    summaries = []
    for s in saved:
        nm = s["name"]
        p = s["path"]
        mime = s.get("mime", "")
        try:
            if mime.startswith("text") or nm.endswith((".md", ".txt", ".json", ".csv")):
                with open(p, "r", encoding="utf-8", errors="ignore") as f:
                    if nm.endswith(".csv"):
                        lines = [next(f).strip() for _ in range(3)]
                        preview = "\\n".join(lines)
                    else:
                        data = f.read(1000)
                        preview = data.replace("\n", "\\n")[:1000]
                summaries.append(f"- {nm} ({mime}): preview: {preview}")
            else:
                summaries.append(f"- {nm} ({mime}): {s['size']} bytes")
        except Exception as e:
            summaries.append(f"- {nm} ({mime}): (could not read preview: {e})")
    return "\\n".join(summaries)

def generate_fallback_readme(brief: str, checks=None, attachments_meta=None, round_num=1):
    """
    Generate a fallback README.md content when OpenAI API fails.
    param 
    - brief: The brief description of the app to generate.
    - checks: A list of evaluation checks (optional).
    - attachments_meta: A summary of attachment metadata (optional).
    - round_num: The round number (1 or 2) to determine the generation mode.
    """
    return f"""
    # Fallback
    
    ### Attempt failed

    - Round: {round_num}
    - Brief: {brief}
    - Checks: {checks or []}
    - Attachments: {attachments_meta or []}

    AI failed to generate code for this brief. (OpenAI did not return an explicit required)

    Sorry! ＞︿＜
    """

def strip_code_block(text: str):
    """
    Strip the code block from the text.
    param
    - text: The text to strip the code block from.
    """
    return text.strip("```").strip()

def generate_app_code(brief: str, attachments=None, checks=None, round_num=1, prev_readme=None):
    """
    Generate or revise an app using the OpenAI Responses API.
    param 
    - brief: The brief description of the app to generate.
    - attachments: A list of attachment objects (optional).
    - checks: A list of evaluation checks (optional).
    - round_num: The round number (1 or 2) to determine the generation mode.
    - prev_readme: The previous README.md content (optional, used for Round 2).

    return
    - app_code: The generated or revised app code as a string.
    """
    saved = decode_attachments(attachments or [])
    attachments_meta = summarize_attachment_meta(saved)

    context_note = ""
    if round_num == 2 and prev_readme:
        context_note = f"\n### Previous README.md:\n{prev_readme}\n\nRevise and enhance this project according to the new brief below.\n"

    user_prompt = f"""
    You are a professional web developer assistant.

    ### Round
    {round_num}

    ### Task
    {brief}

    {context_note}

    ### Attachments (if any)
    {attachments_meta}

    ### Evaluation checks
    {checks or []}

    ### Output format rules:
    1. Produce a complete web app (HTML/JS/CSS inline if needed) satisfying the brief.
    2. Output must contain **two parts only**:
    - index.html (main code)
    - README.md (starts after a line containing exactly: ---README.md---)
    3. README.md must include:
    - Overview
    - Setup
    - Usage
    - If Round 2, describe improvements made from previous version.
    4. Do not include any commentary outside code or README.
    """

    try:
        response = client.responses.create(
            model="gpt-5",
            input=[
                {"role": "system", "content": "You are a helpful coding assistant that outputs runnable web apps."},
                {"role": "user", "content": user_prompt}
            ]
        )
        app_plain_code = response.output_text or ""
        print("Code has been generated by OpenAI Responses API.")
    except Exception as e:
        print("⚠ OpenAI API failed, using fallback HTML instead:", e)
        app_plain_code = f"""
        <html>
        <head><title>Fallback App</title></head>
        <body>
            <h1>Hello World!</h1>
            <p>This app was generated as a fallback because OpenAI failed to generate code for this brief: {brief}</p>
            <p>Sorry! ＞︿＜</p>
        </body>
        </html>

        ---README.md---
        {generate_fallback_readme(brief, checks, attachments_meta, round_num)}
        """

    if "---README.md---" in app_plain_code:
        code_part, readme_part = app_plain_code.split("---README.md---", 1)
        code_part = strip_code_block(code_part)
        readme_part = strip_code_block(readme_part)
    else:
        code_part = strip_code_block(app_plain_code)
        readme_part = generate_fallback_readme(brief, checks, attachments_meta, round_num)

    files = {
        "index.html": code_part,
        "README.md": readme_part
    }

    return {"files": files, "attachments": saved}