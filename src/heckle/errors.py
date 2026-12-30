"""Errors that belong to Heckle's harness rather than to the agent under test."""


class HarnessError(BaseException):
    """The harness cannot run the agent (for example, a model server is down).

    Derives from BaseException so it is never recorded as an agent crash.
    """
