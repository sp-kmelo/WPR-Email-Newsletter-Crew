# CLAUDE.md - Configuration for Claude Code

## Project Overview
Daily Finance Newsletter - An automated financial newsletter generator using Crew AI that creates Bill Bonner-style financial newsletters targeting a 55+ conservative male audience. The system fetches market data, summarizes financial news, provides deeper analysis, and formats everything in a specific editorial style.

## Commands to Run
- Lint: N/A
- Type Check: N/A
- Tests: N/A
- Build: N/A
- Run: `python3 -m src.daily_finance_newsletter.main`
- Crew AI: `crewai run`
- Train: `python3 -m src.daily_finance_newsletter.main train [iterations] [filename]`
- Replay: `python3 -m src.daily_finance_newsletter.main replay [task_id]`
- Test: `python3 -m src.daily_finance_newsletter.main test [iterations] [model_name]`

## Important Notes
- Always use `python3` explicitly instead of just `python` when running Python scripts to ensure compatibility.
- When testing the application, use `crewai run` to execute the full workflow rather than testing individual components in isolation. This ensures the complete integration is working as expected and produces the intended newsletter output.

## Important Files
- `src/daily_finance_newsletter/main.py`: Entry point with run, train, replay, and test functions
- `src/daily_finance_newsletter/crew.py`: Crew AI setup using CrewBase class pattern
- `newsletter.md`: Generated newsletter output
- `src/daily_finance_newsletter/config/`: Configuration files
  - `agents.yaml`: Defines 5 specialized AI agents (market data, news summarizer, newsletter writer, news analyst, editor)
  - `tasks.yaml`: Defines the workflow tasks for newsletter generation
- `knowledge/user_preference.txt`: Contains user information for personalization

## Technical Architecture
- Built on `crewai` framework with `@CrewBase` class decorator
- Uses `@agent`, `@task`, and `@crew` decorators for clean organization
- Executes tasks in sequential process flow
- Requires environment variables:
  - `SERPER_API_KEY` for news searches
  - `ALPHA_VANTAGE_API_KEY` (defaults to "NZOCNJ1BZP0YQ3PT" if not provided)
  - `GOLDAPI_API_KEY` (defaults to "goldapi-q88y5smalrvtrw-io" if not provided)
- Uses multiple data sources:
  - `alpha_vantage` library for most market data
  - `goldapi.io` API for precious metals data via requests

## Development Approach
When integrating new functionality, we follow these principles:
1. **Minimize structural changes**: Modify existing components rather than creating new ones when possible
2. **Maintain interfaces**: Keep input/output formats consistent to avoid changing higher-level components
3. **Use appropriate data sources**: Select specialized APIs for specific data needs (e.g., using goldapi.io for precious metals)
4. **Handle fallbacks gracefully**: Implement error handling and fallback mechanisms
5. **Leverage existing patterns**: Follow the established project architecture

## Tools Implementation
- `MarketDataTool`:
  - Uses hybrid approach for market data:
    - Alpha Vantage API for indices, ETFs, and other market data
    - GoldAPI.io for precious metals (gold and silver)
  - Works with DEFAULT_SYMBOLS (GC=F, SI=F, ^IXIC, ^GSPC, ^DJI, ^RUT, ^TNX, CL=F)
  - Maps Yahoo Finance symbols to appropriate data source and symbols
  - Implements rate limiting for each API (respecting free tier limitations)
  - Returns formatted data with yesterday's closing prices and percentage changes
  - Uses specialized APIs for specific data types to improve accuracy and reliability

- `SerperTool`:
  - Performs Google searches via serper.dev API
  - Returns real-time search results in JSON format
  - Configured for 5 results with US/English localization
  - Requires SERPER_API_KEY in environment variables

## Agents
- `market_data_agent`: Fetches latest market prices and changes for key assets using MarketDataTool
- `news_summarizer`: Curates financial news headlines using SerperTool
- `newsletter_writer`: Writes in Bill Bonner's rhetorical style for conservative audience
- `news_behind_the_news_agent`: Analyzes deeper context behind headlines using SerperTool
- `editor_agent`: Performs final editorial pass to maintain style consistency

## Tasks Workflow
1. `fetch_markets_task`: Gets data for key market indices and assets
2. `summarize_news_task`: Finds and summarizes top financial news stories
3. `news_behind_the_news_task`: Provides deeper analysis of selected stories
4. `write_newsletter_task`: Drafts the newsletter in Bill Bonner's style
5. `editor_task`: Makes final edits to maintain style and anonymize references

## Execution Flow
- The `main.py` file contains functions for:
  - `run()`: Normal execution with current year input
  - `train()`: Training the crew for a specified number of iterations
  - `replay()`: Replaying execution from a specific task
  - `test()`: Testing crew execution with specified model

## Project Conventions
- Python project using Crew AI framework
- Configuration in YAML files
- Tools in separate modules under tools/
- Sequential processing model with verbose output

## Newsletter Format
- Subject line
- Preview text
- Main body with greeting and date
- Market Snapshot section with bullet points from MarketDataTool
- Financial news summaries with links from SerperTool
- "The News Behind The News" section with deeper analysis
- Concluding remarks with "Wealth Protection Research Team" sign-off