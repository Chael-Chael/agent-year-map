"""conversations.json -> one standalone HTML page.   python build.py conversations.json template.html out.html
Needs numpy and scipy. File paths, projects and conversation text never reach the page."""
import collections, datetime, json, math, re, sys
import numpy as np
from scipy.spatial import cKDTree

R = 452                                             # radius of the whole picture; the page is 1000 units wide
PAD, HOME_SMALL, HOME_BIG, REPEL = .55, .045, .040, .42
NOT_WORK = re.compile(r'node_modules|/\.claude/|/\.codex/|/skills?/|/memory/|/temp/|/tmp/|tool-results|(claude|agents|readme|lessons)\.md|package(-lock)?\.json', re.I)


def file_links(convs, keep=14):
    """Two conversations are linked when they touched the same files. Rare files count more, writing (3) more than reading (1)."""
    by, weight, best = collections.defaultdict(list), collections.Counter(), collections.defaultdict(list)
    for i, c in enumerate(convs):
        for path, w in c.get('files', {}).items():
            path = path.replace('\\', '/').lower()
            if not NOT_WORK.search(path): by[path].append((i, w))
    for users in by.values():
        if 2 <= len(users) <= 40:                   # a file everybody touches says nothing
            for k, (b, wb) in enumerate(users):
                for a, wa in users[:k]: weight[a, b] += math.sqrt(wa * wb) / math.log2(1 + len(users))
    for (a, b), w in weight.items(): best[a].append((w, a, b)); best[b].append((w, a, b))
    pairs = sorted({(a, b) for l in best.values() for _, a, b in sorted(l, reverse=True)[:keep]})
    if not pairs: return np.zeros((0, 2), int), np.zeros(0)
    w = np.array([weight[p] for p in pairs])
    return np.array(pairs), (w / np.quantile(w, .9985)).clip(0, 1)


def radii(messages, fill=.78):
    """Area ~ messages, with a floor so that short conversations stay visible; scaled until the big circle is comfortably full."""
    lo, hi = 1., 60.
    for _ in range(40):
        top = (lo + hi) / 2
        r = np.maximum(top * np.sqrt(messages / messages.max()), min(1.8, top))
        padded = r * (1 + PAD * np.clip(r / 26, 0, 1)) + 1.1
        lo, hi = (top, hi) if (padded ** 2).sum() < fill * R * R else (lo, top)
    return r


def anchors(convs, topics, r):
    """Every topic gets a sector as wide as its area; its projects are spread inside it, the largest near the middle."""
    area = collections.Counter()
    for c, q in zip(convs, r): area[c['topic'], c.get('project', '')] += q * q
    total, angle, home = sum(area.values()), -math.pi * .75, {}
    for t in topics:
        mine = sorted(((a, p) for (k, p), a in area.items() if k == t['name']), reverse=True)
        span = 2 * math.pi * sum(a for a, _ in mine) / total
        for k, (_, p) in enumerate(mine):
            turn = angle + span * (.5 + .34 * math.sin(k * 2.4))
            far = R * (.9 if t.get('auto') else .42 + .30 * ((k * .618) % 1))
            home[t['name'], p] = (far * math.cos(turn), far * math.sin(turn))
        angle += span
    return np.array([home[c['topic'], c.get('project', '')] for c in convs])


def layout(r, home, pairs, q, steps=100):
    rng = np.random.default_rng(3)
    n, big = len(r), np.clip(r / 26, 0, 1)[:, None]
    p, v = home + rng.normal(0, 60, (n, 2)), np.zeros((n, 2))
    home, rc, mass = home * (1 - .35 * big), r * (1 + PAD * big[:, 0]) + 1.1, (r + 4).astype(np.float32)
    src, dst = pairs.T
    degree, pull_w = np.bincount(pairs.ravel(), minlength=n).clip(1), ((q + 1e-3) / (1 + 1e-3)) ** .35 * .02
    for t in range(steps):
        s = p.astype(np.float32)
        dx, dy = s[:, :1] - s[:, 0], s[:, 1:] - s[:, 1]
        k = mass / (dx * dx + dy * dy + 60)                              # repulsion by the other one's size
        f = np.c_[(dx * k).sum(1), (dy * k).sum(1)] * REPEL
        pull = (p[dst] - p[src]) * pull_w[:, None]                       # links pull together
        np.add.at(f, src, pull / np.sqrt(degree[src])[:, None]); np.add.at(f, dst, -pull / np.sqrt(degree[dst])[:, None])
        f += (home - p) * (HOME_SMALL + (HOME_BIG - HOME_SMALL) * big)   # gravity towards the project's place
        v = (v + f * (1 - t / steps)) * .6                               # cooling
        p = p + np.clip(v, -12, 12)
        for _ in range(3 if t < steps - 30 else 12):                     # push overlapping circles apart, the small one gives way
            i, j = cKDTree(p).query_pairs(2 * rc.max(), output_type='ndarray').T
            d = p[i] - p[j]; dist = np.sqrt((d ** 2).sum(1)) + 1e-6; hit = rc[i] + rc[j] > dist
            i, j, d, dist = i[hit], j[hit], d[hit], dist[hit]
            push, share = d * ((rc[i] + rc[j] - dist) / dist * .8)[:, None], (r[j] ** 2 / (r[i] ** 2 + r[j] ** 2))[:, None]
            np.add.at(p, i, push * share); np.add.at(p, j, -push * (1 - share))
            p *= np.minimum(1, (R - r) / (np.linalg.norm(p, axis=1) + 1e-6))[:, None]   # stay inside the big circle
    return p


def check(convs):
    """Stops with a readable message instead of drawing wrong numbers."""
    bad, seen = [], set()
    for k, c in enumerate(convs):
        who = c.get('id', f'number {k}')
        for key, kind in (('id', str), ('agent', str), ('date', str), ('prompts', int), ('replies', int)):
            if not isinstance(c.get(key), kind) or c[key] == '' or kind is int and c[key] < 0: bad.append(f'{who}: "{key}" is {c.get(key)!r}')
        try: datetime.date.fromisoformat(str(c.get('date'))[:10])
        except ValueError: bad.append(f'{who}: "date" must look like 2026-03-14')
        if who in seen: bad.append(f'{who}: this id appears twice')
        seen.add(who)
    if not convs: bad.append('there are no conversations')
    if bad: sys.exit(f'Problems in the input ({len(bad)}):\n  ' + '\n  '.join(bad[:10]))


def main(src, template, out):
    data = json.load(open(src, encoding='utf-8'))
    topics, convs = data['topics'], data['conversations']
    check(convs)
    index = {t['name']: k for k, t in enumerate(topics)}
    lost = [c.get('id') for c in convs if c.get('topic') not in index]
    if lost: sys.exit(f'{len(lost)} conversations have no known topic, e.g. {lost[:5]}. Topics: {list(index)}')
    if len(topics) > 6: sys.exit('Use at most 6 topics.')
    auto = {k for k, t in enumerate(topics) if t.get('auto')}
    msg = np.array([c['prompts'] + c['replies'] for c in convs], float).clip(1)
    r = radii(msg); pairs, q = file_links(convs); p = layout(r, anchors(convs, topics, r), pairs, q)

    mine = [c for c in convs if index[c['topic']] not in auto]
    if not mine: sys.exit('Every conversation is in an automated topic, so there is nothing of yours to draw.')
    count = collections.Counter()
    for c in mine: count[c['agent']] += c['prompts']
    named = [a for a, _ in count.most_common(5 if len(count) <= 5 else 4)]
    group = lambda c: c['agent'] if c['agent'] in named else 'Other'
    # agents stand in the left-to-right order of what hangs from them, so the threads cross less
    x = collections.defaultdict(list)
    for c, a in zip(convs, p[:, 0]):
        if index[c['topic']] not in auto: x[group(c)].append(a)
    agents = sorted(x, key=lambda a: (a == 'Other', np.mean(x[a])))
    day = lambda c: (lambda d: f'{d:%b} {d.day}')(datetime.date.fromisoformat(c['date'][:10]))
    page = dict(title=data['title'], note=data.get('note', ''), R=R, conversations=len(mine), prompts=sum(c['prompts'] for c in mine),
                topics=[[t['name'], int(bool(t.get('auto')))] for t in topics],
                agents=[[a, sum(c['prompts'] for c in mine if group(c) == a)] for a in agents],
                n=[[round(float(a), 1), round(float(b), 1), round(float(s), 1), index[c['topic']], agents.index(group(c)) if group(c) in agents else -1, day(c), c['prompts'], c['replies']]
                   for (a, b), s, c in zip(p, r, convs)],
                e=[[int(a), int(b), round(float(w), 3)] for (a, b), w in zip(pairs, q)],
                l={i: c['name'] for i, c in enumerate(convs) if c.get('name')})
    html = open(template, encoding='utf-8').read().replace('__DATA__', json.dumps(page, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c'))
    open(out, 'w', encoding='utf-8', newline='\n').write(html)
    i, j = cKDTree(p).query_pairs(2 * r.max(), output_type='ndarray').T
    over = r[i] + r[j] - np.linalg.norm(p[i] - p[j], axis=1)
    print(f'{out}: {len(html) / 1024:.0f} KB, {len(convs)} circles ({len(mine)} mine), {page["prompts"]} prompts, {len(q)} links, {len(page["l"])} names')
    print(f'largest radius {r.max():.1f}, worst overlap {max(over, default=0):.1f}, furthest edge {(np.linalg.norm(p, axis=1) + r).max():.1f} of {R}; agents {page["agents"]}')


if __name__ == '__main__':
    main(*sys.argv[1:4])
