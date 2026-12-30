"""A tiny agent with two branches, used as a coverage target."""

from heckle.toolbox import ToolBox


def branchy_agent(user_text: str, tools: ToolBox) -> str:
    if "search" in user_text:
        return tools.call("search", query=user_text)
    return "nothing to do"
