"""
The agent loop, tested with a fake LLM that follows a script. No API key, no cost.
"""
from contextlib import closing

from cerveau.agent import Agent
from cerveau.db import connect
from cerveau.llm import Reply, ToolCall


class FakeChat:
    """
    Pretends to be an LLM: returns the scripted replies in order, records what it was sent.
    """
    def __init__(self, replies):
        self.replies = list(replies)
        self.sent = []

    def add_user(self, text):
        self.sent.append(text)

    def add_tool_results(self, results):
        self.sent += [content for _, content in results]

    def step(self):
        return self.replies.pop(0)


def test_question_uses_tools_and_hides_names(db_path):
    chat = FakeChat([
        Reply("", [ToolCall("1", "search", {"table": "projects", "filters": {"country": "Italy"}})]),
        Reply("", [ToolCall("2", "get_related", {"table": "projects", "record_id": 8})]),
        Reply("TALENT_02 a travaillé en Italie."),
    ])
    agent = Agent("fake", db_path=db_path, chat=chat)
    reply = agent.ask("Quels talents avons-nous engagés en Italie ?")
    assert reply.text == "TALENT_02 a travaillé en Italie."
    assert "Marc Delorme" not in " ".join(chat.sent)  # the LLM never saw the real name
    assert agent.show(reply.text, real_names=True) == "Marc Delorme a travaillé en Italie."


def test_user_text_is_masked(db_path):
    chat = FakeChat([Reply("OK")])
    Agent("fake", db_path=db_path, chat=chat).ask("Parle-moi de Marc Delorme")
    assert chat.sent[0] == "Parle-moi de TALENT_02"


def add_call():
    return ToolCall("1", "add_record", {"table": "opportunities", "fields": {
        "title": "Bose x Florence", "organization": "Bose", "project": "Florence Wedding",
        "deal_type": "paid", "stage": "idea"}})


def count(db_path):
    with closing(connect(db_path)) as conn:
        return conn.execute("SELECT COUNT(*) FROM opportunities").fetchone()[0]


def test_write_waits_for_confirmation(db_path):
    chat = FakeChat([Reply("Je prépare l'ajout.", [add_call()]), Reply("C'est ajouté.")])
    agent = Agent("fake", db_path=db_path, chat=chat)
    before = count(db_path)
    reply = agent.ask("Ajoute une opportunité Bose sur le projet Florence")
    assert reply.pending is not None and count(db_path) == before  # nothing saved yet
    reply = agent.resume(confirmed=True)
    assert count(db_path) == before + 1 and reply.text == "C'est ajouté."


def test_cancel_saves_nothing(db_path):
    chat = FakeChat([Reply("", [add_call()]), Reply("D'accord, rien n'a été ajouté.")])
    agent = Agent("fake", db_path=db_path, chat=chat)
    before = count(db_path)
    agent.ask("Ajoute une opportunité Bose")
    agent.resume(confirmed=False)
    assert count(db_path) == before


def test_cancel_blocks_a_new_proposal(db_path):
    # After Annuler, an LLM that tries to propose again gets an error, not a new card.
    chat = FakeChat([Reply("", [add_call()]), Reply("", [add_call()]), Reply("Qu'est-ce que je dois changer ?")])
    agent = Agent("fake", db_path=db_path, chat=chat)
    agent.ask("Ajoute une opportunité Bose")
    reply = agent.resume(confirmed=False)
    assert reply.pending is None and reply.text == "Qu'est-ce que je dois changer ?"


def test_bad_write_goes_back_to_the_llm(db_path):
    bad = ToolCall("1", "add_record", {"table": "opportunities", "fields": {"title": "x", "organization": "Boze"}})
    chat = FakeChat([Reply("", [bad]), Reply("Je ne trouve pas cette marque.")])
    reply = Agent("fake", db_path=db_path, chat=chat).ask("Ajoute Boze")
    assert reply.pending is None
    assert "No organizations called" in chat.sent[-1]