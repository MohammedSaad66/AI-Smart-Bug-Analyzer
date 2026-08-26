import json
import urllib.request

API_URL = "http://127.0.0.1:8000/api/bugs/submit-text"

# Test Bug Report 1: Java NullPointerException
payload1 = {
    "title": "NullPointerException in Auth Filter",
    "text": (
        "2026-07-30 10:15:22 ERROR [main] c.a.u.UserAuthService - Authentication failed\n"
        "java.lang.NullPointerException: Cannot invoke \"String.equals(Object)\" because \"tokenHeader\" is null\n"
        "\tat com.auth.UserAuthService.validateToken(UserAuthService.java:42)\n"
        "\tat com.api.SecurityFilter.doFilter(SecurityFilter.java:18)\n"
        "\tat org.apache.catalina.core.ApplicationFilterChain.internalDoFilter(ApplicationFilterChain.java:193)"
    )
}

# Test Bug Report 2: Python KeyError
payload2 = {
    "title": "KeyError in User Profile API",
    "text": (
        "2026-08-02 11:00:15 ERROR [uvicorn.error] Exception in ASGI application\n"
        "Traceback (most recent call last):\n"
        "  File \"app/controllers/user_api.py\", line 56, in get_user_profile\n"
        "    user_id = request.json['user_id']\n"
        "KeyError: 'user_id'\n"
        "Failed to fetch profile for payload."
    )
}

def send_submission(payload, test_num):
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(API_URL, data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as resp:
        res_json = json.loads(resp.read().decode('utf-8'))
        print(f"=== TEST SUBMISSION {test_num}: {payload['title']} ===")
        print(json.dumps(res_json, indent=2))
        print("\n")

if __name__ == "__main__":
    send_submission(payload1, 1)
    send_submission(payload2, 2)
