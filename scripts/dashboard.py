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
    day=dt.date.fromisoformat(data["date"])
    months=[( (day.year*12+day.month-1-i)//12, (day.year*12+day.month-1-i)%12+1 ) for i in range(11,-1,-1)]
    monthly=collections.Counter()
    for k, count in data["daily"].items():
        d=dt.date.fromisoformat(k)
        monthly[d.year,d.month]+=count
    totals=[monthly[m] for m in months]
    active=sum(n>0 for n in data["daily"].values())
    langs=sorted(data["languages"].items(),key=lambda x:(-x[1],x[0]))
    count=sum(v for _,v in langs)
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="438" viewBox="0 0 960 438" role="img" aria-label="Dashboard de actividad pública de GitHub">']
    out.append(f'<title>{data["total"]} contribuciones en el calendario de GitHub, {active} días activos, {data["repos"]} repositorios públicos. Datos al {data["date"]}.</title>')
    out.append('''<defs>
    <linearGradient id="dashboard" x2="1" y2="1"><stop stop-color="#180E35"/><stop offset="1" stop-color="#391B67"/></linearGradient>
    <linearGradient id="metric" x2="1" y2="1"><stop stop-color="#502A90"/><stop offset="1" stop-color="#382061"/></linearGradient>
    <linearGradient id="bar" x2="0" y2="1"><stop stop-color="#E5C6FF"/><stop offset="1" stop-color="#9369DC"/></linearGradient>
    </defs>
    <style>.bar{transform-box:fill-box;transform-origin:center bottom;animation:rise .85s ease-out both}@keyframes rise{from{transform:scaleY(.02);opacity:.4}to{transform:scaleY(1);opacity:1}}@media(prefers-reduced-motion:reduce){.bar{animation:none}}</style>
    <rect width="960" height="438" rx="18" fill="url(#dashboard)"/>
    <g font-family="Arial, Helvetica, sans-serif">
    <text x="25" y="33" fill="#F4E9FF" font-size="20" font-weight="700">Actividad en GitHub</text>
    <circle cx="719" cy="27" r="4" fill="#AEEFD2"/>''')
    out.append(f'<text x="733" y="32" fill="#D9C7F7" font-size="13">Al {day.day:02d}/{day.month:02d}/{day.year}</text>')
    for i,(val,name,sub) in enumerate([(data["total"],"Contribuciones","Últimos 12 meses"),(active,"Días activos","En el calendario"),(data["repos"],"Repositorios públicos","Propios, incluido perfil")]):
        x=24+i*308
        out.append(f'<rect x="{x}" y="49" width="296" height="101" rx="12" fill="url(#metric)" stroke="#A57DDD" stroke-opacity=".35"/>'
                   f'<text x="{x+17}" y="76" font-size="15" font-weight="600" fill="#E4D3FF">{name}</text>'
                   f'<text x="{x+17}" y="119" font-size="40" font-weight="800" fill="#FFFFFF">{val}</text>'
                   f'<text x="{x+17}" y="138" font-size="12" fill="#DCCBF5">{sub}</text>')
    out.append('''<rect x="24" y="165" width="574" height="240" rx="12" fill="#251747" stroke="#9369DC" stroke-opacity=".32"/>
    <rect x="610" y="165" width="326" height="240" rx="12" fill="#251747" stroke="#9369DC" stroke-opacity=".32"/>
    <text x="42" y="193" font-weight="700" font-size="18" fill="#F5EFFF">Contribuciones por mes</text><text x="42" y="212" font-size="12" fill="#C9B7E7">12 meses calendario · conteo real</text>
    <text x="629" y="193" font-size="18" font-weight="700" fill="#F5EFFF">Lenguaje principal</text><text x="629" y="212" font-size="12" fill="#C9B7E7">Por repositorio de código propio</text>''')
    mx=max(max(totals),1)
    for i in range(4):
        y=226+i*43
        out.append(f'<path d="M48 {y}H575" stroke="#F0DFFF" stroke-opacity=".11" stroke-dasharray="3 5"/>')
    for i,(m,v) in enumerate(zip(months,totals)):
        x=55+i*43.4
        h=0 if v==0 else max(3,v/mx*119)
        y=355-h
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="25" height="{max(h,1):.1f}" rx="4" fill="{"url(#bar)" if v else "#50406D"}" class="bar"/>')
        if v:
            out.append(f'<text x="{x+12.5:.1f}" y="{y-7:.1f}" font-size="12" fill="#F9EEFF" font-weight="700" text-anchor="middle">{v}</text>')
        out.append(f'<text x="{x+12.5:.1f}" y="378" font-size="11.5" fill="#CDBBEF" text-anchor="middle">{MONTHS[m[1]-1]}</text>')
    # Show up to four most frequent languages and combine any remainder.
    top=langs[:4]
    if len(langs)>4:
        top=langs[:3]+[("Otros",sum(v for _,v in langs[3:]))]
    for i,(lang,v) in enumerate(top):
        y=238+i*37
        col=COLORS.get(lang,"#D3B3FF")
        out.append(f'<text x="629" y="{y}" font-size="14" fill="#F7F1FF">{escape(lang)}</text>'
                   f'<text x="916" y="{y}" text-anchor="end" fill="#E5D5FF" font-size="13" font-weight="700">{v} / {count}</text>'
                   f'<rect x="629" y="{y+7}" width="287" height="7" rx="3.5" fill="#4A376E"/>'
                   f'<rect x="629" y="{y+7}" width="{287*v/max(count,1):.1f}" height="7" rx="3.5" fill="{col}"/>')
    if not top:
        out.append('<text x="629" y="255" font-size="13" fill="#CDBBEF">Sin repositorios con lenguaje identificado.</text>')
    out.append('<text x="25" y="424" font-size="11" fill="#CDBBEF">Fuente: GitHub · Calendario de contribuciones y repositorios públicos. Lenguaje principal no equivale a dominio.</text></g></svg>')
    return "\n".join(out)+"\n"
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--snapshot",action="store_true",help="Use the verified initial snapshot")
    args=parser.parse_args()
    data=initial() if args.snapshot else gather()
    assert sum(data["daily"].values())==data["total"], "Calendar total mismatch"
    target=ROOT/"assets"/"dashboard.svg"
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(render(data),encoding="utf-8")
