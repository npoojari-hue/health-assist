# time_ask.py - measures answer time for NFR4. Backend (uvicorn) and Ollama must be running.
# usage (project root):  python scripts/time_ask.py
# Run it twice: the first round loads the model into memory and is slower. Report the median of the second round.
import statistics
import time

import requests

B = "http://localhost:8000/api"
QUESTIONS = [
    "How many hours of sleep do adults need?",
    "How much physical activity should adults get each week?",
    "How long should I sit each day at most?",
    "What does Canada's Food Guide say about water?",
    "How much screen time is okay?",
]

requests.post(f"{B}/consent")
for round_no in (1, 2):
    times = []
    for q in QUESTIONS:
        t = time.time()
        r = requests.post(f"{B}/ask", json={"text": q}, timeout=600).json()
        dt = time.time() - t
        times.append(dt)
        print(f"round {round_no}: {dt:5.1f}s  {r['outcome']:<16} {q}")
    print(f"round {round_no} median: {statistics.median(times):.1f}s\n")
