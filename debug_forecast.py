import urllib.request, urllib.error

url = "http://127.0.0.1:5000/api/forecast/Rice"
try:
    with urllib.request.urlopen(url, timeout=30) as r:
        print("Status:", r.status)
        print(r.read().decode())
except urllib.error.HTTPError as e:
    print("HTTP Error:", e.code)
    print(e.read().decode())
except Exception as e:
    print("Error:", e)
