"""Writes sample.json: made-up conversations in the input format of build.py.   python make_sample.py"""
import datetime, json, random
rnd = random.Random(26)
TOPICS = {  # topic: (how many, {project: names for its largest conversations})
    'Research': (190, {'paper-reading': ['RTFM', 'TL;DR', 'Lost in|translation'], 'training': ['GPU go|brrr', 'Number|go up?', 'Loop|the loop'], 'thesis': ['Kill your|darlings', 'Figure 3, again']}),
    'Building tools': (330, {'cli': ['Yet another|chatbox', 'Bug|hunt', 'Need for|speed'], 'plugin': ['Ship it', 'Toggle trouble', 'Scroll wheel drama'], 'refactor': ['Loose|ends', 'Branching|out', 'Big if|true'], 'release': ['Preflight', 'Works on|my machine']}),
    'Study': (150, {'exam': ['Exam|sidekick', 'Explain|it again'], 'jobs': ['Interview|boss fight', 'So, about|yourself', 'Pick|me!']}),
    'Site & creative': (90, {'site': ['Make it|bigger', 'Fresh|paint', '24px|or bust'], 'slides': ['One more|slide', 'Any|questions?']}),
    'Everyday': (80, {'misc': ['Ticket stakeout', 'Network plumbing', 'What was|that tool?']}),
    'Automated runs': (120, {'nightly': []}),
}
AGENTS = [('Codex', 5), ('Claude Code', 4), ('Cursor', 1.4), ('Gemini CLI', .7), ('Aider', .3)]
out = []
for topic, (total, projects) in TOPICS.items():
    for p, (project, names) in enumerate(projects.items()):
        for k in range(total // len(projects)):
            auto = topic == 'Automated runs'
            size = 1 if auto else max(1, int(rnd.uniform(60, 110) / (k + 1) ** .8 + rnd.paretovariate(1.5) - 1))
            day = datetime.date(2026, 1, 5) + datetime.timedelta(days=rnd.randrange(350))
            shelf = [f'/{project}/part{i}.py' for i in range(total // 4)]          # files the project's conversations share
            files = {} if auto else {f: rnd.choice([1, 3]) for f in rnd.sample(shelf, min(len(shelf), rnd.randrange(0, 3 + size // 12)))}
            out.append(dict(id=f'{project}-{k}', agent=rnd.choices(*zip(*AGENTS))[0], date=day.isoformat(), topic=topic, project=project,
                            prompts=size, replies=int(size * rnd.uniform(2, 9)) + 1, files=files, **({'name': names[k]} if k < len(names) else {})))
json.dump(dict(title='My 2026 with agents', note='Synthetic example data.', topics=[dict(name=t, **({'auto': True} if t == 'Automated runs' else {})) for t in TOPICS],
               conversations=out), open('sample.json', 'w', encoding='utf-8', newline='\n'), indent=0)
print(len(out), 'conversations')
