import pytest

from fluent.syntax.ast import from_json
from fluent.syntax.parser import FluentParser
from fluent.syntax.serializer import FluentSerializer

from . import dedent_ftl


class TestParseEntry:
    @pytest.fixture
    def parser(self):
        return FluentParser(with_spans=False)

    def test_simple_message(self, parser):
        input = "foo = Foo\n"
        output = {
            "comment": None,
            "value": {
                "elements": [{"span": None, "type": "TextElement", "value": "Foo"}],
                "span": None,
                "type": "Pattern",
            },
            "attributes": [],
            "type": "Message",
            "span": None,
            "id": {"span": None, "type": "Identifier", "name": "foo"},
        }

        message = parser.parse_entry(dedent_ftl(input))
        assert message.to_json() == output

    def test_ignore_attached_comment(self, parser):
        input = """\
            # Attached Comment
            foo = Foo
        """
        output = {
            "comment": None,
            "value": {
                "elements": [{"span": None, "type": "TextElement", "value": "Foo"}],
                "span": None,
                "type": "Pattern",
            },
            "attributes": [],
            "type": "Message",
            "id": {"name": "foo", "span": None, "type": "Identifier"},
            "span": None,
        }

        message = parser.parse_entry(dedent_ftl(input))
        assert message.to_json() == output

    def test_return_junk(self, parser):
        input = """\
            # Attached Comment
            junk
        """
        output = {
            "content": "junk\n",
            "annotations": [
                {
                    "arguments": ["="],
                    "code": "E0003",
                    "message": 'Expected token: "="',
                    "span": None,
                    "type": "Annotation",
                }
            ],
            "span": None,
            "type": "Junk",
        }

        message = parser.parse_entry(dedent_ftl(input))
        assert message.to_json() == output

    @pytest.mark.parametrize("eol", ["\n", "\r\n"])
    def test_junk_ends_at_first_possible_entry(self, parser, eol):
        source = eol.join(["broken = {", "FUNC(", "-term", ",", "other = OK"])
        first, second, third, message = parser.parse(source).body

        assert first.content == "broken = {" + eol
        assert second.content == "FUNC(" + eol
        assert third.content == "-term" + eol + "," + eol
        assert message.id.name == "other"

    def test_ignore_all_valid_comments(self, parser):
        input = """\
            # Attached Comment
            ## Group Comment
            ### Resource Comment
            foo = Foo
        """
        output = {
            "comment": None,
            "value": {
                "elements": [{"span": None, "type": "TextElement", "value": "Foo"}],
                "span": None,
                "type": "Pattern",
            },
            "attributes": [],
            "span": None,
            "type": "Message",
            "id": {"name": "foo", "span": None, "type": "Identifier"},
        }

        message = parser.parse_entry(dedent_ftl(input))
        assert message.to_json() == output

    def test_do_not_ignore_invalid_comments(self, parser):
        input = """\
        # Attached Comment
        ##Invalid Comment
        """
        output = {
            "content": "##Invalid Comment\n",
            "annotations": [
                {
                    "arguments": [" "],
                    "code": "E0003",
                    "message": 'Expected token: " "',
                    "span": None,
                    "type": "Annotation",
                }
            ],
            "span": None,
            "type": "Junk",
        }

        message = parser.parse_entry(dedent_ftl(input))
        assert message.to_json() == output


class TestSerializeEntry:
    def test_simple_message(self):
        input = {
            "comment": None,
            "value": {
                "elements": [{"type": "TextElement", "value": "Foo"}],
                "type": "Pattern",
            },
            "attributes": [],
            "type": "Message",
            "id": {"type": "Identifier", "name": "foo"},
        }
        output = """\
            foo = Foo
        """

        message = FluentSerializer().serialize_entry(from_json(input))
        assert message == dedent_ftl(output)
