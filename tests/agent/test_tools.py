from ai_workspace.agent.tools import Tool, call, schema

ECHO = Tool(
    "echo", "Repeat the text.", {"text": "what to repeat"}, lambda text: f"echo {text}"
)


def test_a_tool_is_described_for_the_api_with_required_text_arguments():
    assert schema(ECHO) == {
        "type": "function",
        "function": {
            "name": "echo",
            "description": "Repeat the text.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "what to repeat"}
                },
                "required": ["text"],
            },
        },
    }


def test_a_known_tool_runs_with_its_arguments():
    assert call({"echo": ECHO}, "echo", '{"text": "hi"}') == "echo hi"


def test_a_bad_request_becomes_an_error_message_not_a_crash():
    tools = {"echo": ECHO}

    assert call(tools, "rm", "{}") == "Error: there is no tool called 'rm'."
    assert call(tools, "echo", "not json") == "Error: the arguments are not valid JSON."
    assert call(tools, "echo", '{"text": 1}').startswith("Error: echo takes exactly")
    assert call(tools, "echo", '{"text": "a", "path": "/etc"}').startswith("Error:")
