"""Multi-Provider LLM Router with streaming support for Groq, Ollama, and Fallbacks."""
import os
import json
import time
import urllib.request
import urllib.error

DEFAULT_MODELS = [
    {"id": "llama-3.3-70b-versatile", "name": "Llama 3.3 70B (Groq Fast)", "provider": "groq"},
    {"id": "mixtral-8x7b-32768", "name": "Mixtral 8x7B (Groq)", "provider": "groq"},
    {"id": "ollama-local", "name": "Local Ollama (localhost:11434)", "provider": "ollama"},
    {"id": "neural-mock", "name": "Pulse Engine (Interactive Mode)", "provider": "mock"}
]

FALLBACK_KNOWLEDGE_BASE = [
    "PulseChat-Studio is active! For real-time streaming: you can connect your free Groq API key in the UI settings or start local Ollama on port 11434.\n\nHere is what makes this architecture unique:\n- **Server-Sent Events (SSE)** token streaming\n- **Transposed Direct Form II** audio integration ready\n- **Sliding-window context budget** management with zero memory leaks.",
    "Binary search operates on sorted arrays with a time complexity of O(log n):\n\n```python\ndef binary_search(arr: list[int], target: int) -> int:\n    left, right = 0, len(arr) - 1\n    while left <= right:\n        mid = (left + right) // 2\n        if arr[mid] == target:\n            return mid\n        elif arr[mid] < target:\n            left = mid + 1\n        else:\n            right = mid - 1\n    return -1\n```\n\nNotice that `mid` calculation is safe from integer overflow.",
    "System Architecture Best Practice:\n\n1. **Decouple Heavy Binaries:** Never commit multi-gigabyte models into Git history; use Git LFS or object stores.\n2. **Lock-Free Concurrency:** In high-speed real-time loops, avoid mutex contention on hot paths.\n3. **Sanitize Everything:** All markdown rendered client-side passes through DOMPurify to guarantee zero XSS."
]

def stream_llm(messages: list, model: str = "llama-3.3-70b-versatile", api_key: str = None):
    """
    Yields token chunks as strings.
    Supports Groq, Ollama, and Mock failover.
    """
    api_key = api_key or os.environ.get("GROQ_API_KEY", "")

    # 1. Try Groq if API Key is available
    if api_key and api_key.startswith("gsk_"):
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        payload = {
            "model": model if model != "neural-mock" else "llama-3.3-70b-versatile",
            "messages": [{"role": m["role"], "content": m["content"]} for m in messages],
            "stream": True,
            "temperature": 0.7
        }
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                for line in resp:
                    line = line.decode("utf-8").strip()
                    if line.startswith("data: ") and line != "data: [DONE]":
                        try:
                            data = json.loads(line[6:])
                            delta = data["choices"][0]["delta"].get("content", "")
                            if delta:
                                yield delta
                        except Exception:
                            continue
            return
        except Exception as e:
            yield f"[Warning: Groq API call failed ({e}). Falling back to internal engine...]\n\n"

    # 2. Try Local Ollama if requested or as fallback
    if model == "ollama-local" or not api_key:
        try:
            ollama_url = "http://localhost:11434/api/chat"
            ollama_payload = {
                "model": "llama3",
                "messages": [{"role": m["role"], "content": m["content"]} for m in messages],
                "stream": True
            }
            req = urllib.request.Request(
                ollama_url,
                data=json.dumps(ollama_payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=2) as resp:
                for line in resp:
                    if line:
                        chunk = json.loads(line.decode("utf-8"))
                        content = chunk.get("message", {}).get("content", "")
                        if content:
                            yield content
                return
        except Exception:
            pass  # Fall through to mock engine

    # 3. Interactive Streaming Fallback
    user_prompt = messages[-1].get("content", "").lower() if messages else ""
    if "python" in user_prompt or "code" in user_prompt or "binary" in user_prompt or "search" in user_prompt:
        response_text = FALLBACK_KNOWLEDGE_BASE[1]
    elif "architect" in user_prompt or "git" in user_prompt or "audio" in user_prompt or "dsp" in user_prompt:
        response_text = FALLBACK_KNOWLEDGE_BASE[2]
    else:
        response_text = FALLBACK_KNOWLEDGE_BASE[0]

    # Simulate realistic token streaming
    words = response_text.split(" ")
    for i, word in enumerate(words):
        yield word + (" " if i < len(words) - 1 else "")
        time.sleep(0.025)
