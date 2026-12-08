from codesearch.tokenizer import tokenize


def test_camel_case_is_split_and_whole_name_kept():
    tokens = tokenize("getUserName")
    assert "getusername" in tokens
    assert {"get", "user", "name"} <= set(tokens)


def test_snake_case_is_split():
    assert {"get", "user", "name"} <= set(tokenize("get_user_name"))


def test_acronyms_stay_together():
    tokens = tokenize("HTTPServer")
    assert "http" in tokens and "server" in tokens


def test_single_characters_are_dropped():
    assert "x" not in tokenize("x = 1")