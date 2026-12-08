from fastapi.testclient import TestClient

from codesearch.api import SearcherPool, Settings, create_app

LONG_TEXT = "\n".join(f"line {i}" for i in range(50))
ROWS = [
    ("src/a.py", 1, 10, "function", "load_config", "def load_config():\n    return 1"),
    ("src\\b.py", 5, 54, "window", "lines 5-54", LONG_TEXT),
]


def make_client(calls=None):
    def factory(mode, db_path, no_docs, max_per_file, bm25_weight, vector_weight):
        if calls is not None:
            calls.append((mode, no_docs, max_per_file))
        return ROWS, lambda query, k: [(0, 0.50), (1, 0.20)][:k]

    settings = Settings(db_path="unused.db", mode="vector", weak_score=0.30)
    pool = SearcherPool(settings, factory=factory)
    return TestClient(create_app(pool=pool, settings=settings))


def test_health():
    assert make_client().get("/health").json() == {"status": "ok", "mode": "vector"}


def test_search_returns_expected_fields():
    data = make_client().get("/search", params={"q": "load config"}).json()
    first = data["results"][0]
    assert data["mode"] == "vector" and data["query"] == "load config"
    assert first["file"] == "src/a.py" and first["name"] == "load_config"
    assert first["rank"] == 1 and first["start_line"] == 1 and first["end_line"] == 10


def test_windows_paths_are_returned_with_forward_slashes():
    data = make_client().get("/search", params={"q": "x"}).json()
    assert data["results"][1]["file"] == "src/b.py"
    assert data["results"][1]["name"] is None  # windows have no real name


def test_weak_flag_only_in_vector_mode():
    client = make_client()
    vector = client.get("/search", params={"q": "x", "mode": "vector"}).json()["results"]
    bm25 = client.get("/search", params={"q": "x", "mode": "bm25"}).json()["results"]
    assert [r["weak"] for r in vector] == [False, True]
    assert [r["weak"] for r in bm25] == [False, False]


def test_long_snippets_are_truncated():
    second = make_client().get("/search", params={"q": "x"}).json()["results"][1]
    assert len(second["snippet"].splitlines()) == 12
    assert second["truncated"] is True


def test_k_limits_the_number_of_results():
    data = make_client().get("/search", params={"q": "x", "k": 1}).json()
    assert len(data["results"]) == 1


def test_bad_input_is_rejected():
    client = make_client()
    assert client.get("/search", params={"q": ""}).status_code == 422
    assert client.get("/search", params={"q": "   "}).status_code == 422
    assert client.get("/search", params={"q": "x", "k": 100}).status_code == 422
    assert client.get("/search", params={"q": "x", "mode": "nonsense"}).status_code == 422
    assert client.get("/search").status_code == 422


def test_each_setup_is_built_only_once():
    calls = []
    client = make_client(calls)
    for _ in range(3):
        client.get("/search", params={"q": "x", "mode": "bm25"})
    client.get("/search", params={"q": "x", "mode": "vector"})
    assert sorted(c[0] for c in calls) == ["bm25", "vector"]


def test_info_reports_size():
    info = make_client().get("/info").json()
    assert info["chunks"] == 2 and info["files"] == 2


def test_homepage_is_served():
    response = make_client().get("/")
    assert response.status_code == 200 and "CodeSearch" in response.text


def test_homepage_must_be_revalidated_by_browsers():
    response = make_client().get("/")
    assert response.headers["cache-control"] == "no-cache"


def test_examples_come_from_the_configured_file(tmp_path, monkeypatch):
    from codesearch.api import load_examples

    file = tmp_path / "demo.json"
    file.write_text('[{"query": "one"}, {"query": "two"}, {"query": "three"}]', encoding="utf-8")
    monkeypatch.setenv("CODESEARCH_EXAMPLES", str(file))
    assert load_examples(limit=2) == ["one", "two"]


def test_missing_or_broken_examples_file_gives_no_examples(tmp_path, monkeypatch):
    from codesearch.api import load_examples

    monkeypatch.setenv("CODESEARCH_EXAMPLES", str(tmp_path / "nope.json"))
    assert load_examples() == []
    broken = tmp_path / "broken.json"
    broken.write_text("{ not json", encoding="utf-8")
    monkeypatch.setenv("CODESEARCH_EXAMPLES", str(broken))
    assert load_examples() == []


def test_info_includes_attribution_for_the_indexed_project():
    def factory(mode, db_path, no_docs, max_per_file, bm25_weight, vector_weight):
        return ROWS, lambda query, k: [(0, 0.5)]

    settings = Settings(db_path="unused.db", repo_name="Flask",
                        repo_url="https://github.com/pallets/flask", repo_license="BSD-3-Clause")
    client = TestClient(create_app(pool=SearcherPool(settings, factory=factory), settings=settings))
    info = client.get("/info").json()
    assert info["repo_name"] == "Flask"
    assert info["repo_url"] == "https://github.com/pallets/flask"
    assert info["repo_license"] == "BSD-3-Clause"