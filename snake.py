import json, os, urllib.request
from collections import deque

USER = os.environ["USERNAME"]
QUERY = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
weeks{contributionDays{weekday contributionLevel}}}}}}"""

def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    data = json.load(urllib.request.urlopen(req))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {(x, d["weekday"]): d["contributionLevel"]
            for x, w in enumerate(weeks) for d in w["contributionDays"]}

def route(grid):
    """Visit every reachable blank square without ever entering a green one."""
    blank = {c for c, level in grid.items() if level == "NONE"}
    if not blank:
        return []
    path = [min(blank)]
    todo = blank - {path[0]}
    while todo:
        start = path[-1]
        prev = {start: None}
        queue = deque([start])
        found = None
        while queue and not found:
            x, y = queue.popleft()
            for n in ((x, y+1), (x, y-1), (x+1, y), (x-1, y)):
                if n in blank and n not in prev:
                    prev[n] = (x, y)
                    if n in todo:
                        found = n
                        break
                    queue.append(n)
        if not found:          # remaining blanks are walled in by green
            break
        step, part = found, []
        while step != start:
            part.append(step)
            step = prev[step]
        path += part[::-1]
        todo -= set(part)
    return path

def draw(grid, path, colors, snake):
    width = (max(x for x, _ in grid) + 1) * 15 + 5
    n = len(path)
    dur = f"{max(n, 1) * 0.12:.2f}s"
    first = {}
    for i, c in enumerate(path):
        first.setdefault(c, i)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 110" width="{width}" height="110">']
    for c, level in sorted(grid.items()):
        x, y = c[0] * 15 + 5, c[1] * 15 + 5
        rect = f'<rect x="{x}" y="{y}" width="11" height="11" rx="2" fill="{colors[level]}"'
        if level == "NONE" and first.get(c, 0) > 0:
            out.append(rect + f'><animate attributeName="opacity" values="1;0.2" keyTimes="0;{first[c]/n:.5f}" '
                       f'calcMode="discrete" dur="{dur}" repeatCount="indefinite"/></rect>')
        else:
            out.append(rect + '/>')
    if path:
        for seg in range(3, -1, -1):
            pts = [path[max(i - seg, 0)] for i in range(n)]
            size = 13 - seg
            pad = (11 - size) / 2
            xs = ";".join(f"{p[0]*15+5+pad:g}" for p in pts)
            ys = ";".join(f"{p[1]*15+5+pad:g}" for p in pts)
            out.append(f'<rect width="{size}" height="{size}" rx="4" fill="{snake}">'
                       f'<animate attributeName="x" values="{xs}" dur="{dur}" repeatCount="indefinite"/>'
                       f'<animate attributeName="y" values="{ys}" dur="{dur}" repeatCount="indefinite"/></rect>')
    out.append("</svg>")
    return "".join(out)

LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
THEMES = {
    "snake.svg": ["#d0d7de", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
    "snake-dark.svg": ["#30363d", "#0e4429", "#006d32", "#26a641", "#39d353"],
}

if __name__ == "__main__":
    grid = fetch()
    path = route(grid)
    os.makedirs("dist", exist_ok=True)
    for name, palette in THEMES.items():
        with open("dist/" + name, "w") as f:
            f.write(draw(grid, path, dict(zip(LEVELS, palette)), "#8b5cf6"))
