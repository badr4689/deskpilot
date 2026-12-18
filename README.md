# OpenDesk Agent 🪂

**Your PC, driven by AI — in Darija, English or French.**
Type a task like *"dkhol l Instagram w sifet message l sahbi"* or
*"open Excel and sum column B"*, and OpenDesk Agent looks at your
screen, plans, clicks and types for you — with you approving every step.

Born in Morocco 🇲🇦 as a home-made alternative to closed desktop agents:
open source, bring your own model, your API key never leaves your PC.

## Features
- 🖥️ **GUI** — task box, live log, Start/Stop, dry-run and approval toggles
- 🧠 **Any vision model** — OpenAI-compatible endpoints (OpenAI, OpenRouter, local…)
- 👁️ Screenshot → plan → act loop, small batches, fresh screenshot each step
- 🎯 Focus is **verified** before typing — it never types into the wrong window
- 🖱️ SendInput clicks, clipboard typing (Arabic/Darija safe), keys, scroll
- 🛡️ **Safety first**: dry-run by default, approve each batch, stop anytime,
  never types passwords/codes, typed text is never logged

## Quick start (Windows)
```powershell
git clone https://github.com/badr4689/opendesk-agent.git
cd opendesk-agent
.\install.ps1
python app\gui.py
```
Or download the `.exe` from Releases (built by GitHub Actions).

1. Paste your API key + a vision model name (e.g. from OpenRouter).
2. Type a task. Keep **Dry-run** on for the first run to see the plan.
3. Untick dry-run, approve each batch, watch it work. **Stop** anytime.

## شنو هادا؟ (Darija)
سكايدايف ديالنا هو برنامج كيخلي الذكاء الاصطناعي يخدم فالبيسي ديالك:
كتكتب ليه شنو بغيتي بالدارجة، هو كيشوف الشاشة، كيكليكي وكيكتب بلاصتك —
وكل خطوة بموافقتك. المفتاح ديالك كيبقى عندك فالبيسي، ما كيمشي حتى لبلاصة.

## Safety
This tool can click and type on your PC. Read [SECURITY.md](SECURITY.md).
Use dry-run + approvals, supervise it, and never let it type passwords.

## License
MIT — see [LICENSE](LICENSE).
