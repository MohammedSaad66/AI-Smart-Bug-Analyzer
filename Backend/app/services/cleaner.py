import re

def clean_bug_text(raw_text: str) -> str:
    """
    Cleans raw bug report text or log files:
    1. Replaces null or non-printable characters.
    2. Normalizes carriage returns (\\r\\n -> \\n).
    3. Trims leading/trailing whitespace per line without destroying stack trace indents.
    4. Collapses 3+ consecutive newlines into 2 to keep paragraph formatting clean.
    
    Args:
        raw_text (str): The raw bug report or stack trace string.
        
    Returns:
        str: Cleaned and normalized text.
    """
    if not raw_text:
        return ""
        
    # 1. Remove non-printable / control characters (except newlines and tabs)
    cleaned = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', raw_text)
    
    # 2. Normalize Windows/Mac line endings to standard Unix line endings (\n)
    cleaned = cleaned.replace('\r\n', '\n').replace('\r', '\n')
    
    # 3. Trim trailing spaces on each line
    lines = [line.rstrip() for line in cleaned.split('\n')]
    cleaned = '\n'.join(lines)
    
    # 4. Limit excessive blank lines (more than 2 consecutive newlines -> 2 newlines)
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
    
    return cleaned.strip()

# TODO (Milestone 2): Add log-specific filtering rules (e.g. redact sensitive tokens, anonymize IP addresses)
