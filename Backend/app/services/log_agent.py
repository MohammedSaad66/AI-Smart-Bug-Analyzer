import os
import re
from typing import List, Optional
from app.schemas.agent_schema import LogAnalysisResult

def _parse_stack_trace_regex(text: str) -> LogAnalysisResult:
    """
    Structured regex parser for Java, Python, C++, and JavaScript stack traces and log lines.
    Extracts exception type, exact failure point, affected code path frames, and error message.
    """
    lines = text.strip().splitlines()
    
    # 1. Exception Type Detection
    exception_type = "UnknownException"
    # Match standard exception patterns like java.lang.NullPointerException, KeyError, etc.
    exc_patterns = [
        r'([a-zA-Z0-9_.]*(?:Exception|Error|Fault|Failure|Throwable))',
        r'([A-Z][a-zA-Z0-9_]+Error)',
        r'([A-Z][a-zA-Z0-9_]+Exception)',
    ]
    
    for line in lines:
        for pat in exc_patterns:
            match = re.search(pat, line)
            if match and not any(ignored in match.group(1) for ignored in ["org.apache", "java.util"]):
                # Clean up full package prefix if desired or keep last segment
                raw_exc = match.group(1)
                exception_type = raw_exc.split('.')[-1] if '.' in raw_exc else raw_exc
                break
        if exception_type != "UnknownException":
            break
            
    # If no exception pattern matched, check common error keywords
    if exception_type == "UnknownException":
        for line in lines:
            if "error" in line.lower() or "failed" in line.lower():
                words = re.findall(r'[A-Za-z]+', line)
                for w in words:
                    if w.lower() in ["timeout", "denied", "refused", "notfound", "fatal", "overflow"]:
                        exception_type = f"{w.capitalize()}Error"
                        break

    # 2. Extract Stack Frames (Code Path)
    # Java style: at com.example.Class.method(File.java:123)
    # Python style: File "file.py", line 123, in method
    # Generic style: file.ext:123
    code_path: List[str] = []
    failure_point = "Unknown Line / Function"
    
    java_frame_pat = r'at\s+([a-zA-Z0-9_$.]+)\.([a-zA-Z0-9_$]+)\(([^:]+):(\d+)\)'
    py_frame_pat = r'File\s+"([^"]+)",\s+line\s+(\d+),\s+in\s+([a-zA-Z0-9_]+)'
    generic_frame_pat = r'([a-zA-Z0-9_./\\]+\.[a-zA-Z0-9]+):(\d+)'

    for line in lines:
        j_match = re.search(java_frame_pat, line)
        if j_match:
            cls_name, method_name, file_name, line_no = j_match.groups()
            frame_str = f"{file_name}:{line_no} ({method_name})"
            code_path.append(frame_str)
            continue
            
        p_match = re.search(py_frame_pat, line)
        if p_match:
            file_name, line_no, func_name = p_match.groups()
            short_file = os.path.basename(file_name)
            frame_str = f"{short_file}:{line_no} ({func_name})"
            code_path.append(frame_str)
            continue

        g_match = re.search(generic_frame_pat, line)
        if g_match:
            file_path, line_no = g_match.groups()
            short_file = os.path.basename(file_path)
            frame_str = f"{short_file}:{line_no}"
            if frame_str not in code_path:
                code_path.append(frame_str)

    if code_path:
        failure_point = code_path[0]  # First identified stack frame is the origin point

    # 3. Error Summary Extraction
    error_summary = "No detailed error message header found."
    for line in lines:
        line_s = line.strip()
        if any(k in line_s for k in ["Exception:", "Error:", "ERROR", "FATAL", "Caused by:"]):
            error_summary = line_s[:150]
            break
    if error_summary == "No detailed error message header found." and lines:
        error_summary = lines[0][:150]

    return LogAnalysisResult(
        exception_type=exception_type,
        failure_point=failure_point,
        affected_code_path=code_path[:5],  # Top 5 most relevant frames
        error_summary=error_summary,
        used_fallback=True
    )

def run_log_analysis_agent(
    raw_text: str,
    cleaned_text: Optional[str] = None
) -> LogAnalysisResult:
    """
    Log Analysis Agent: Parses raw stack trace / error message and extracts:
    - Exception Type
    - Failure Point (file/function/line)
    - Affected Code Path (call stack sequence)
    - Error Summary
    
    Uses regex stack parsing as baseline, enhanced with LangChain extraction if LLM key is configured.
    """
    text_to_analyze = raw_text or cleaned_text or ""
    
    # Run structured regex baseline
    regex_res = _parse_stack_trace_regex(text_to_analyze)
    
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        return regex_res

    try:
        from langchain_core.prompts import PromptTemplate
        from langchain_core.output_parsers import JsonOutputParser
        
        if os.getenv("GEMINI_API_KEY"):
            from langchain_google_genai import ChatGoogleGenerativeAI
            llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", google_api_key=os.getenv("GEMINI_API_KEY"))
        else:
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(model="gpt-3.5-turbo", openai_api_key=os.getenv("OPENAI_API_KEY"))

        parser = JsonOutputParser(pydantic_object=LogAnalysisResult)
        
        prompt = PromptTemplate(
            template=(
                "You are an expert Log & Stack Trace Analysis AI Agent.\n"
                "Extract structured log details from the following log/stack trace text.\n\n"
                "Log Text:\n{log_text}\n\n"
                "{format_instructions}\n"
            ),
            input_variables=["log_text"],
            partial_variables={"format_instructions": parser.get_format_instructions()}
        )

        chain = prompt | llm | parser
        res_dict = chain.invoke({"log_text": text_to_analyze[:2000]})
        
        # Remove any extra keys the LLM may have added
        valid_keys = LogAnalysisResult.model_fields.keys()
        res_dict = {k: v for k, v in res_dict.items() if k in valid_keys}
        res_dict["used_fallback"] = False
        return LogAnalysisResult(**res_dict)

    except Exception:
        # Graceful fallback to regex parsing
        return regex_res
