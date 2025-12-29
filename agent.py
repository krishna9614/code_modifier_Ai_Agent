import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# ----------------------------
# Helper
# ----------------------------
def extract_file_path(user_request: str) -> str | None:
    for token in user_request.split():
        if token.startswith("/") and token.endswith(".py"):
            return token
    return None


# ----------------------------
# Main Agent
# ----------------------------
async def run_agent():
    print("Connecting to llm_mcp.py...")
    llm_params = StdioServerParameters(command="python", args=["llm_mcp.py"])

    print("Connecting to code_modifier_mcp.py...")
    code_params = StdioServerParameters(command="python", args=["code_modifier_mcp.py"])

    async with stdio_client(llm_params) as (llm_r, llm_w):
        async with ClientSession(llm_r, llm_w) as llm_session:
            await llm_session.initialize()

            async with stdio_client(code_params) as (code_r, code_w):
                async with ClientSession(code_r, code_w) as code_session:
                    await code_session.initialize()

                    print("\n--- AI Code Fix Agent ---")

                    user_request = input("\nWhat would you like me to do? ").strip()

                    file_path = extract_file_path(user_request)
                    if not file_path:
                        print("❌ Could not extract file path")
                        return

                    # Deterministic function name
                    function_name = "divide"

                    # --------------------------------------------------
                    # STEP 1: Extract function source
                    # --------------------------------------------------
                    print("\n[1] Extracting function source...")
                    extract_result = await code_session.call_tool(
                        "get_function_source",
                        {
                            "file_path": file_path,
                            "function_name": function_name,
                        },
                    )

                    original_code = extract_result.content[0].text

                    if "not found" in original_code.lower():
                        print(f"❌ Function '{function_name}' not found")
                        return

                    print("✔ Function extracted")

                    # --------------------------------------------------
                    # STEP 2: Ask LLM to correct the function
                    # --------------------------------------------------
                    print("\n[2] Correcting function logic...")

                    refactor_result = await llm_session.call_tool(
                        "ask_llm_to_refactor",
                        {"original_code": original_code},
                    )

                    corrected_code = refactor_result.content[0].text.strip()

                    # Basic safety check
                    if not corrected_code.startswith(f"def {function_name}"):
                        print("❌ LLM returned invalid function code")
                        return

                    print("\n--- Corrected Function ---\n")
                    print(corrected_code)
                    print("\n--------------------------\n")

                    # --------------------------------------------------
                    # STEP 3: Ask for confirmation
                    # --------------------------------------------------
                    confirm = input(
                        "Do you want to update the file with this corrected function? (yes/no): "
                    ).strip().lower()

                    if confirm not in {"yes", "y"}:
                        print("❌ Update cancelled. File not modified.")
                        return

                    # --------------------------------------------------
                    # STEP 4: Write corrected code back to file
                    # --------------------------------------------------
                    print("\n[3] Updating file...")

                    write_result = await code_session.call_tool(
                        "write_back_to_file",
                        {
                            "file_path": file_path,
                            "function_name": function_name,
                            "new_code": corrected_code,
                        },
                    )

                    print(write_result.content[0].text)
                    print("\n✅ DONE — function safely updated")


if __name__ == "__main__":
    asyncio.run(run_agent())
