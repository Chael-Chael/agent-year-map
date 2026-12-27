# Task: draw my year of conversations with every AI agent as one picture I can play with

You can read and write files on my computer. Find the conversations I had this year with **every** agent I used, and turn them into one standalone HTML file. In January, ask me whether I mean last year.

The picture is a big circle packed with small ones. Each small circle is one conversation: its area is the number of messages, its color is the topic. The agents I used stand along the top, and a thin thread runs from each agent down to its conversations. Gray lines join conversations that changed the same files. The circles can be dragged: they shove the others aside and spring back when released.

`example/` holds a reference implementation with synthetic data:

| File | What it is |
|---|---|
| `example.html` | The finished picture. Open it first |
| `sample.json` | The input format |
| `build.py` | Works out links, sizes and layout, and packs the HTML (needs numpy and scipy; install them in a virtual environment if they are missing) |
| `template.html` | Drawing, labels, hover, drag physics, light and dark colors |

You write the extraction scripts, because the logs differ on every computer. Put the result in the format of `sample.json`, then run:

    python example/build.py conversations.json example/template.html my-year.html

If `example/` is missing, build it yourself from sections 5 and 6. A live version: https://chael-chael.github.io/blog/my-2026-with-agents/

## 1. Rules

- Treat the logs as read-only. Open SQLite files in read-only mode (`file:...?mode=ro`). If a database is locked or its latest rows are missing, copy it together with its `-wal` and `-shm` files to a temporary folder, read the copy, and delete the copy when you are done.
- Extract, count and draw with local scripts. Do not upload the logs to any service.
- Whatever you read yourself is sent to your model provider, so read as little as you can. Scripts show you field names, counts and times only, never message text. Read titles and working folders only to sort and name conversations. If a title is not enough, read that conversation's first prompt, cut to 100 characters.
- The final HTML may contain only: circle positions and sizes, topics, agents, dates, message counts, links and nicknames. No message text, original titles, file paths, project names, people's names, email addresses or keys.
- Every number comes from the logs. If something cannot be read, say so. Do not estimate.

## 2. Find every conversation

The goal is every AI tool I had conversations with: command-line agents, editor assistants, desktop chat apps, tools that launch other agents, and ones I built myself. How you find them is up to you. The points below are the minimum, not the limit. If you are not sure something counts, put it in the coverage list and let me decide.

1. Look from two sides, then compare. **What is installed**: apps, commands, editor extensions. **What is on disk**: files that contain conversations. Every AI tool you find on one side needs an explanation on the other.
2. Search my whole home directory, including hidden folders, app data folders and project folders. If I keep projects on other drives or inside WSL, search those too.
3. **Identify logs by content**, not by app name or file extension. Most are JSON, JSONL or SQLite, sometimes compressed (`.zst`, `.gz`). Others are Markdown, LevelDB, Protobuf or something else. Signs of a conversation: roles such as user and assistant, message lists, session or thread ids.
4. Skip dependencies, caches and program files. An editor extension's code can be skipped, but not the data it saved. Do not follow symbolic links.
5. Logs can add up to many gigabytes. Read them line by line, several files at a time, and never load a whole file into your own context.
6. One agent can keep logs in several places: command line, desktop app, editor extension, several config folders, archives, and tools that launch agents for me. Check them all.

Finish your own scan and list every agent you found before you look at this table. Then use it to check whether you missed any. Agents that are not in the table count just the same, and where the table is wrong, trust what you see:

| Agent | Location |
|---|---|
| Claude Code | `~/.claude/projects/**/*.jsonl`, or the folder in `CLAUDE_CONFIG_DIR` if it is set |
| Codex | `~/.codex/sessions/**/rollout-*.jsonl`, `~/.codex/archived_sessions/` (often compressed as `.jsonl.zst`), `~/.codex/state_*.sqlite`, `~/.codex/thread_history_*.sqlite` |
| Antigravity | `~/.gemini/antigravity*/brain/*/.system_generated/logs/transcript.jsonl` |
| OpenCode | `~/.local/share/opencode/opencode.db` |
| Cursor | `User/globalStorage/state.vscdb` in its data folder, and `~/.cursor/projects/` |
| VS Code Copilot, Windsurf, Trae | `User/globalStorage` and `User/workspaceStorage` in each app's data folder (`state.vscdb`, `chatSessions`). For Windsurf, also `~/.codeium/windsurf` |
| Copilot CLI | `~/.copilot/session-state/` |
| Gemini CLI | `~/.gemini/tmp/*/chats/` |
| Aider | `.aider.chat.history.md` in each project folder |
| Grok, Qwen, Kimi and others | The hidden folder of that name in the home directory |

After the scan, give me a coverage list: for each agent, where its logs are, how many conversations, the first and last date, and whether they can be read. Include the encrypted and unreadable ones. Also list what this computer cannot show: conversations on websites, in the cloud, or on my other computers. If I bring you an export or a `conversations.json` made on another computer, merge it by conversation id. Also tell me how many titles you need to read next and which model provider will receive them. Wait for my OK before reading titles. Save the list as `coverage.md`.

## 3. Extract and clean

For each conversation, take: agent, start date (local time zone), working folder, number of my prompts, number of agent replies, and files read or written. Keep the conversations that started this year. If one repository is checked out in several folders (git worktrees, for example), write its files as paths inside the repository, so the gray lines still connect them.

**My prompts** are only the ones I sent myself. Leave out tool results, system reminders, injected context, compaction summaries, command wrappers and "interrupted" markers. If a message mixes injected context with something I typed, remove the injected part and count the message.

**Files read or written** are needed for every agent, not just the easy ones. They are usually in the arguments of tool calls, such as reading a file, editing a file or applying a patch, or in a separate edit history. Record only the path and whether it was read or written. If an agent's logs really have no file records, do not guess: write "no gray lines" for it in `coverage.md` and mention it in `note`, which appears under the picture.

**Agent replies** are counted by unique message id. One reply is often split over several lines.

These distort the numbers badly, so handle each one:

- **Resumed or forked conversations** copy old messages. Deduplicate globally by timestamp plus text. A message belongs to the earliest conversation that has it.
- **History imported between agents**: the same conversation can exist in two agents. If 60% or more of a conversation's long prompts already appear elsewhere, it is a copy. Keep the one with tool calls.
- **Several stores for one agent** (JSONL and a database, for example): merge by conversation id. Do not count twice.
- **Subagents** belong to their parent conversation and get no circle.
- **Conversations started by programs** go to "Automated runs": scheduled jobs, heartbeats, tests, calls made inside an app. A long prompt repeated word for word 20 times or more almost always comes from a program. These do not count as my prompts and get no thread.
- **Empty conversations** are dropped.

Some agents delete old logs. Claude Code and Gemini CLI keep 30 days by default. If an agent has almost nothing for the early months, say so in the notes. It does not mean I was not using it.

For each agent, check the prompt count and date of 5 random conversations against the raw logs. Look at roles, times and lengths, not at the text.

## 4. Topics and nicknames

**Topics**: 6 at most. The last one is always `Automated runs` (with `"auto": true`). Look at my conversations before you choose the others: working folder first, then changed files, then title. Research, Building tools, Study, Site & creative and Everyday are only examples, so do not copy them. Then show me each topic's name, its number of conversations and 3 typical nicknames or titles. Draw the picture after I confirm or change them. `project` is the project name. It only decides which circles gather together and never reaches the page.

**Nicknames** go on the 60 to 90 largest circles, or on the largest third if there are fewer than 200 conversations. Put them in `name`.

When you give me the coverage list, also ask which tone I want, with 3 examples of each. If I have no preference, go with playful:

- **Playful**: training a model is `GPU go|brrr`, reading docs is `RTFM`, preparing for an interview is `Interview|boss fight`.
- **Plain**: `Model|training`, `Reading docs`, `Interview|prep`.

Both tones follow these rules:

- English by default, 1 to 4 words, with `|` for a line break. If I want another language, use that.
- I should remember the conversation when I see the name. No empty names such as `Misc` or `Chat 12`.
- Public open-source projects may use their real name.
- Job hunting and applications can be playful, but never name the company, school or person.
- Health, money, relationships, and anything internal to a company or school always get the plain tone and only a broad category, such as `Paperwork` or `Planning`. No jokes, and nothing that reveals who or what it was. If in doubt, leave the circle unnamed.

Save the full table (nickname, date, message count, original title) as `names.csv` for me to go through. When I have changed or deleted some, put my version into `conversations.json` and build again. `conversations.json`, `names.csv` and `coverage.md` contain real titles, paths or project names. Never publish them.

## 5. Data format and layout

```json
{
  "title": "My 2026 with agents",
  "note": "Local logs, Jan 3 to Dec 26, 2026.",
  "topics": [{"name": "Research"}, {"name": "Building tools"}, {"name": "Automated runs", "auto": true}],
  "conversations": [
    {"id": "a1", "agent": "Codex", "date": "2026-03-14", "topic": "Research", "project": "thesis",
     "prompts": 42, "replies": 310, "files": {"/thesis/main.tex": 3, "/thesis/refs.bib": 1}, "name": "Kill your|darlings"}
  ]
}
```

In `files`, 3 means written and 1 means only read.

- **Radius**: proportional to the square root of the message count, 1.8 at least. Scale everything until the circles and their margins fill about 78% of the big circle. The canvas is 1000 wide and the big circle's radius is 452.
- **Gray lines**: the more files two conversations share, the thicker the line. Files that few conversations touched weigh more. Ignore config files, dependencies, READMEs and files touched by more than 40 conversations. Keep the 14 strongest lines per circle.
- **Layout**: force-directed, about 100 steps, cooling down. Four forces: repulsion between circles, pull along gray lines, pull towards the topic's area, and collisions (the smaller one gives way). Every circle stays inside the big one.
- Each topic gets a sector as large as its total area. Projects spread out inside it. Automated runs sit at the edge.

## 6. Look and interaction

**Style**: clean and flat. No gradients, decorative shadows or cards. Follow the system's light or dark mode.

| Topic order | 1 | 2 | 3 | 4 | 5 | 6 (automated) | Background |
|---|---|---|---|---|---|---|---|
| Light | `#1d5fe0` | `#ff581c` | `#000` | `#6a9cff` | `#9a9a9a` | `#cfcfcf` | `#fff` |
| Dark | `#5b8def` | `#ff581c` | `#fff` | `#a9c4f7` | `#808080` | `#3d3d3d` | `#0e0e0f` |

- Draw on canvas in this order: threads, gray lines, circles, top bars, text. Circles have a thin outline in the background color.
- Each agent is a bar at the top, wider for more prompts, with its name and prompt count. 5 bars at most: with more agents, the 4 with the most prompts and Other. Every agent still counts and stays listed separately in `coverage.md`.
- Threads are cubic Bézier curves that leave the bar vertically, in the topic's color at about 0.3 opacity. They leave the bar in the left-to-right order of their targets, which keeps crossings low.
- A nickname goes inside its circle if it fits. Otherwise it goes to the least covered spot beside it, with an outline in the background color. Names never overlap. On phones, show only the 28 largest.
- Under the title: total conversations and total prompts. Under the picture: the topic legend and one short note on how to read it. No other text.

**Interaction**:

- Hover: the circle, its thread, its agent and its linked circles keep their color. Everything else gets a 45% veil of the background color, so the contrast stays gentle. The tooltip shows nickname, agent, date, prompts and replies.
- Click a legend item to highlight one topic. Click again to go back.
- Drag: the circle follows the pointer, shoves others aside and tugs the circles it is linked to. After release, everything springs back to exactly where it was within about 4 seconds.
- Phones: a finger on a larger circle drags it. Anywhere else scrolls the page.
- With "reduce motion" on, the springs do not swing.
- No animation loop at rest. While dragging, redraw only what moves and keep the rest in cached layers.

## 7. Checks before you hand it over

Open the finished page and look at screenshots. Reading the code is not enough:

- [ ] The coverage list also has each agent's conversations and prompts after cleaning, and the totals match the picture
- [ ] A script searched the HTML for my user name, email address, `C:\`, `/Users/`, `/home/`, every project name and every original title, and found none. Public project names used as nicknames and ordinary words such as "site" may stay; list those for me
- [ ] Viewed in light mode, dark mode and at 390px phone width: no overlapping or cut-off text, no sideways scrolling
- [ ] Drag the largest circle and let go: every circle returns to its place, and dragging is smooth
- [ ] Hover, legend filter and resizing the window mid-drag all work, with no console errors
- [ ] The page opens offline

Then give me the HTML file, the coverage list, the nickname table, and anything you missed or are unsure about.
