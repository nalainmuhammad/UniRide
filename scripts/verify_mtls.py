"""Exercise the private TLS boundary; run with the C# mTLS listener on port 5050."""
import json,ssl,urllib.request,urllib.error,http.client
from pathlib import Path
root=Path(__file__).resolve().parent.parent
values=dict(line.split("=",1) for line in (root/".env").read_text().splitlines() if "=" in line and not line.startswith("#"))
certs=root/".local/certs"
def context(client=True):
    value=ssl.create_default_context(cafile=str(certs/"ca.crt"))
    if client:value.load_cert_chain(str(certs/"client.crt"),str(certs/"client.key"))
    return value
url="https://127.0.0.1:5050/api/dsa/stops/nearest"
payload=json.dumps({"latitude":33,"longitude":73,"k":1,"stops":[{"id":1,"name":"Test gate","latitude":33.001,"longitude":73.001}]}).encode()
req=urllib.request.Request(url,data=payload,headers={"Content-Type":"application/json","X-Internal-Api-Key":values["DSA_INTERNAL_API_KEY"]})
with urllib.request.urlopen(req,context=context(),timeout=10) as response:
    result=json.load(response)
    assert result["nearestStops"][0]["id"]==1
try:
    urllib.request.urlopen(req,context=context(False),timeout=10)
    raise AssertionError("Client without a certificate was accepted")
except (urllib.error.URLError,ssl.SSLError,ConnectionError,http.client.RemoteDisconnected):
    pass
bad=urllib.request.Request(url,data=payload,headers={"Content-Type":"application/json","X-Internal-Api-Key":"invalid"})
try:
    urllib.request.urlopen(bad,context=context(),timeout=10)
    raise AssertionError("Incorrect API key accepted")
except urllib.error.HTTPError as error:
    assert error.code==401
result={"status":"PASS","trusted_client_and_key":"accepted","no_client_certificate":"rejected","incorrect_internal_key":"rejected"}
(root/".local/mtls-validation.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
print(json.dumps(result))

