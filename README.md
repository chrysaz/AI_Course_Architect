
# The AI Course Architect — App

This folder contains supporting materials and documentation for the `the-ai-course-architect` application. The project helps generate structured educational content by extracting topics and modules with an LLM, storing them in a Neo4j knowledge graph, and producing course materials (explanations, video scripts, quizzes) via agent pipelines.

## Quick summary

- Primary interface: Chainlit chat UI (see `src/the_ai_course_architect/app.py`).
- Core workflow:
	1. Deconstruct a user-provided subject into modules using an LLM.
	2. Persist modules and lessons to Neo4j.
	3. Enrich modules with external content (Wikipedia) via the Librarian agent.
	4. Generate final course content (Professor agent) with a structured prompt.

## Key files

- `src/the_ai_course_architect/app.py` — Chainlit entrypoint that receives user messages and runs the pipeline.
- `src/the_ai_course_architect/agents/base_builder.py` — Orchestrator that calls the deconstructor and writes the subject/modules into Neo4j.
- `src/the_ai_course_architect/agents/deconstructor.py` — (Used by `base_builder`) extracts subject and modules from the LLM output.
- `src/the_ai_course_architect/agents/librarian.py` — Finds module content (Wikipedia), creates lesson nodes, and uses a StateGraph workflow.
- `src/the_ai_course_architect/agents/professor.py` — Generates the final structured course content (explanations, video scripts, quizzes) using Neo4j data and an LLM.
- `src/the_ai_course_architect/database/neo4j_base.py` — Neo4j helper functions (graph creation, queries).
- `src/the_ai_course_architect/utils/utils.py` — Utility helpers (LLM instantiation, logging helpers, etc.).
- `config/config.toml` — Project configuration (UI name, telemetry, session settings).

## Architecture (high level)

- User interacts via the Chainlit chat UI.
- The Chainlit handler calls `build_base_graph(subject)` which:
	- Uses the Deconstructor (LLM) to extract a canonical subject and list of modules.
	- Writes subject + modules to Neo4j.
- The LibrarianAgent reads module nodes, enriches them (Wikipedia), and creates Lesson nodes.
- The ProfessorAgent queries the Neo4j graph and runs an LLM pipeline (LangGraph) to produce final course content in Markdown.

## Environment & configuration

Required environment variables (typical):

- NEO4J_URI — Neo4j bolt/http URL
- NEO4J_USERNAME — Neo4j username
- NEO4J_PASSWORD — Neo4j password
- (Optional) other keys used by your LLM provider or Chainlit config

You can use a `.env` file at the project root with entries.

# *** **Important** if you are running through Docker **!!!**

Due to the containerization of docker, the llm and neo4j endpoints should be:

`NEO4J_URI=bolt://host.docker.internal:7687`
`OPENAI_ENDPOINT=http://host.docker.internal:4000/`


Project-level configuration is in `config/config.toml`. Example values shipped in the workspace:

- `enable_telemetry = false`
- `UI.name = "The AI Course Architect"`
- `session.timeout = 3600`

## Installation (recommended)

### Docker Installation (Optional)

Open Docker and run the following command:
```
docker build -f Dockerfile.chainlit -t ai-course-architect .
```

This project uses Poetry for dependency management (see `pyproject.toml`). Example setup:

1. Install Poetry (if not installed).
2. From the repository root run:

poetry install

3. Activate the virtual environment or use `poetry run` when executing scripts.

Dependencies of note (from pyproject.toml): `chainlit`, `langchain-openai`, `langchain-core`, `langchain-neo4j`, `langgraph`, `wikipedia`, `dotenv`, `toml`.

If you prefer pip, export a requirement list from Poetry or create a lightweight venv and `pip install` the packages listed in `pyproject.toml`.

## Running the app (development)

### Run through Docker (Build project first)

Open Docker and run the following command:
```
docker run -d -p 8000:8000 --env-file .env --name courses ai-course-architect
```

The primary development entrypoint is the Chainlit app in `src/the_ai_course_architect/app.py`.

Start Chainlit (from the repo root):

chainlit run src\the_ai_course_architect\app.py

Then open the Chainlit UI URL printed in the terminal to interact with the assistant. Type a subject (for example: "Intro to Linear Algebra") and the pipeline will:

1. Build a base graph from the subject.
2. Run the Librarian agent to enrich modules and create lessons.
3. Run the Professor agent to generate the final course plan.

Notes:
- Long-running operations use Chainlit Steps and periodic heartbeats to keep the client connection alive.
- The Librarian uses the `langchain_neo4j` and `wikipedia` packages to find and persist content.

## Development notes

- The agents are implemented as Python classes with a clear separation of responsibilities:
	- Deconstructor: parse LLM output into structured modules.
	- Librarian: external content enrichment and Neo4j lesson creation.
	- Professor: final content generation using Neo4j data and LLM prompts.
- Logging is used across modules to trace progress. See `src/the_ai_course_architect/agents/*` for details and docstrings.
- Neo4j access is centralized in `database/neo4j_base.py` — keep connection details in environment variables.

## Contributing

If you add features, prefer small, focused pull requests.

## License

See the repository root for license information.

## Contact / author

Authors: LilChucky (karolflam@hotmail.gr),  chrysaz (chryssazisarou@gmail.com), stavros-vlach (stavrosvlach34@gmail.com), SalBak (savasmp18@gmail.com)
