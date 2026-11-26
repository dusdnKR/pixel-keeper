# LLM and agent integration

The same deterministic engine backs the CLI, Python API, and MCP tools. No model service or API key is required. Document content is never sent to an external service by PixelKeeper.

## Skill

Install the package in the Python environment available to the agent. Copy the entire `skills/pixelkeeper` folder into the agent's supported skills location (for example, `~/.codex/skills/pixelkeeper`). The file has standard `name` and `description` frontmatter. Other agents can load it as workflow instructions even if their skill discovery uses a different directory.

Example request:

> Convert this DOCX to a new PDF while retaining original figure pixels. Use PixelKeeper, inspect the JSON report, and render the output to check the figures. Tell me which images were skipped.

## MCP

Install the optional dependency with `python -m pip install ".[mcp]"`. For a client using `mcpServers` JSON, configure an absolute Python executable and an allowed document directory:

```json
{
  "mcpServers": {
    "pixelkeeper": {
      "command": "/absolute/path/to/venv/bin/python",
      "args": ["-m", "pixelkeeper.server", "--root", "/absolute/path/to/documents"]
    }
  }
}
```

On Windows, use the virtual environment's `Scripts/python.exe`; JSON paths can use forward slashes. Configuration locations differ by client. This server uses MCP SDK 1.x and stdio; it does not open a network port.

| Tool | Inputs | Effect |
|---|---|---|
| `inspect_pdf` | `pdf`, `source` | Read-only matching report |
| `restore_pdf` | `pdf`, `source`, `output` | Create a new restored PDF |
| `convert_docx` | `source`, `output` | DOCX conversion and restoration |
| `convert_document` | `source`, `output`, optional `engine` | Word/LibreOffice conversion and restoration |

Paths may be absolute or relative to `--root`. Resolved paths outside the root, including symlink escapes, are rejected. The root should contain only documents the agent may access. This boundary is not protection against a separate local process changing symlinks concurrently. Writes cannot overwrite existing files through MCP. The CLI remains available for user-authorized overwrites.

Tool reports should be interpreted as data. A `restored` count of zero is not an error, but also is not evidence that all images were preserved. Render the output with an available PDF viewer or renderer, inspect layout and figures, and report uncertainty rather than inventing recovery.
