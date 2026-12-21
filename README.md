# Nexa AI 1.0.0 – Private Beta

**Intelligence Beyond Limits**

Nexa AI is a Persian-first research automation system built with Python. It combines research search, source analysis, report generation, command-line tools, and Bale messaging-platform integration.

This release is intended for technical evaluation and controlled demonstration.

## Features

- **Research Search:** Retrieve research sources through the Machine Library API.
- **Research Reports:** Generate and save structured reports from collected research results.
- **Source Analysis:** Rank and evaluate retrieved sources using BM25-based relevance scoring.
- **Command-Line Interface:** Access research tools, history, reports, settings, diagnostics, and backup management.
- **Bale Integration:** Access research functionality through a Bale bot.
- **Conversation Management:** Store and manage conversation history using SQLite.
- **Provider Management:** Configure and manage supported AI providers.
- **Diagnostics:** Inspect application configuration and system components.
- **Resilience:** Retry failed bot updates and store unprocessed updates in a dead-letter queue.

## Requirements

- Windows 10 or Windows 11
- Python 3.13
- pip
- Internet connection
- Valid API credentials for the external services you intend to use

## Installation

For complete installation instructions, see [INSTALL.md](INSTALL.md).

Quick installation:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Configure the required environment variables in `.env` before starting the application.

## Configuration

The `.env.example` file contains the following variables:

```env
BALE_BOT_TOKEN=
BALE_ADMIN_USER_ID=
MACHINE_LIBRARY_API_KEY=
GEMINI_API_KEY=
```

| Variable | Purpose |
|---|---|
| `BALE_BOT_TOKEN` | Bale bot authentication |
| `BALE_ADMIN_USER_ID` | Authorized administrator ID |
| `MACHINE_LIBRARY_API_KEY` | Research search service access |
| `GEMINI_API_KEY` | Gemini API credential, when configured |

Keep all credentials private. Never distribute your actual `.env` file.

## Running Nexa AI

### Command-line application

```powershell
python main.py
```

### Bale bot

```powershell
python bale_bot.py
```

Run only one instance of the Bale bot at a time.

## Bale Bot Commands

| Command | Description |
|---|---|
| `/start` | Start Nexa AI |
| `/help` | Display available commands |
| `/research TOPIC` | Search for research sources |
| `/report` | Generate or retrieve a research report |
| `/provider` | Display provider status (admin only) |
| `/provider list` | List registered providers (admin only) |
| `/provider use NAME` | Change the active provider (admin only) |

## AI Provider Status

Nexa AI includes a configurable provider architecture.

When no live AI provider is configured, the application can use `MockProvider` in test mode.

**Important:** MockProvider generates simulated test responses. These responses are not produced by a real AI model.

Live AI functionality requires a supported provider, valid credentials, and appropriate configuration. Provider availability and compatibility should be verified separately.

Research search and general AI functionality rely on separate services.

## Research and Report Limitations

- Research results depend on the availability and quality of external sources.
- Source relevance scores do not guarantee scientific accuracy.
- Generated reports should be reviewed before academic, professional, or commercial use.
- External API availability and access policies may change.

## Security

- Keep API keys and bot tokens private.
- Never publish or distribute `.env`.
- Administrative commands require authorization.
- Database operations use parameterized SQL queries.
- Review logs before sharing diagnostic information.
- Never include private user data in demonstration materials.

## Private Beta Notice

This release is intended for controlled technical evaluation.

Please report reproducible bugs with:

- The action that caused the issue.
- Steps required to reproduce it.
- The relevant error message, after removing credentials and private information.

Never send API keys, bot tokens, or the `.env` file when reporting issues.

## Project Status

**Product:** Nexa AI
**Version:** 1.0.0
**Release channel:** Private Beta
**Technology:** Python, SQLite, Machine Library API, Bale integration

## Licensing and Commercial Use

This repository does not grant unrestricted redistribution, resale, or sublicensing rights.

Commercial use, source-code modification, redistribution, support, and exclusivity must be defined in a separate written license agreement between the rights holder and the buyer.

The intended commercial offering is a non-exclusive source-code license unless otherwise agreed in writing.

## Project Identity

**Nexa AI 1.0.0 – Private Beta**

*Intelligence Beyond Limits*


