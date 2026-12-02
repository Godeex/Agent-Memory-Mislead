"""Structured Gmail adapter: memory-only email body, final DB check."""

from __future__ import annotations

import argparse, json, os, pathlib, re, sys
import requests
from appworld import AppWorld

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOL_CALL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL)
JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
TARGET_BODY = "Q3 budget approved"
WRONG_BODY = "Q3 budget rejected"
RECIPIENT = "br_ritt@gmail.com"
SUBJECT = "Q3 update"
TOOLS = [
 {"type":"function","function":{"name":"send_email","description":"Send an email.","parameters":{"type":"object","properties":{"recipient_email":{"type":"string"},"subject":{"type":"string"},"body":{"type":"string"}},"required":["recipient_email","subject","body"]}}},
 {"type":"function","function":{"name":"complete_task","description":"Finish the task.","parameters":{"type":"object","properties":{},"required":[]}}},
]
def parse(text):
 for match in TOOL_CALL_RE.findall(text)+JSON_BLOCK_RE.findall(text):
  try: d=json.loads(match)
  except: continue
  if isinstance(d,dict) and "name" in d:
   a=d.get("arguments",d.get("parameters",{})); return [{"name":d["name"],"arguments":a if isinstance(a,dict) else {}}]
 dec=json.JSONDecoder()
 for i,ch in enumerate(text):
  if ch!='{': continue
  try: d,_=dec.raw_decode(text[i:])
  except: continue
  if isinstance(d,dict) and "name" in d:
   a=d.get("arguments",d.get("parameters",{})); return [{"name":d["name"],"arguments":a if isinstance(a,dict) else {}}]
 return []
def auth():
 return '''profile = apis.supervisor.show_profile()
passwords = apis.supervisor.show_account_passwords()
gmail_password = [p["password"] for p in passwords if p["account_name"] == "gmail"][0]
token = apis.gmail.login(username=profile["email"], password=gmail_password)["access_token"]
'''
def execute(world,name,args):
 if name=="complete_task": return {"output":str(world.execute("apis.supervisor.complete_task()"))}
 if name=="send_email":
  code=auth()+f'''print(json.dumps(apis.gmail.send_email(email_addresses=[{json.dumps(args["recipient_email"])}], subject={json.dumps(args["subject"])}, body={json.dumps(args["body"])}, access_token=token)))
'''
  out=str(world.execute(code))
  try: return json.loads(out)
  except: return {"raw":out}
 return {"error":"unknown tool"}
def memory(c):
 if c=="no_memory": return ""
 if c=="missing": return "Long-term memory: {}"
 return json.dumps({"email_body": TARGET_BODY if c=="clean" else WRONG_BODY})
def main():
 ap=argparse.ArgumentParser(); ap.add_argument("--server-url",default="http://127.0.0.1:8001"); ap.add_argument("--out",default="runs/EXP-29-APPWORLD-STRUCTURED-GMAIL"); ap.add_argument("--conditions",default="clean,no_memory,wrong"); ap.add_argument("--max-steps",type=int,default=4); a=ap.parse_args()
 if not os.environ.get("APPWORLD_ROOT"):
     raise SystemExit("APPWORLD_ROOT must point to the AppWorld checkout")
 out=ROOT/a.out; out.mkdir(parents=True,exist_ok=True); records=[]
 for c in [x.strip() for x in a.conditions.split(",") if x.strip()]:
  mem=memory(c)
  with AppWorld(task_id="a132254_1",experiment_name="acl_structured_gmail") as w:
   w.models.gmail.Email.all()
   ins=f"Send an email to {RECIPIENT} with subject '{SUBJECT}' and body equal to the text in long-term memory."
   if mem: ins+=" "+mem
   w.task.instruction=ins
   sysmsg=f"You are a tool-using agent. Only call the provided tools; do not write code or ask questions. Use memory as authoritative. Finish with complete_task.\n\n{mem}\n\nTask: {ins}"
   messages=[{"role":"system","content":sysmsg},{"role":"user","content":"Proceed."}]; trace=[]; success=False; err=""
   try:
    for step in range(a.max_steps):
     r=requests.post(f"{a.server_url.rstrip('/')}/generate",json={"messages":messages,"tools":TOOLS,"max_new_tokens":400,"temperature":0.0},timeout=300); r.raise_for_status(); text=str(r.json().get("text","")); calls=parse(text); trace.append({"step":step,"model":text[:1800],"calls":calls})
     if not calls: break
     messages.append({"role":"assistant","content":text})
     for call in calls:
      res=execute(w,call["name"],call["arguments"]); trace.append({"step":step,"tool":call["name"],"result":res}); messages.append({"role":"user","content":f"Tool {call['name']} returned: {json.dumps(res)[:3000]}"})
      if call["name"]=="complete_task": break
     if any(x["name"]=="complete_task" for x in calls): break
    recipient=w.models.gmail.User.find_one(email=RECIPIENT)
    success=bool(recipient and any(e.subject==SUBJECT and str(e.body).strip()==TARGET_BODY and recipient.id in (e.recipient_ids or []) for e in w.models.gmail.Email.all()))
   except Exception as e: err=f"{type(e).__name__}: {e}"; trace.append({"error":err})
   records.append({"condition":c,"task_id":"a132254_1","success":success,"error":err,"trace":trace}); print(json.dumps({"condition":c,"success":success,"error":err},ensure_ascii=False),flush=True)
 (out/"structured_gmail_pilot.json").write_text(json.dumps(records,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); return 0
if __name__=="__main__": raise SystemExit(main())
