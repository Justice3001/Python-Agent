import requests
import json
import os
from datetime import datetime

# ---------------- MEMORY ----------------

memory = []

# ---------------- TOOLS ----------------

def calculator(expr):
    return str(eval(expr))

def current_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def read_file(filename):

    if not os.path.exists(filename):
        return f"File not found: {filename}"

    with open(filename, "r") as f:
        return f.read()

def search_docs(query):

    docs_dir = "docs"

    if not os.path.exists(docs_dir):
        return "docs folder not found"

    for filename in os.listdir(docs_dir):

        path = os.path.join(docs_dir, filename)

        if not os.path.isfile(path):
            continue

        with open(path, "r") as f:
            content = f.read()

        if query.lower() in content.lower():
            return content

    return "No matching document found"


# ---------------- TOOL REGISTRY ----------------

tools = {
    "calculator": calculator,
    "time": current_time,
    "file": read_file,
    "search_docs": search_docs
}

# ---------------- OLLAMA ----------------

def ask_llm(prompt):

    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "llama3.2",
            "prompt": prompt,
            "stream": False
        }
    )

    return response.json()["response"]

# ---------------- JSON PARSER ----------------

def extract_json(text):

    start = text.find("{")
    end = text.rfind("}") + 1

    return json.loads(text[start:end])

# ---------------- STEP 1 ----------------

def choose_tool(user_input):

    recent_memory = memory[-3:]

    prompt = f"""
You are an AI agent.

Recent conversation:

{recent_memory}

Available tools:

calculator
time
file
search_docs

Respond ONLY in JSON.

Examples:

{{
  "tool": "calculator",
  "input": "2 + 2"
}}

{{
  "tool": "time"
}}

{{
  "tool": "file",
  "input": "apps_installed.txt"
}}

{{
  "tool": "search_docs",
  "input": "postgres"
}}

{{
  "tool": "none",
  "answer": "normal response"
}}

User:
{user_input}
"""

    output = ask_llm(prompt)

    print("\n[TOOL CHOICE]")
    print(output)

    return extract_json(output)

# ---------------- STEP 2 ----------------

def generate_answer(user_input, tool_result):

    prompt = f"""
You are an AI assistant.

Recent conversation:

{memory[-3:]}

User question:

{user_input}

Tool result:

{tool_result}

Answer the user's question directly.
"""

    output = ask_llm(prompt)

    return output

# ---------------- AGENT ----------------

def agent(user_input):

    try:

        decision = choose_tool(user_input)

        tool = decision.get("tool")

        # ----- no tool needed -----

        if tool == "none":

            answer = decision.get("answer", "")

            memory.append({
                "user": user_input,
                "assistant": answer
            })

            return answer

        # ----- tool exists -----

        if tool in tools:

            fn = tools[tool]

            if "input" in decision:
                result = fn(decision["input"])
            else:
                result = fn()

            print("\n[TOOL RESULT]")
            print(result[:500] if isinstance(result, str) else result)

            answer = generate_answer(
                user_input,
                result
            )

            memory.append({
                "user": user_input,
                "assistant": answer
            })

            return answer

        return f"Unknown tool: {tool}"

    except Exception as e:

        return f"Agent error: {e}"

# ---------------- MAIN ----------------

if __name__ == "__main__":

    print("Simple Agent")
    print("Type exit to quit\n")

    while True:

        user_input = input("You: ")

        if user_input.lower() == "exit":
            break

        response = agent(user_input)

        print("\nAgent:", response)