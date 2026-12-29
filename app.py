import os,csv,hashlib,json,re,sqlite3,sys
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse,parse_qs
ROOT=Path(__file__).parent
CATS="Income Rent Groceries,Eating_out Shopping Transport Travel Bills Subscriptions Entertainment Health Education People Cash Wallet Fees Other Investments Transfers".replace(","," ").split()
CATS=[c.replace("_"," ") for c in CATS]
SKIP=("Investments","Transfers")  # money moved, not spent
RULES=[("SALARY|BONUS|INTERESTCREDIT","Income"),("CREDITCARD|OWNAC|PAYMENTRECEIVED","Transfers"),
("MUTUALFUND","Investments"),("LANDLORD","Rent"),("PAYZIP","Wallet"),("ATM","Cash"),("CHARGES|FEE","Fees"),
("DAILYBASKET|FRESHMART","Groceries"),("TEAPOINT|GREENBOWL|SPICEGARDEN|PIZZA|BREWROOM","Eating out"),
("QUICKCAB|METRORAIL|FUEL","Transport"),("SKYWAYS|STAYINN","Travel"),("HOMEKART|STYLESTREET|GADGET|FLORIST","Shopping"),
("STREAMFLIX|TUNEBOX|CLOUDBOX","Subscriptions"),("BROADBAND|POWER|WATER|TALKMOBILE|INSURANCE","Bills"),("CINEPLEX","Entertainment"),
("PHARMACY|CLINIC|GYM","Health"),("BOOKHOUSE|LEARNHUB","Education"),("COLLEAGUE|FRIEND|COUSIN","People")]
LABELS={"FOOD_AND_DRINK":"Eating out","GROCERY":"Groceries","FUEL":"Transport"}
def categorise(desc,label=None):
    key=re.sub(r"[^A-Z]","",desc.upper())
    for pattern,cat in RULES:
        if re.search(pattern,key): return cat
    cat=LABELS.get(label,(label or "").title())
    return cat if cat in CATS else "Other"
def paise(s): return round(float(s.replace(",","") or 0)*100)
def db():
    c=sqlite3.connect(ROOT/"money.db"); c.row_factory=sqlite3.Row
    c.executescript("""CREATE TABLE IF NOT EXISTS tx(id TEXT PRIMARY KEY,date TEXT,description TEXT,account TEXT,amount INTEGER,category TEXT);
    CREATE TABLE IF NOT EXISTS fix(id TEXT PRIMARY KEY,category TEXT);
    CREATE VIEW IF NOT EXISTS v AS SELECT tx.id,date,description,account,amount,COALESCE(fix.category,tx.category) category FROM tx LEFT JOIN fix USING(id);""")
    return c
def read_files():
    previous=None
    with open(ROOT/"data/bank-account.csv",encoding="utf-8-sig",newline="") as f:
        for r in csv.DictReader(f):
            if not r["Txn Date"]: continue  # TOTAL footer
            balance=paise(r["Balance"])
            if "--" in (r["Debit"],r["Credit"]): amount=balance-previous  # recover from balance
            else: amount=paise(r["Credit"])-paise(r["Debit"])
            previous=balance
            d,m,y=r["Txn Date"].split("/")
            key="b:"+hashlib.sha1("|".join(r.values()).encode()).hexdigest()  # identical lines collapse
            yield key,f"{y}-{m}-{d}",r["Description"],"Bank",amount,categorise(r["Description"])
    for t in json.loads((ROOT/"data/credit-card.json").read_text())["transactions"]:
        cat="Transfers" if t["type"]=="payment" else categorise(t["merchant"],t.get("label"))
        yield "c:"+t["id"],t["posted_at"][:10],t["merchant"],"Card",-t["amount_minor"],cat
def load():
    with db() as c: c.executemany("INSERT OR REPLACE INTO tx VALUES(?,?,?,?,?,?)",read_files())
def where(q):
    sql,args=["1"],[]
    for name,clause in (("from","substr(date,1,7)>=?"),("to","substr(date,1,7)<=?"),("account","account=?")):
        if q.get(name): sql.append(clause); args.append(q[name])
    return sql,args
def summary(q):
    sql,args=where(q); months={}; cats={}
    with db() as c:
        for r in c.execute(f"SELECT substr(date,1,7) m,category,SUM(amount) a FROM v WHERE {' AND '.join(sql)} GROUP BY 1,2 ORDER BY 1",args):
            m=months.setdefault(r["m"],{"month":r["m"],"income":0,"expense":0})
            if r["category"] in SKIP: continue
            if r["category"]=="Income": m["income"]+=r["a"]
            else:
                m["expense"]-=r["a"]; cats[r["category"]]=cats.get(r["category"],0)-r["a"]
    return {"months":list(months.values()),"categories":sorted(cats.items(),key=lambda x:-x[1]),"all":CATS}
def transactions(q):
    sql,args=where(q)
    if q.get("category"): sql.append("category=?"); args.append(q["category"])
    if q.get("search"): sql.append("instr(lower(description),lower(?))>0"); args.append(q["search"])
    w=" AND ".join(sql); page=max(int(q.get("page",1)),1)
    with db() as c:
        total=c.execute(f"SELECT COUNT(*) FROM v WHERE {w}",args).fetchone()[0]
        rows=c.execute(f"SELECT * FROM v WHERE {w} ORDER BY date DESC,id LIMIT 50 OFFSET ?",args+[(page-1)*50])
        return {"total":total,"rows":[dict(r) for r in rows]}
class H(BaseHTTPRequestHandler):
    def send(self,body,kind="application/json",code=200):
        data=body if isinstance(body,bytes) else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type",kind); self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        u=urlparse(self.path); q={k:v[0] for k,v in parse_qs(u.query).items()}
        if u.path=="/": return self.send((ROOT/"static/index.html").read_bytes(),"text/html; charset=utf-8")
        route={"/api/summary":summary,"/api/transactions":transactions}.get(u.path)
        self.send(route(q)) if route else self.send({"error":"not found"},code=404)
    def do_POST(self):
        # JSON only, so other websites cannot post here without a CORS preflight
        if self.headers.get("Content-Type")!="application/json": return self.send({"error":"JSON only"},code=415)
        body=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path=="/api/load": load()
        elif self.path=="/api/category" and body.get("category") in CATS:
            with db() as c: c.execute("INSERT OR REPLACE INTO fix SELECT id,? FROM tx WHERE id=?",(body["category"],body["id"]))
        else: return self.send({"error":"bad request"},code=400)
        self.send({"ok":True})
if __name__=="__main__":
    load(); port=int(sys.argv[1]) if len(sys.argv)>1 else int(os.environ.get("PORT",8000))
    print(f"Open http://localhost:{port}",flush=True)
    ThreadingHTTPServer(("0.0.0.0" if "PORT" in os.environ else "127.0.0.1",port),H).serve_forever()
