"""A stub agent over JSON lines. No API calls or vendor SDK."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

def model(messages, schemas):
    """Replace this deterministic stub with your own model adapter."""
    actions = [
        {"action": "evaluate", "policy": []},
        {"action": "evaluate", "policy": [{"tool": "head.scale", "args": {}}]},
        {"action": "commit", "policy": [{"tool": "head.scale", "args": {}}]},
        {"action": "confirm"},
    ]
    return actions[len(messages)]

def main():
    with tempfile.TemporaryDirectory() as directory:
        config = Path(directory) / "config.json"
        config.write_text(json.dumps({"out": str(Path(directory) / "run")}))
        process = subprocess.Popen([sys.executable, "-m", "agentic_model_editing", "serve", str(config)],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        def exchange(request):
            process.stdin.write(json.dumps(request) + "\n")
            process.stdin.flush()
            response = json.loads(process.stdout.readline())
            if not response["ok"]:
                raise RuntimeError(response["error"]["message"])
            return response["result"]
        public_problem = exchange({"action": "problem"})
        practice = exchange({"action": "items", "split": "practice"})
        assert public_problem["splits"]["practice"] == len(practice)
        schemas = exchange({"action": "list_tools"})
        messages = []
        while not messages or messages[-1]["request"]["action"] != "confirm":
            request = model(messages, schemas)
            messages.append({"request": request, "response": exchange(request)})
        process.stdin.close()
        assert process.wait() == 0
        print(messages[-1]["response"]["verdict"]["claim"])

if __name__ == "__main__": main()
