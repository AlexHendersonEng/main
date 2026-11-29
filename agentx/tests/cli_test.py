"""Tests for the interactive chat and command approval flow."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from langchain_core.messages import AIMessageChunk
from langgraph.types import Command

from agentx.cli import run_chat


class RunChatTest(unittest.TestCase):
    """Check chat flow and rejected command handling."""

    def test_rejected_command_is_not_approved(self) -> None:
        """Resume a pending shell command with an explicit rejection."""
        interrupt = SimpleNamespace(
            value={
                "action_requests": [
                    {
                        "name": "execute",
                        "args": {"command": "echo do not run"},
                    }
                ]
            }
        )
        agent = Mock()
        agent.stream.side_effect = [
            iter([("updates", {"__interrupt__": [interrupt]})]),
            iter(
                [
                    (
                        "messages",
                        (AIMessageChunk(content="The command was rejected."), {}),
                    )
                ]
            ),
        ]
        responses = iter(["make a change", "n", "exit"])
        output = []
        streamed_text = []

        run_chat(
            agent,
            input_fn=lambda _prompt: next(responses),
            output_fn=output.append,
            write_fn=streamed_text.append,
        )

        self.assertEqual(agent.stream.call_count, 2)
        resume_command = agent.stream.call_args_list[1].args[0]
        self.assertIsInstance(resume_command, Command)
        self.assertEqual(
            resume_command.resume,
            {
                "decisions": [
                    {
                        "type": "reject",
                        "message": (
                            "The user rejected this shell command. "
                            "Do not execute it or retry it unchanged."
                        ),
                    }
                ]
            },
        )
        self.assertEqual(
            agent.stream.call_args_list[0].kwargs["config"],
            agent.stream.call_args_list[1].kwargs["config"],
        )
        self.assertEqual(
            streamed_text,
            ["Agent: ", "The command was rejected.", "\n"],
        )

    def test_exits_without_invoking_agent(self) -> None:
        """Leave the chat loop without making a model request."""
        agent = Mock()

        run_chat(
            agent,
            input_fn=lambda _prompt: "exit",
            output_fn=lambda _message: None,
        )

        agent.stream.assert_not_called()

    def test_streams_text_blocks_without_provider_metadata(self) -> None:
        """Print text chunks while ignoring non-text provider metadata."""
        first_message = AIMessageChunk(
            content=[
                {"type": "text", "text": "Hello"},
                {"type": "text_signature", "signature": "hidden"},
            ]
        )
        second_message = AIMessageChunk(content=[{"type": "text", "text": ", world!"}])
        agent = Mock()
        agent.stream.return_value = iter(
            [
                ("messages", (first_message, {})),
                ("messages", (second_message, {})),
                ("updates", {"model": {"status": "complete"}}),
            ]
        )
        responses = iter(["say hello", "exit"])
        streamed_text = []

        run_chat(
            agent,
            input_fn=lambda _prompt: next(responses),
            output_fn=lambda _message: None,
            write_fn=streamed_text.append,
        )

        self.assertEqual(
            streamed_text,
            ["Agent: ", "Hello", ", world!", "\n"],
        )
        self.assertEqual(
            agent.stream.call_args.kwargs["stream_mode"],
            ["messages", "updates"],
        )
