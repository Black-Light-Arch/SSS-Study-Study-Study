"""
SSS — Study, Study and Study
Desktop app: PyWebView + Ollama (local AI) + Wikipedia research
"""
import webview
import sys
import os
import time
import json
import urllib.request
import urllib.parse
import urllib.error
import subprocess
import threading

OLLAMA = "http://localhost:11434"

# ── Resource path (works in dev + PyInstaller EXE) ────────────────────────────
def res(rel):
    base = sys._MEIPASS if hasattr(sys, '_MEIPASS') else os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, rel)

# ── Ollama helpers ─────────────────────────────────────────────────────────────
def ollama_alive():
    try:
        urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=2)
        return True
    except:
        return False

def try_start_ollama():
    try:
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        subprocess.Popen(["ollama", "serve"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=flags)
        time.sleep(3)
    except FileNotFoundError:
        pass

# ── Python ↔ JS API ───────────────────────────────────────────────────────────
class SSSAPI:

    # ── Ollama status & models ────────────────────────────────────────────────
    def check_ollama(self):
        if not ollama_alive():
            try_start_ollama()
        return ollama_alive()

    def get_models(self):
        try:
            with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=5) as r:
                data = json.loads(r.read())
                models = [m["name"] for m in data.get("models", [])]
                return json.dumps({"ok": True, "models": models})
        except Exception as e:
            return json.dumps({"ok": False, "error": str(e)})

    # ── Local AI generate ─────────────────────────────────────────────────────
    def generate(self, model, prompt, system=""):
        try:
            payload = json.dumps({
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user",   "content": prompt}
                ],
                "stream": False,
                "options": {"temperature": 0.7, "num_predict": 4096}
            }).encode()
            req = urllib.request.Request(
                f"{OLLAMA}/api/chat", data=payload,
                headers={"Content-Type": "application/json"}, method="POST"
            )
            with urllib.request.urlopen(req, timeout=180) as r:
                data = json.loads(r.read())
                text = data.get("message", {}).get("content", "")
                return json.dumps({"ok": True, "text": text})
        except Exception as e:
            return json.dumps({"ok": False, "error": str(e)})

    # ── Check internet ────────────────────────────────────────────────────────
    def check_internet(self):
        try:
            urllib.request.urlopen("https://en.wikipedia.org", timeout=4)
            return True
        except:
            return False

    # ── Wikipedia research ────────────────────────────────────────────────────
    def research_topics(self, topics_json):
        """
        topics_json: JSON array of topic strings
        Returns: JSON { ok, results: [{topic, summary, url}] }
        """
        try:
            topics = json.loads(topics_json)
            results = []
            for topic in topics[:8]:   # cap at 8 topics
                data = self._wiki_fetch(topic)
                results.append(data)
            return json.dumps({"ok": True, "results": results})
        except Exception as e:
            return json.dumps({"ok": False, "error": str(e)})

    def _wiki_fetch(self, query):
        """Fetch Wikipedia summary + intro section for a query."""
        try:
            # Step 1: search Wikipedia
            search_url = (
                "https://en.wikipedia.org/w/api.php?"
                + urllib.parse.urlencode({
                    "action": "query", "list": "search",
                    "srsearch": query, "format": "json", "srlimit": 1
                })
            )
            with urllib.request.urlopen(search_url, timeout=8) as r:
                sdata = json.loads(r.read())
            items = sdata.get("query", {}).get("search", [])
            if not items:
                return {"topic": query, "summary": "", "url": ""}

            title = items[0]["title"]

            # Step 2: get extract (plain text intro)
            extract_url = (
                "https://en.wikipedia.org/w/api.php?"
                + urllib.parse.urlencode({
                    "action": "query", "prop": "extracts",
                    "exintro": True, "explaintext": True,
                    "titles": title, "format": "json"
                })
            )
            with urllib.request.urlopen(extract_url, timeout=8) as r:
                edata = json.loads(r.read())

            pages = edata.get("query", {}).get("pages", {})
            page  = next(iter(pages.values()))
            extract = page.get("extract", "")[:3000]   # first 3000 chars
            page_url = f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title)}"
            return {"topic": query, "title": title, "summary": extract, "url": page_url}

        except Exception as e:
            return {"topic": query, "summary": f"Could not fetch: {e}", "url": ""}

    # ── Cloud API generate (OpenAI / Anthropic / OpenRouter) ─────────────────
    def generate_api(self, provider, api_key, model, prompt, system=""):
        try:
            if provider in ("openai", "openrouter"):
                url = (
                    "https://api.openai.com/v1/chat/completions"
                    if provider == "openai"
                    else "https://openrouter.ai/api/v1/chat/completions"
                )
                payload = json.dumps({
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system or "You are a helpful assistant."},
                        {"role": "user",   "content": prompt}
                    ],
                    "max_tokens": 4096,
                    "temperature": 0.7
                }).encode()
                req = urllib.request.Request(
                    url, data=payload,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {api_key}"
                    }, method="POST"
                )
                with urllib.request.urlopen(req, timeout=120) as r:
                    data = json.loads(r.read())
                    text = data["choices"][0]["message"]["content"]
                    return json.dumps({"ok": True, "text": text})

            elif provider == "anthropic":
                payload = json.dumps({
                    "model": model,
                    "max_tokens": 4096,
                    "system": system or "You are a helpful assistant.",
                    "messages": [{"role": "user", "content": prompt}]
                }).encode()
                req = urllib.request.Request(
                    "https://api.anthropic.com/v1/messages", data=payload,
                    headers={
                        "Content-Type": "application/json",
                        "x-api-key": api_key,
                        "anthropic-version": "2023-06-01"
                    }, method="POST"
                )
                with urllib.request.urlopen(req, timeout=120) as r:
                    data = json.loads(r.read())
                    text = data["content"][0]["text"]
                    return json.dumps({"ok": True, "text": text})

            elif provider == "google":
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model}:generateContent?key={api_key}"
                )
                messages = []
                if system:
                    messages.append({"role": "user",  "parts": [{"text": system}]})
                    messages.append({"role": "model", "parts": [{"text": "Understood."}]})
                messages.append({"role": "user", "parts": [{"text": prompt}]})
                payload = json.dumps({
                    "contents": messages,
                    "generationConfig": {"temperature": 0.7, "maxOutputTokens": 4096}
                }).encode()
                req = urllib.request.Request(
                    url, data=payload,
                    headers={"Content-Type": "application/json"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=120) as r:
                    data = json.loads(r.read())
                    text = data["candidates"][0]["content"]["parts"][0]["text"]
                    return json.dumps({"ok": True, "text": text})

            else:
                return json.dumps({"ok": False, "error": f"Unknown provider: {provider}"})

        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="ignore")[:400]
            return json.dumps({"ok": False, "error": f"HTTP {e.code}: {body}"})
        except Exception as e:
            return json.dumps({"ok": False, "error": str(e)})

    # ── Validate API key with a tiny test call ────────────────────────────────
    def validate_api_key(self, provider, api_key, model):
        test_prompt = "Reply with the single word: OK"
        try:
            result = json.loads(self.generate_api(provider, api_key, model, test_prompt, ""))
            if result.get("ok"):
                return json.dumps({"ok": True})
            return json.dumps({"ok": False, "error": result.get("error", "Unknown error")})
        except Exception as e:
            return json.dumps({"ok": False, "error": str(e)})

    # ── Read uploaded file (base64 → text hint) ───────────────────────────────
    def decode_text_file(self, b64):
        """Return first 6000 chars of a text file."""
        import base64
        try:
            text = base64.b64decode(b64).decode("utf-8", errors="ignore")
            return json.dumps({"ok": True, "text": text[:6000]})
        except Exception as e:
            return json.dumps({"ok": False, "error": str(e)})


# ── Launch ────────────────────────────────────────────────────────────────────
def main():
    api = SSSAPI()
    html = res("index.html")
    win = webview.create_window(
        title="SSS — Study, Study and Study",
        url=f"file:///{html}",
        js_api=api,
        width=1100, height=780,
        min_size=(820, 600),
        background_color="#07080d",
    )
    webview.start(debug=False)

if __name__ == "__main__":
    main()
