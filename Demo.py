import os
import streamlit as st
import google.generativeai as genai
import json
import re
import time
from pygments.lexers import guess_lexer, PythonLexer

# ======================
# Configuration
# ======================
DEBUG_PROMPT = """Analyze and debug this {language} code:
{code}

Return JSON format:
{{
  "metadata": {{"analysis_time": float, "complexity": "low/medium/high"}},
  "issues": {{
    "syntax_errors": [{{"line": int, "message": str, "fix": str}}],
    "logical_errors": [{{"line": int, "message": str, "fix": str}}],
    "security_issues": [{{"line": int, "message": str, "fix": str}}]
  }},
  "improvements": {{
    "corrected_code": str,
    "optimizations": [str],
    "security_fixes": [str]
  }}
}}

IMPORTANT: Return ONLY valid JSON. Use double quotes for property names and string values. Ensure all commas and delimiters are correctly placed. Do not include any additional text or explanations outside the JSON structure.
"""

# ======================
# API Setup
# ======================
def initialize_debugger():
    try:
        api_key = st.secrets.get("GEMINI", {}).get("api_key") or os.getenv("GEMINI_API_KEY")
        if not api_key:
            st.error("❌ Missing API Key! Check your `.streamlit/secrets.toml` or environment variables.")
            st.stop()

        genai.configure(api_key=api_key)
        return genai.GenerativeModel("gemini-1.5-pro")
    except Exception as e:
        st.error(f"🔌 Connection Failed: {str(e)}")
        st.stop()

# ======================
# Debugging Core
# ======================
def debug_code(code: str, language: str, model) -> dict:
    max_retries = 3
    for attempt in range(max_retries):
        try:
            prompt = DEBUG_PROMPT.format(language=language, code=code)
            response = model.generate_content(prompt)
            return validate_response(response.text)
        except Exception as e:
            if attempt == max_retries - 1:
                return {"error": f"API Error: {str(e)}"}
            time.sleep(2)

def validate_response(response_text: str) -> dict:
    try:
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if not json_match:
            return {"error": "API response is not in JSON format"}

        json_str = json_match.group().replace("'", '"')
        json_str = re.sub(r'(\s*"\s*:\s*[^,]+)\s*(?=\})', r'\1,', json_str)
        response_data = json.loads(json_str)

        required_keys = {
            "metadata": ["analysis_time", "complexity"],
            "issues": ["syntax_errors", "logical_errors", "security_issues"],
            "improvements": ["corrected_code", "optimizations", "security_fixes"]
        }

        for category, keys in required_keys.items():
            if not all(key in response_data.get(category, {}) for key in keys):
                raise ValueError(f"Invalid {category} structure")

        return response_data
    except json.JSONDecodeError as e:
        return {"error": f"Invalid JSON format: {str(e)}"}
    except Exception as e:
        return {"error": f"Validation failed: {str(e)}"}

# ======================
# Code Generation
# ======================
def generate_code(prompt: str, language: str, model) -> str:
    try:
        gen_prompt = f"""Generate {language} code based on the following description:
{prompt}

IMPORTANT: Return ONLY the code. Do not include any explanations or additional text."""
        response = model.generate_content(gen_prompt)
        return response.text
    except Exception as e:
        return f"Error: {str(e)}"

# ======================
# Language Detection
# ======================
def detect_language(code: str, selected_language: str) -> str:
    try:
        lexer = guess_lexer(code)
        if isinstance(lexer, PythonLexer):
            return "python"
        return lexer.name.lower()
    except Exception:
        return selected_language.lower()

# ======================
# Follow-up Agent
# ======================
def ask_follow_up(question: str, context: str, model) -> str:
    try:
        prompt = f"""Context:
{context}

Question:
{question}

Answer the question based on the context above:"""
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"Error: {str(e)}"



# ======================
# Streamlit UI
# ======================
def main():
    st.set_page_config(page_title="ChatGPT-Generated Codes",  layout="wide")
    st.title("Analysis of ChatGPT-Generated Codes Across Multiple Programming Languages")

    model = initialize_debugger()

    uploaded_file = st.file_uploader("📤 Upload a code file", type=["py", "js", "java", "cpp", "cs", "go"])
    code = ""
    if uploaded_file:
        try:
            code = uploaded_file.read().decode("utf-8")
        except UnicodeDecodeError:
            st.error("⚠️ Invalid file format - please upload a text-based source file")
            return
    else:
        code = st.text_area("📜 Paste your code here:", height=300)

    language = st.selectbox("🌐 Select Programming Language:", ["Auto-Detect", "python", "javascript", "java", "cpp", "cs", "go"])

    if language == "Auto-Detect":
        detected_language = detect_language(code, language)
        st.write(f"🔍 Detected Language: **{detected_language.capitalize()}**")
        language = detected_language

    if st.button("🚀 Analyze Code"):
        if not code.strip():
            st.warning("⚠️ Please input some code to analyze.")
            return

        with st.spinner("🔍 Analyzing..."):
            start = time.time()
            result = debug_code(code, language.lower(), model)
            elapsed = time.time() - start

            if "error" in result:
                st.error(f"❌ Error: {result['error']}")
            else:
                display_results(result, language.lower(), elapsed)
                st.session_state["analysis_result"] = result
                st.session_state["code_context"] = code

    if "analysis_result" in st.session_state:
        st.divider()
        st.subheader("🤖 AI Agent: Follow-Up Questions")
        follow_up_question = st.text_input("❓ Ask a follow-up question:")
        if follow_up_question:
            with st.spinner("🤖 Thinking..."):
                context = f"""Code:
{st.session_state["code_context"]}

Analysis Result:
{json.dumps(st.session_state["analysis_result"], indent=2)}"""
                answer = ask_follow_up(follow_up_question, context, model)
                st.write(f"**Answer:** {answer}")

    st.divider()
    st.subheader("💡 AI Code Generation")
    code_prompt = st.text_area("📝 Describe the code you want to generate:")
    gen_language = st.selectbox("🌐 Select Language for Generation:", ["python", "javascript", "java", "cpp", "cs", "go"])

    if st.button("🚀 Generate Code"):
        if not code_prompt.strip():
            st.warning("⚠️ Please enter a code description.")
        else:
            with st.spinner("🤖 Generating code..."):
                generated_code = generate_code(code_prompt, gen_language, model)
                st.subheader("✅ Generated Code")
                st.code(generated_code, language=gen_language)

if __name__ == "__main__":
    main()
