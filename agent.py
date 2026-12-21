from pathlib import Path

RAG_DIR = Path("docs/rag")

def retrieve_docs(query: str) -> list[str]:
    terms = [t.lower() for t in query.split() if len(t) > 2]
    hits = []
    if not RAG_DIR.exists():
        return hits
    for path in sorted(RAG_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if any(t in text.lower() for t in terms):
            hits.append(f"[{path.name}] {text[:400]}")
    return hits

if __name__ == "__main__":
    print("RAG docs found:", len(retrieve_docs("mqtt tls group04")))
