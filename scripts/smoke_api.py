"""Read-only running-stack and synthetic export verification (no credentials printed)."""
import csv, hashlib, json, os, sys, urllib.request, urllib.error
from pathlib import Path
root = Path(__file__).resolve().parent.parent
credentials = json.loads((root/".local/demo-credentials.json").read_text())
base = os.getenv("UNIRIDE_SMOKE_URL", "http://127.0.0.1:3000/api/v1")
def request(path, token=None, body=None):
    headers = {"Content-Type":"application/json"}
    if token: headers["Authorization"]="Bearer "+token
    req=urllib.request.Request(base+path, data=json.dumps(body).encode() if body is not None else None,headers=headers)
    with urllib.request.urlopen(req,timeout=120) as response: return json.load(response)
results={}
for role in ("admin","driver","student"):
    auth=request("/auth/login/",body={"username":credentials[role],"password":credentials["password"]})
    assert auth["user"]["role"]==role.upper()
    token=auth["access"]
    summary=request("/analytics/dashboard-summary/",token)
    profile=request("/auth/profile/",token)
    results[role]={"role":profile["role"],"attendance_records":summary["attendance"]["total"]}
    if role=="admin":
        routes=request("/transit/routes/?page_size=200",token)["results"]
        students=request("/auth/users/?role=STUDENT&page_size=1",token)
        synthetic=request("/auth/users/?role=STUDENT&search=demo.student0001",token)["results"][0]
        route_id=synthetic["student_profile"]["assigned_route"]
        results["forecast"]=request(f"/analytics/demand-forecast/?route_id={route_id}",token)
        results["usage"]=request("/analytics/student-risks/",token)["model_metadata"]
        results["bottlenecks"]=request(f"/analytics/bottlenecks/?route_id={route_id}",token)
        results["twin"]=request("/analytics/digital-twin/simulate/",token,{"num_buses":12,"arrival_rate":450,"traffic_factor":1,"rain":False})
        stops=request("/transit/stops/?page_size=200",token)["results"]
        results["nearest"]=request(f"/transit/nearest-stops/?lat={stops[0]['latitude']}&lng={stops[0]['longitude']}",token)
        assert not results["nearest"]["fallbackUsed"],"C# integration fell back"
        assert results["forecast"]["status"]=="TRAINED"
        results["student_count"]=students["count"]
# Keep the smoke report aggregate-only; no student risk identities or tokens are written.
output=root/".local/smoke-results.json"
output.write_text(json.dumps(results,indent=2),encoding="utf-8")
print(json.dumps({"status":"PASS","roles":3,"students":results["student_count"],
    "forecast_metrics":results["forecast"]["model_metadata"],"usage_metrics":results["usage"],
    "report":str(output)},indent=2))

