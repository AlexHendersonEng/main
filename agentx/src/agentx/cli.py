"""Run the interactive chat and shell-command approval prompts."""

from collections.abc import Callable
from uuid import uuid4

from langchain_core.messages import AIMessageChunk
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, Interrupt


def _extract_text(content: object) -> str:
    """Return visible text from plain or block-based message content."""
    if isinstance(content, str):
        return content

    if not isinstance(content, list):
        return ""

    text_parts = []

    # Provider chunks may also contain signatures or other non-display metadata.
    for block in content:
        if isinstance(block, str):
            text_parts.append(block)

        elif isinstance(block, dict) and block.get("type") == "text":
            text = block.get("text")

            if isinstance(text, str):
                text_parts.append(text)

    return "".join(text_parts)


def _write_stream_text(text: str) -> None:
    """Write a text fragment immediately to the terminal."""
    print(text, end="", flush=True)


def _review_commands(
    interrupt: Interrupt,
    input_fn: Callable[[str], str],
) -> list[dict[str, str]]:
    """Ask the user to approve or reject each pending shell command."""
    interrupt_value = interrupt.value
    decisions = []

    for action in interrupt_value["action_requests"]:
        command = action["args"].get("command", str(action["args"]))

        try:
            answer = input_fn(f"Approve shell command `{command}`? [y/N]: ")

        except EOFError:
            answer = ""

        # Only an explicit yes approves a command.
        if answer.strip().lower() in {"y", "yes"}:
            decisions.append({"type": "approve"})

        else:
            decisions.append(
                {
                    "type": "reject",
                    "message": (
                        "The user rejected this shell command. "
                        "Do not execute it or retry it unchanged."
                    ),
                }
            )

    return decisions


def _stream_response(
    agent: CompiledStateGraph,
    stream_input: dict[str, object] | Command,
    config: dict[str, dict[str, str]],
    write_fn: Callable[[str], None],
) -> Interrupt | None:
    """Stream assistant text and return any pending approval interrupt."""
    pending_interrupt = None
    response_started = False

    # Combine token events with updates so text streams and approvals stay visible.
    for mode, data in agent.stream(
        stream_input,
        stream_mode=["messages", "updates"],
        config=config,
    ):
        if mode == "messages":
            token, _metadata = data

            if isinstance(token, AIMessageChunk):
                text = _extract_text(token.content)

                if text:
                    if not response_started:
                        write_fn("Agent: ")
                        response_started = True

                    write_fn(text)

        elif mode == "updates" and isinstance(data, dict):
            interrupts = data.get("__interrupt__")

            if interrupts:
                pending_interrupt = interrupts[0]

    if response_started:
        write_fn("\n")

    return pending_interrupt


def run_chat(
    agent: CompiledStateGraph,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
    write_fn: Callable[[str], None] = _write_stream_text,
) -> None:
    """Keep a single agent conversation open until the user exits."""
    # Reuse one thread ID so the in-memory checkpointer retains chat context.
    config = {"configurable": {"thread_id": str(uuid4())}}
    output_fn("Agentx is ready. Type 'exit' or 'quit' to leave.")

    while True:
        try:
            message = input_fn("You: ").strip()

        except EOFError:
            output_fn("Goodbye.")
            return

        if message.lower() in {"exit", "quit"}:
            output_fn("Goodbye.")
            return

        if not message:
            continue

        stream_input: dict[str, object] | Command = {
            "messages": [{"role": "user", "content": message}]
        }

        # Finish any paused tool calls before accepting the next user turn.
        while True:
            interrupt = _stream_response(agent, stream_input, config, write_fn)

            if interrupt is None:
                break

            decisions = _review_commands(interrupt, input_fn)
            stream_input = Command(resume={"decisions": decisions})
