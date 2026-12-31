import json, os, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY = os.environ.get("ANTHROPIC_API_KEY")
FILES = {"/": "index.html", "/index.html": "index.html", "/catalog.js": "catalog.js", "/questions-math.js": "questions-math.js"}

def ask_ai(system, prompt):
    body = json.dumps({"model": "claude-haiku-5-5", "max_tokens": 3000, "system": system,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", body,
        {"x-api-key": KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return "".join(b.get("text", "") for b in json.load(r)["content"])

class Handler(BaseHTTPRequestHandler):
    def send(self, code, data, kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(data if isinstance(data, bytes) else json.dumps(data).encode())

    def do_GET(self):
        name = FILES.get(self.path.split("?")[0])
        if not name:
            return self.send(404, {"error": "not found"})
        with open(name, "rb") as f:
            self.send(200, f.read(), "text/javascript" if name.endswith("js") else "text/html")

    def do_POST(self):
        if not KEY:
            return self.send(500, {"error": "ANTHROPIC_API_KEY-ը սահմանված չէ"})
        try:
            size = int(self.headers.get("Content-Length", 0))
            if size > 10000:
                return self.send(413, {"error": "Հարցը շատ երկար է"})
            d = json.loads(self.rfile.read(size))
            system = "Դու դպրոցականների ուսուցիչ ես։ Պատասխանիր հայերեն, պարզ և կարճ, միայն ուսման թեմաներով։ Թեմա՝ " + d["topic"]
            if self.path == "/api/ask":
                return self.send(200, {"answer": ask_ai(system, d["question"])})
            if self.path == "/api/quiz":
                out = ask_ai(system, 'Կազմիր 5 թեստային հարց այս թեմայից։ Վերադարձրու միայն JSON զանգված՝ '
                    '[{"q":"հարց","options":["ա","բ","գ","դ"],"correct":0}]։ correct-ը ճիշտ տարբերակի ինդեքսն է (0-3)։')
                return self.send(200, {"questions": json.loads(out[out.find("["):out.rfind("]") + 1])})
            self.send(404, {"error": "not found"})
        except Exception as e:
            print(e)
            self.send(500, {"error": "Չստացվեց, փորձիր նորից"})

ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()