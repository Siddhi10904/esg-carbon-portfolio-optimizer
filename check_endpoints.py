import urllib.request, json

endpoints = [
    "http://127.0.0.1:5000/api/health",
    "http://127.0.0.1:5000/api/dashboard/stats",
    "http://127.0.0.1:5000/api/market/listings",
    "http://127.0.0.1:5000/api/market/stats",
    "http://127.0.0.1:5000/api/esg/scores",
    "http://127.0.0.1:5000/api/crops/performance",
    "http://127.0.0.1:5000/api/mrv/reports",
    "http://127.0.0.1:5000/api/forecast/Rice",
    "http://127.0.0.1:5000/api/portfolio/optimize?algorithm=quantum",
    "http://127.0.0.1:5000/api/portfolio/compare",
]

for url in endpoints:
    name = url.split("/api/")[1]
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            data = json.loads(r.read())
            if isinstance(data, dict):
                keys = list(data.keys())
            else:
                keys = f"[list len={len(data)}]"
            print(f"  OK  {name:<45} -> {keys}")
    except Exception as e:
        print(f"  ERR {name:<45} -> {e}")
