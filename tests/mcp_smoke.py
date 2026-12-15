import json, subprocess, threading, queue
p=subprocess.Popen(["node","vendor/playwright-mcp/cli.js","--headless","--isolated"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
q=queue.Queue()
def read():
    for line in p.stdout:
        try: q.put(json.loads(line))
        except ValueError: continue
threading.Thread(target=read,daemon=True).start()
def send(msg):
    p.stdin.write(json.dumps({"jsonrpc":"2.0",**msg})+"\n"); p.stdin.flush()
def request(i,method,params):
    send({"id":i,"method":method,"params":params})
    while True:
        msg=q.get(timeout=60)
        if msg.get("id")==i:
            assert "error" not in msg,msg
            return msg["result"]
try:
    request(1,"initialize",{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"agnostic-smoke","version":"1"}})
    send({"method":"notifications/initialized"})
    tools=request(2,"tools/list",{})["tools"]
    assert any(t["name"]=="browser_navigate" for t in tools)
    result=request(3,"tools/call",{"name":"browser_navigate","arguments":{"url":"data:text/html,<h1>agnostic-browser-marker</h1>"}})
    assert not result.get("isError"),result
    assert "agnostic-browser-marker" in json.dumps(result)
finally:
    p.terminate()
    try:p.wait(timeout=10)
    except subprocess.TimeoutExpired:p.kill();p.wait()
