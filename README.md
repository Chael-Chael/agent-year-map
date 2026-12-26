# agent-year-map

A prompt that gets your coding agent to draw your year of AI agent conversations as one picture you can drag around.

**[See mine live: my 2026 with agents, 1,808 conversations](https://chael-chael.github.io/blog/my-2026-with-agents/)**

![A big circle packed with small ones, one per conversation, tied by threads to the agents along the top](preview.png)

*The picture above uses made-up data.*

## Use it

```
git clone https://github.com/Chael-Chael/agent-year-map
cd agent-year-map
python -m venv .venv
.venv/bin/pip install numpy scipy      # Windows: .venv\Scripts\pip
```

Open your agent in this folder and tell it:

> Read PROMPT.md and do it.

中文版：[PROMPT.zh.md](PROMPT.zh.md)

Your agent looks for the logs of every agent on your computer, counts the conversations, gives the big ones nicknames and builds `my-year.html`.

## Before you start

- **Your model provider sees what your agent reads.** Counting is done by local scripts, but sorting and nicknaming need conversation titles and some first prompts. The prompt tells your agent to ask before it reads them. If that is not OK for your work, use a local model or leave those logs out.
- **Publish only `my-year.html`, and read the nicknames first.** `conversations.json`, `names.csv` and `coverage.md` hold real titles, paths or project names. They are in `.gitignore`.
- **Old logs may be gone.** Claude Code and Gemini CLI delete them after 30 days by default, so early months can look quieter than they were. For a fuller picture next year, raise the limit now: `cleanupPeriodDays` in `~/.claude/settings.json`, and the session retention setting in `~/.gemini/settings.json`.
- **It only sees this computer.** Chats on websites, in the cloud or on another machine are missing unless you export them.

## Try the example

```
cd example
python make_sample.py
python build.py sample.json template.html example.html
```

The look is borrowed from a [METR](https://metr.org) figure. This project is not affiliated with METR. MIT license.
