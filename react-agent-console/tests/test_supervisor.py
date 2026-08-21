from react_agent_console.supervisor import _parse_route


def test_parses_exact_labels():
    assert _parse_route("PRODUCT_AGENT") == "product_agent"
    assert _parse_route("todo_agent") == "todo_agent"
    assert _parse_route("general_agent") == "general_agent"
    assert _parse_route("FINISH") == "FINISH"


def test_falls_back_to_keyword_heuristic():
    assert _parse_route("I think we should check the todo list") == "todo_agent"
    assert _parse_route("Let's look at the product catalog") == "product_agent"


def test_defaults_to_general_agent_when_unclear():
    assert _parse_route("I'm not sure what to do") == "general_agent"
    assert _parse_route("just saying hi") == "general_agent"
