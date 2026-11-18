# Getting started

How to run VerseNet on your own machine.

## Prerequisites

- **Python 3.10+** for the API (the author uses 3.13)
- **Python 3.12** for building these docs (Jupyter Book 0.15 does not work on 3.13)
- **Neo4j Desktop** with **Java 21** and the **APOC** plugin, running the VerseNet database

## 1. Clone and install

```powershell
git clone https://github.com/Martin0101010101/VerseNet.git
cd VerseNet
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Configure the database connection

Copy `.env.example` to `.env` in the project root and set your Neo4j password:

```text
NEO4J_URI=neo4j://127.0.0.1:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your-password
```

`.env` is ignored by git, so the password never leaves your machine.

## 3. Start the API

Start the database in Neo4j Desktop first, then:

```powershell
.venv\Scripts\activate
uvicorn src.cross_reference.api.server:app --reload --port 8000
```

`start_api.bat` does the same thing.

| Page | URL |
|---|---|
| Reader (text, focus graph, search) | <http://127.0.0.1:8000> |
| Arc diagram | <http://127.0.0.1:8000/arc> |
| Interactive API docs | <http://127.0.0.1:8000/docs> |
| Health check | <http://127.0.0.1:8000/api/health> |

## 4. Run the tests

The tests mock the database, so they run without Neo4j or a `.env` file. The tests of the reader page run its own script in [Node.js](https://nodejs.org); if Node is not installed that one test is skipped and says so:

```powershell
.venv\Scripts\activate
python -m unittest discover -s tests -t .
```

## 5. Rebuild the cross-reference data (optional)

Only needed if you change the cleaning rules. See [Cross-references](../data/cross-references.md) ("The pipeline").

## 6. Build these docs

```powershell
.venv312\Scripts\activate
jb build docs/
```

Open `docs/_build/html/index.html` in a browser. Pushing to `main` rebuilds and deploys the site to GitHub Pages automatically.
