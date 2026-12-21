# Nexa AI 1.0.0 – Private Beta

**Intelligence Beyond Limits**

Nexa AI is a Persian-first research automation system built with Python. It combines research search, source analysis, report generation, command-line tools, and Bale messaging-platform integration.

This public repository is provided for **product visibility and technical review only**. It is not an installation or free-use distribution page.

## Product Overview

Nexa AI is designed to support research workflows through a modular Python application.

### Core Capabilities

- **Research Search:** Retrieve research sources through the Machine Library API.
- **Research Reports:** Generate and save structured research reports from collected research results.
- **Source Analysis:** Rank retrieved sources using BM25-based relevance scoring.
- **Multiple Interfaces:** CLI and Bale bot interfaces.
- **Conversation Management:** Store and manage conversation history using SQLite.
- **Provider Management:** Configure supported AI providers.
- **Diagnostics:** Inspect application configuration and system components.
- **Resilience:** Retry failed bot updates and store unprocessed updates in a dead-letter queue.

## Technology

- Python
- SQLite
- BM25-based ranking
- External research API integration
- Bale bot integration
- Modular AI provider architecture

## Current Product Status

**Product:** Nexa AI  
**Version:** 1.0.0  
**Release channel:** Private Beta

Nexa AI includes a configurable provider architecture. When no live AI provider is configured, the application can use `MockProvider` in test mode.

**Important:** MockProvider generates simulated test responses; these are not produced by a real AI model. Live AI functionality requires a supported provider, valid credentials, and separate configuration.

Research results depend on external sources and services. Relevance scores do not guarantee scientific accuracy, and generated reports should be reviewed before professional or commercial use.

## Commercial Licensing & Collaboration

This repository is publicly visible for product discovery and technical evaluation.

**Public visibility does not grant permission to use, modify, reproduce, redistribute, sublicense, or commercially exploit this software.**

Commercial use, source-code licensing, customization, redistribution, support, and exclusivity must be covered by a separate written agreement with the rights holder. The intended commercial offering is a non-exclusive source-code license unless otherwise agreed in writing.

For licensing inquiries or potential technical collaboration, please contact the project rights holder.

## Important Notice

- This repository is not presented as a free installation package.
- No API credentials, bot tokens, or private configuration are provided.
- Third-party dependencies remain subject to their respective licenses.

## Project Identity

**Nexa AI 1.0.0 – Private Beta**

*Intelligence Beyond Limits*
