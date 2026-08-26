import urllib.request
import json

url = "http://127.0.0.1:8000/api/bugs/submit-text"

payload = {
    "text": """java.lang.NullPointerException: Cannot invoke "String.equals(Object)" because "tokenHeader" is null
    at com.auth.UserAuthService.validateToken(UserAuthService.java:42)
    at com.api.Filter.doFilter(Filter.java:18)
    at org.apache.catalina.core.ApplicationFilterChain.internalDoFilter(ApplicationFilterChain.java:193)"""
}

headers = {'Content-Type': 'application/json'}
req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers=headers)

try:
    with urllib.request.urlopen(req) as response:
        res_body = response.read().decode('utf-8')
        json_obj = json.loads(res_body)
        print("=== FULL RAW JSON RESPONSE ===")
        print(json.dumps(json_obj, indent=2))
except Exception as e:
    print(f"Error submitting bug report: {e}")
