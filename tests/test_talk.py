# Copyright (c) 2026 Freefall contributors
# SPDX-License-Identifier: MIT
import asyncio

import pytest

from freefall.talk import answer, ask, frame, describe


@pytest.mark.parametrize("raw", ["click 1 2", "say ok\nclick 1 2", "say ", "say " + "x"*551])
def test_no_commands(raw):
    with pytest.raises(ValueError):
        answer(raw)


def test_bad_frame():
    with pytest.raises(ValueError):
        frame(b"20 30\ninvalid")


def test_question_and_frame():
    image = frame(b"20 30\n\xff\xd8\xff\xd9")

    class Fake:
        async def stream(self, messages, images):
            assert images == [image]
            assert messages[-1].content == "Quando?"
            yield "say Às quinze horas.\n"

    assert asyncio.run(ask(Fake(), "Quando?", image)) == "Às quinze horas."


def test_local_question():
    result = describe("Qual é a sala?", ["Ouvir", "Sala 47", "Pausar"])
    assert "47" in result and "Ouvir" not in result


def test_empty_window():
    assert "Não consegui" in describe("O que está na tela?", [])
