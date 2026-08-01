"""Utility to extract clean source code blocks and distinct solution sections from AI responses."""
import re


def extract_code_block(markdown_text: str) -> str:
    """Extract primary code block inside triple backtick fences (e.g. ```python ... ```)."""
    if not markdown_text:
        return ""
        
    pattern = r"```(?:\w+)?[\r\n]+(.*?)```"
    matches = re.findall(pattern, markdown_text, re.DOTALL)
    
    if matches:
        # Return the longest code block (typically the main solution code)
        return max(matches, key=len).strip()
        
    return ""


def parse_solution_sections(response_text: str) -> dict:
    """Parse AI response into distinct Interview Coder solution sections."""
    if not response_text:
        return {
            "code": "No code available.",
            "approach": "No approach explanation available.",
            "complexity": "No complexity analysis available.",
            "full": ""
        }

    # 1. Extract Code
    code = extract_code_block(response_text)
    code_content = code if code else "No code block detected in this response."

    # 2. Extract Complexity
    complexity_match = re.search(
        r"(?:Time\s+and\s+Space\s+Complexity|Time\s+Complexity|Space\s+Complexity|Big-O).*?(?=\n\n\n|\n#|\Z)",
        response_text,
        re.DOTALL | re.IGNORECASE
    )
    if complexity_match:
        complexity_content = complexity_match.group(0).strip()
    else:
        o_matches = re.findall(r"O\(.*?\)", response_text)
        if o_matches:
            unique_o = sorted(list(set(o_matches)))
            complexity_content = "Complexity Analysis:\n" + "\n".join([f"- {o}" for o in unique_o])
        else:
            complexity_content = "Time & Space Complexity:\n- Not explicitly specified in response."

    # 3. Extract Approach (Strip code blocks so Approach contains clean text talking points)
    approach_match = re.search(
        r"(?:Approach|Thought Process|Intuition|Strategy|Explanation).*?(?=\n```|\n#\s|\Z)",
        response_text,
        re.DOTALL | re.IGNORECASE
    )
    if approach_match:
        approach_content = approach_match.group(0).strip()
    else:
        # Remove code blocks to leave clean explanation text
        text_without_code = re.sub(r"```(?:\w+)?[\r\n]+.*?```", "", response_text, flags=re.DOTALL).strip()
        approach_content = text_without_code if text_without_code else response_text.strip()

    return {
        "code": code_content,
        "approach": approach_content,
        "complexity": complexity_content,
        "full": response_text.strip()
    }
