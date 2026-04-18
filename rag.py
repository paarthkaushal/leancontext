import uuid
import duckdb
import chonkie
import requests
from fastembed import TextEmbedding


class Rag:
    def __init__(self, local_url, model, chunk_size, overlap):
        self.local_url = local_url
        self.model = model
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.embedder = TextEmbedding("BAAI/bge-small-en-v1.5", cache_dir="models")
        self.chunker = chonkie.TokenChunker(
            chunk_size=self.chunk_size,
            chunk_overlap=self.overlap)
        self.db = duckdb.connect("rag.db")
        self.db.execute("INSTALL vss; LOAD vss; INSTALL fts; LOAD fts;")
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS chunks (
                id        VARCHAR PRIMARY KEY,
                text      TEXT,
                embedding FLOAT[384]
            )
        """)

    def add(self, text):
        chunks = self.chunker(text)
        texts = [c.text for c in chunks]
        embeddings = list(self.embedder.embed(texts))
        self.db.executemany("INSERT INTO chunks VALUES (?, ?, ?)", [
            (str(uuid.uuid4()), texts[i], embeddings[i].tolist())
            for i in range(len(texts))
        ])
        self.db.execute("PRAGMA create_fts_index('chunks', 'id', 'text', overwrite=1)")
        print(f"✅ {len(texts)} chunks indexed.")

    def search(self, query, top_k=5):
        if self.db.execute("SELECT COUNT(*) FROM chunks").fetchone()[0] == 0:
            return []
        query_vec = list(self.embedder.embed([query]))[0].tolist()
        return [row[0] for row in self.db.execute(f"""
            WITH vector_results AS (
                SELECT id, text,
                    row_number() OVER (ORDER BY array_distance(embedding, ?::FLOAT[384])) as rank
                FROM chunks LIMIT 20
            ),
            keyword_results AS (
                SELECT id, text,
                    row_number() OVER (ORDER BY score DESC) as rank
                FROM (
                    SELECT *, fts_main_chunks.match_bm25(id, ?) AS score
                    FROM chunks
                ) WHERE score IS NOT NULL LIMIT 20
            )
            SELECT
                COALESCE(v.text, k.text) as text,
                (COALESCE(1.0 / (60 + v.rank), 0.0) + COALESCE(1.0 / (60 + k.rank), 0.0)) as rrf_score
            FROM vector_results v
            FULL OUTER JOIN keyword_results k ON v.id = k.id
            ORDER BY rrf_score DESC LIMIT {top_k}
        """, [query_vec, query]).fetchall()]

    def ask(self, query, top_k=5):
        chunks = self.search(query, top_k)
        if not chunks:
            return "No documents indexed yet."
        context = "\n---\n".join(chunks)
        prompt = f"""You are a helpful assistant. Use the context below to answer the question.

CONTEXT:
{context}

QUESTION:
{query}

ANSWER:"""
        try:
            response = requests.post(
                f"{self.local_url}/api/generate",
                json={"model": self.model, "prompt": prompt, "stream": False})
            return response.json().get("response", "No response from LLM.")
        except Exception as e:
            return f"Error connecting to LLM at {self.local_url}: {e}"