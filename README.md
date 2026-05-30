# Hermes Subagent MCP

Use the [Hermes Agent](https://github.com/NousResearch/hermes-agent) as a
subagent from any MCP client (Claude Code, and others). You hand Hermes a task,
it runs on its own with its full toolset, and you get the answer back.

It's a small stdio MCP server with one tool and no dependencies beyond Python's
standard library — a single `server.py` you point your client at.

## How it works

The server exposes one tool:

```
hermes_delegate(prompt, model?, toolsets?, skills?, worktree?, timeout_sec?)
```

Calling it runs `hermes -z "<prompt>" --yolo [flags]` under the hood and returns
whatever Hermes prints as its final answer. Every call is a fresh Hermes session
— nothing carries over between calls.

| Argument      | Type    | Default | Maps to            |
|---------------|---------|---------|--------------------|
| `prompt`      | string  | —       | the task (required)|
| `model`       | string  | —       | `-m`               |
| `toolsets`    | string  | —       | `-t`               |
| `skills`      | string  | —       | `--skills`         |
| `worktree`    | boolean | `false` | `--worktree`       |
| `timeout_sec` | integer | `300`   | kill after N seconds |

## Autonomy and safety

Delegated tasks run full-auto (`--yolo`), so Hermes approves its own tool calls
(shell, file edits, and the rest) without stopping to ask. That's what makes it
usable as an unattended subagent, but it also means a delegated task can change
files or run commands on your machine. Only point this at a Hermes you trust.

For coding tasks where you'd rather keep changes contained, pass
`worktree: true` and Hermes works inside an isolated git worktree.

## Requirements

- Python 3.8+
- The [Hermes Agent](https://github.com/NousResearch/hermes-agent) CLI installed,
  on your `PATH` as `hermes`, and already logged in to a model provider. If
  `hermes` lives somewhere unusual, set `HERMES_BIN` to its absolute path.

  ```bash
  curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash
  ```

## Install

```bash
git clone https://github.com/ardha27/hermes-subagent-mcp.git
cd hermes-subagent-mcp
```

There's nothing to build. Register `server.py` with your MCP client.

### Claude Code

```bash
claude mcp add -s user hermes-subagent -- python3 "$(pwd)/server.py"
claude mcp list   # should show hermes-subagent as connected
```

Start a fresh Claude Code session afterwards — it loads MCP tools at startup, so
`hermes_delegate` shows up in the next session, not the current one.

### Other clients

Any client that speaks MCP over stdio works. Use the command
`python3 /absolute/path/to/server.py`. For example, in a `mcpServers` config
block:

```json
{
  "mcpServers": {
    "hermes-subagent": {
      "command": "python3",
      "args": ["/absolute/path/to/server.py"]
    }
  }
}
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The tests point `HERMES_BIN` at fake `hermes` scripts, so they run fast and never
hit a real model.

## License

MIT — see [LICENSE](LICENSE).
