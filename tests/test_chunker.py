from codesearch.chunker import BIG_CLASS_LINES, chunk_python, chunk_windows


def big_class(extra_methods=""):
    filler = "\n".join(f"    attr_{i} = {i}" for i in range(BIG_CLASS_LINES))
    return (
        "class Big:\n"
        '    """Docstring."""\n'
        f"{filler}\n"
        "    @property\n"
        "    def first(self):\n"
        "        return 1\n"
        "\n"
        "    async def second(self):\n"
        "        return 2\n"
        f"{extra_methods}"
    )


def test_top_level_function_includes_its_decorator():
    chunks = chunk_python("@cache\ndef f():\n    return 1\n", "a.py")
    assert len(chunks) == 1 and chunks[0].kind == "function"
    assert chunks[0].start_line == 1 and chunks[0].text.startswith("@cache")


def test_small_class_stays_in_one_chunk():
    source = "class Small:\n    def a(self):\n        return 1\n    def b(self):\n        return 2\n"
    chunks = chunk_python(source, "a.py")
    assert [c.kind for c in chunks] == ["class"]
    assert "def b" in chunks[0].text


def test_big_class_is_split_into_a_header_and_one_chunk_per_method():
    chunks = chunk_python(big_class(), "a.py")
    assert [c.kind for c in chunks] == ["class", "method", "method"]
    assert [c.name for c in chunks] == ["Big", "Big.first", "Big.second"]
    assert "def first" not in chunks[0].text        # the header holds no method bodies
    assert "Docstring" in chunks[0].text


def test_method_chunks_have_correct_lines_and_keep_decorators():
    source = big_class()
    chunks = chunk_python(source, "a.py")
    first = chunks[1]
    assert first.text.splitlines()[0].strip() == "@property"
    assert source.splitlines()[first.start_line - 1].strip() == "@property"
    assert source.splitlines()[first.end_line - 1].strip() == "return 1"


def test_async_methods_are_found():
    names = [c.name for c in chunk_python(big_class(), "a.py")]
    assert "Big.second" in names


def test_big_class_without_methods_is_kept_whole():
    source = "class Config:\n" + "\n".join(f"    key_{i} = {i}" for i in range(BIG_CLASS_LINES + 5)) + "\n"
    chunks = chunk_python(source, "a.py")
    assert len(chunks) == 1 and chunks[0].kind == "class"


def test_file_that_does_not_parse_falls_back_to_windows():
    chunks = chunk_python("def broken(:\n    pass\n", "a.py")
    assert chunks and all(c.kind == "window" for c in chunks)


def test_script_with_only_top_level_code_falls_back_to_windows():
    chunks = chunk_python("x = 1\nprint(x)\n", "a.py")
    assert chunks and chunks[0].kind == "window"


def test_windows_overlap_and_cover_the_file():
    source = "\n".join(f"line {i}" for i in range(100))
    chunks = chunk_windows(source, "a.txt", size=40, overlap=10)
    assert chunks[0].start_line == 1 and chunks[-1].end_line == 100
    assert chunks[1].start_line == 31   # 10 lines of overlap with the first window