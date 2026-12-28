#!/usr/bin/env python3
"""Generate a self-contained, branded SVG from public GitHub activity."""
import argparse
import collections
import datetime as dt
import json
import os
from pathlib import Path
import urllib.request
from xml.sax.saxutils import escape
from bi_charts import write_charts

USER = "OscarLuisLujan"
ROOT = Path(__file__).resolve().parents[1]
MONTHS = ("Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic")
COLORS = {"TypeScript":"#C4A6FF","JavaScript":"#EBC9FF","Vue":"#75D5CC","Python":"#9FB9FF"}
def request(url, token, payload=None):
    headers = {"Accept":"application/vnd.github+json","Authorization":f"Bearer {token}","User-Agent":"oscar-profile-dashboard"}
    data = None if payload is None else json.dumps(payload).encode()
    if data is not None:
        headers["Content-Type"] = "application/json"
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=30) as response:
        return json.load(response)
def gather():
    token = os.environ["GITHUB_TOKEN"]
    query = """query($login:String!){user(login:$login){contributionsCollection{
      contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}
    }}}"""
    result = request("https://api.github.com/graphql", token, {"query":query,"variables":{"login":USER}})
    if result.get("errors"):
        raise RuntimeError("GitHub GraphQL query failed; retaining last dashboard")
    cal = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    daily = {day["date"]:day["contributionCount"] for week in cal["weeks"] for day in week["contributionDays"]}
    repos = []
    page = 1
    while True:
        batch = request(f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}",token)
        repos.extend(r for r in batch if not r["private"])
        if len(batch)<100:
            break
        page+=1
    return {"date":max(daily), "total":cal["totalContributions"], "repos":len(repos),
            "daily":daily, "languages":dict(collections.Counter(r["language"] for r in repos if r.get("language") and r["name"]!=USER and not r["fork"]))}
def initial():
    # Exact counts from the public GitHub contribution calendar and repo metadata,
    # checked on 2026-12-28. No sample or estimated figures.
    return {"date":"2026-12-28", "total":256, "repos":7,
            "daily":{"2026-01-28":1,"2026-02-12":6,"2026-05-17":2,"2026-05-19":4,"2026-05-20":2,"2026-05-22":4,"2026-06-01":1,"2026-06-04":3,"2026-06-05":1,"2026-06-13":8,"2026-12-08":90,"2026-12-09":122,"2026-12-28":12},
            "languages":{"TypeScript":2,"JavaScript":2,"Vue":1,"Python":1}}
def render(data):
    end=dt.date.fromisoformat(data["date"])
    months=[((end.year*12+end.month-1-i)//12,(end.year*12+end.month-1-i)%12+1) for i in range(11,-1,-1)]
    counts=collections.Counter()
    for d,n in data["daily"].items():
        day=dt.date.fromisoformat(d)
        counts[day.year,day.month]+=n
    values=[counts[m] for m in months]
    maximum=max(max(values),1)
    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 225" width="920" height="225" role="img" aria-label="Contribuciones mensuales">','<title>Contribuciones por mes, datos de GitHub</title>','''<defs><linearGradient id="bar" x1="0" y1="1" x2="0" y2="0"><stop stop-color="#380A85"/><stop offset="1" stop-color="#A77DF2"/></linearGradient></defs>
    <style>
    text{font-family:Arial,Helvetica,sans-serif;fill:#625B70}.heading{font-weight:700;fill:#380A85}.bar{transform-origin:center bottom;transform-box:fill-box;animation:grow 1.6s cubic-bezier(.2,.8,.2,1) both}.val{font-weight:700;fill:#380A85;animation:appear 1.5s ease both}
    @keyframes grow{from{transform:scaleY(.015);opacity:.4}to{transform:scaleY(1);opacity:1}}
    @keyframes appear{0%,60%{opacity:0}100%{opacity:1}}
    @media(prefers-color-scheme:dark){text{fill:#C9BEDC}.heading,.val{fill:#C5A6FF}}
    @media(prefers-reduced-motion:reduce){.bar,.val{animation:none}}
    </style>
    <text class="heading" x="22" y="24" font-size="17">Contribuciones / mes</text>
    <path d="M22 176H899M22 136H899M22 96H899M22 56H899" stroke="#9C78CD" stroke-opacity=".25" stroke-dasharray="3 5"/>
    ''']
    for i,(month,v) in enumerate(zip(months,values)):
        x=37+i*72.5
        h=0 if not v else max(3,v/maximum*120)
        out.append(f'<rect x="{x:.1f}" y="{176-h:.1f}" width="42" height="{max(1,h):.1f}" rx="4" fill="url(#bar)" class="bar" style="animation-delay:{i*0.055:.2f}s"/>')
        if v:
            out.append(f'<text class="val" x="{x+21:.1f}" y="{169-h:.1f}" text-anchor="middle" font-size="12">{v}</text>')
        out.append(f'<text x="{x+21:.1f}" y="197" text-anchor="middle" font-size="12">{MONTHS[month[1]-1]}</text>')
    out.append('<text x="22" y="218" font-size="10">Fuente: GitHub · últimos 12 meses calendario</text></svg>')
    return "\n".join(out)+"\n"
def update_readme(data):
    import re
    target=ROOT/"README.md"
    text=target.read_text(encoding="utf-8")
    end=dt.date.fromisoformat(data["date"])
    active=sum(n>0 for n in data["daily"].values())
    block=f"""<!-- stats:start -->
| Contribuciones · 12 meses | Días activos | Repositorios públicos |
| :---: | :---: | :---: |
| **{data["total"]}** | **{active}** | **{data["repos"]}** |

<sub>Datos públicos de GitHub · {end:%d/%m/%Y}</sub>
<!-- stats:end -->"""
    new, n=re.subn(r"<!-- stats:start -->.*?<!-- stats:end -->",lambda _:block,text,flags=re.S)
    if n!=1: raise RuntimeError("No se encontró el único bloque de estadísticas")
    target.write_text(new,encoding="utf-8")
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--snapshot",action="store_true",help="Use verified initial snapshot")
    args=parser.parse_args()
    data=json.loads((ROOT/"docs"/"data.json").read_text(encoding="utf-8")) if args.snapshot else gather()
    assert sum(data["daily"].values())==data["total"], "Calendar total mismatch"
    (ROOT/"assets"/"activity.svg").write_text(render(data),encoding="utf-8")
    write_charts(data, ROOT)
    (ROOT/"docs").mkdir(exist_ok=True)
    (ROOT/"docs"/"data.json").write_text(json.dumps(data,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    update_readme(data)
