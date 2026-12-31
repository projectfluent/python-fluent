from os.path import join

import pytest
from fluent.runtime import FluentLocalization, FluentResourceLoader
from fluent.runtime.errors import FluentReferenceError

from .utils import build_file_tree


@pytest.fixture
def localization(tmp_path):
    build_file_tree(
        tmp_path,
        {
            "de": {"app.ftl": "ok = Fertig\n"},
            "en": {
                "app.ftl": (
                    "save = Save { $file }\n"
                    "    .aria-label = Save in { $folder }\n"
                    "    .title = By { $author }\n"
                    "input =\n"
                    "    .placeholder = { $email }\n"
                )
            },
        },
    )
    return FluentLocalization(
        ["de", "en"], ["app.ftl"], FluentResourceLoader(join(tmp_path, "{locale}"))
    )


class TestLocalization:
    def test_init(self):
        l10n = FluentLocalization(
            ["en"], ["file.ftl"], FluentResourceLoader("{locale}")
        )
        assert callable(l10n.format_value)

    def test_format_value_collects_only_value_errors(self, localization):
        errors = []
        value = localization.format_value("save", errors=errors)
        assert value == localization.format_value("save") == "Save file"
        assert errors == [FluentReferenceError("Unknown external: file")]

    def test_format_message_collects_attribute_and_value_errors(self, localization):
        errors = []
        message = localization.format_message("save", errors=errors)
        assert message == localization.format_message("save")
        assert message.value == "Save file"
        assert message.attributes == {
            "aria-label": "Save in folder",
            "title": "By author",
        }
        assert sorted(str(error) for error in errors) == [
            "Unknown external: author",
            "Unknown external: file",
            "Unknown external: folder",
        ]

    def test_attribute_only_message_appends_errors(self, localization):
        previous = ValueError("previous error")
        errors = [previous]
        message = localization.format_message("input", errors=errors)
        assert message == (None, {"placeholder": "email"})
        assert errors == [previous, FluentReferenceError("Unknown external: email")]

    def test_successful_fallback_does_not_report_errors(self, localization):
        errors = []
        value = localization.format_value("save", {"file": "notes.txt"}, errors=errors)
        assert value == "Save notes.txt"
        assert errors == []

    def test_missing_messages_keep_their_fallback(self, localization):
        errors = []
        assert localization.format_value("missing", errors=errors) == "missing"
        assert localization.format_message("missing", errors=errors) == ("missing", {})
        assert localization.format_value("input", errors=errors) == "input"
        assert errors == []

    def test_bundles(self, tmp_path):
        build_file_tree(
            tmp_path,
            {
                "de": {
                    "one.ftl": "one = in German\n  .foo = one in German\n",
                    "two.ftl": "two = in German\n  .foo = two in German\n",
                },
                "fr": {"two.ftl": "three = in French\n  .foo = three in French\n"},
                "en": {
                    "one.ftl": "four = exists\n  .foo = four in English\n",
                    "two.ftl": "five = exists\n  .foo = five in English\n"
                    + "bar =\n  .foo = bar in English\n"
                    + "baz = baz in English\n",
                },
            },
        )
        l10n = FluentLocalization(
            ["de", "fr", "en"],
            ["one.ftl", "two.ftl"],
            FluentResourceLoader(join(tmp_path, "{locale}")),
        )
        bundles_gen = l10n._bundles()
        bundle_de = next(bundles_gen)
        assert bundle_de.locales[0] == "de"
        assert bundle_de.has_message("one")
        assert bundle_de.has_message("two")
        bundle_fr = next(bundles_gen)
        assert bundle_fr.locales[0] == "fr"
        assert not bundle_fr.has_message("one")
        assert bundle_fr.has_message("three")
        assert list(l10n._bundles())[:2] == [bundle_de, bundle_fr]
        bundle_en = next(bundles_gen)
        assert bundle_en.locales[0] == "en"
        assert l10n.format_value("one") == "in German"
        assert l10n.format_value("two") == "in German"
        assert l10n.format_value("three") == "in French"
        assert l10n.format_value("four") == "exists"
        assert l10n.format_value("five") == "exists"
        assert l10n.format_value("bar") == "bar"
        assert l10n.format_value("baz") == "baz in English"
        assert l10n.format_value("not-exists") == "not-exists"
        assert tuple(l10n.format_message("one")) == (
            "in German",
            {"foo": "one in German"},
        )
        assert tuple(l10n.format_message("two")) == (
            "in German",
            {"foo": "two in German"},
        )
        assert tuple(l10n.format_message("three")) == (
            "in French",
            {"foo": "three in French"},
        )
        assert tuple(l10n.format_message("four")) == (
            "exists",
            {"foo": "four in English"},
        )
        assert tuple(l10n.format_message("five")) == (
            "exists",
            {"foo": "five in English"},
        )
        assert tuple(l10n.format_message("bar")) == (None, {"foo": "bar in English"})
        assert tuple(l10n.format_message("baz")) == ("baz in English", {})
        assert tuple(l10n.format_message("not-exists")) == ("not-exists", {})


class TestResourceLoader:
    def test_all_exist(self, tmp_path):
        build_file_tree(
            tmp_path,
            {
                "en": {
                    "one.ftl": "one = exists",
                    "two.ftl": "two = exists",
                }
            },
        )
        loader = FluentResourceLoader(join(tmp_path, "{locale}"))
        resources_list = list(loader.resources("en", ["one.ftl", "two.ftl"]))
        assert len(resources_list) == 1
        resources = resources_list[0]
        assert len(resources) == 2

    def test_one_exists(self, tmp_path):
        build_file_tree(tmp_path, {"en": {"two.ftl": "two = exists"}})
        loader = FluentResourceLoader(join(tmp_path, "{locale}"))
        resources_list = list(loader.resources("en", ["one.ftl", "two.ftl"]))
        assert len(resources_list) == 1
        resources = resources_list[0]
        assert len(resources) == 1

    def test_none_exist(self, tmp_path):
        loader = FluentResourceLoader(join(tmp_path, "{locale}"))
        resources_list = list(loader.resources("en", ["one.ftl", "two.ftl"]))
        assert len(resources_list) == 0
