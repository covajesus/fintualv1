# LLM conversations

The challenge asks to share any LLM conversations used. All of them were held with the Cursor
agent, in this order:

| # | Conversation | Purpose | Status |
|---|---|---|---|
| 1 | `9b140ac4` | Prompt engineering: turning the challenge into a professional specification, and clarifying what happens with negative values and zero / initial state | pending export |
| 2 | `a9358975` | First version of the enterprise specification (Python-focused) | pending export |
| 3 | `19d31c12` | Second version of the specification (full stack) | pending export |
| 4 | `b28ff09c` | Final specification and the build session that produced this repository | pending export |

**The transcripts are not included in this folder yet.** They are exported from Cursor's local
agent transcripts with:

```powershell
backend\.venv\Scripts\python.exe scripts\export_llm_conversations.py `
  "$HOME\.cursor\projects\<project-folder>\agent-transcripts" docs\llm-conversations
```

The script keeps only the user prompts and the assistant replies, strips Cursor's internal tags,
replaces local home paths with `~`, and redacts secret-looking values. Review the generated files
before committing them, then update the status column above.
