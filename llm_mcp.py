from mcp.server.fastmcp import FastMCP
import ast
import requests

# Initialize FastMCP server
mcp = FastMCP("CodeSummarizer")

# LM Studio Configuration
LM_STUDIO_URL = "http://localhost:1234/v1/chat/completions"


@mcp.tool()
def analyze_request(user_prompt: str) -> str:
    """
    Analyzes the user's request and returns structured instructions on what tools to call.
    Returns a JSON-like string with the sequence of actions needed.
    """
    system_prompt = (
            "You are a JSON-only planning assistant.\n"
            "Return ONLY valid JSON. No markdown. No comments.\n\n"
            "Return this exact structure:\n"
            "{\n"
            "  \"analysis\": \"string\",\n"
            "  \"actions\": [\n"
            "    {\n"
            "      \"params\": {\"directory_path\": \"string\"},\n"
            "      \"description\": \"string\"\n"
            "    },\n"
            "    {\n"
            "      \"tool\": \"get_function_source\",\n"
            "      \"params\": {\n"
            "        \"file_path\": \"string\",\n"
            "        \"function_name\": \"string\"\n"
            "      },\n"
            "      \"description\": \"string\"\n"
            "    },\n"
            "    {\n"
            "      \"tool\": \"ask_llm_to_refactor\",\n"
            "      \"params\": {\"original_code\": \"$result_1\"},\n"
            "      \"description\": \"string\"\n"
            "    },\n"
            "    {\n"
            "      \"tool\": \"write_back_to_file\",\n"
            "      \"params\": {\n"
            "        \"file_path\": \"string\",\n"
            "        \"function_name\": \"string\",\n"
            "        \"new_code\": \"$result_2\"\n"
            "      },\n"
            "      \"description\": \"string\"\n"
            "    }\n"
            "  ],\n"
            "  \"loop_required\": false,\n"
            "  \"loop_condition\": \"\"\n"
            "}\n\n"
            "IMPORTANT:\n"
            "- params MUST be key-value objects\n"
            "- NEVER omit param names\n"
            "- NEVER return markdown\n"
        )


    payload = {
        "model": "local-model",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.3
    }

    try:
        response = requests.post(LM_STUDIO_URL, json=payload, timeout=180)
        print(f"Request to LM Studio with payload: {payload}")
        print(f"Response status code: {response}")
        response.raise_for_status()
        content = response.json()['choices'][0]['message']['content']
        return content.strip()
    except Exception as e:
        return f"Analysis Error: {str(e)}"


@mcp.tool()
def ask_llm_to_refactor(original_code: str) -> str:
    """Sends code to LM Studio to fix its logic."""
    prompt = (
        "You are a code refactoring assistant. Your task is to correct the logic "
        "of the provided Python function while keeping the signature exactly the same.\n\n"
        f"Original Code:\n{original_code}\n\n"
        "Return ONLY the corrected Python code. Do not include explanations or markdown blocks."
    )

    payload = {
        "model": "local-model", # LM Studio usually ignores this and uses the loaded model
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1
    }

    try:
        response = requests.post(LM_STUDIO_URL, json=payload, timeout=120)
        response.raise_for_status()
        # Extract content and remove markdown code fences if the LLM added them
        content = response.json()['choices'][0]['message']['content']
        return content.replace("```python", "").replace("```", "").strip()
    except Exception as e:
        return f"LLM Error: {str(e)}"

if __name__ == "__main__":
    mcp.run()