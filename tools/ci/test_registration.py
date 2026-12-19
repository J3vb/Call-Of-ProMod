"""Regression cases for the hosted Unreal test inventory."""

from pathlib import Path
import unittest
from unittest.mock import patch

from .registration import TEST_DIR, check_registration


NAME = "CallOfProMod.UI.Example"
CASE = f'IMPLEMENT_SIMPLE_AUTOMATION_TEST(FExample, "{NAME}", Flags)'


class RegistrationTests(unittest.TestCase):
    def check(self, source, required=frozenset({NAME}), **others):
        files = {TEST_DIR + "Example.cpp": source, **others}
        with patch.object(Path, "read_text", autospec=True,
                          side_effect=lambda path, **kwargs: files[path.as_posix()]):
            check_registration(files, required)

    def test_multiline_comments_and_custom_base(self):
        self.check(f"""
            const char* URL = "https://example.org"; /* example */
            IMPLEMENT_CUSTOM_SIMPLE_AUTOMATION_TEST (
                FExample, FBase, // test name
                "{NAME}", EAutomationTestFlags::EditorContext)
        """)

    def test_comment_or_string_cannot_replace_definition(self):
        for source in (f"// {CASE}", f"/*\n{CASE}\n*/", f'R"doc({CASE})doc"'):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, NAME):
                self.check(source)

    def test_new_case_requires_registration(self):
        extra = "CallOfProMod.UI.New"
        source = CASE + f'\nIMPLEMENT_NETWORKED_AUTOMATION_TEST(FNew, "{extra}", Flags, 2)'
        with self.assertRaisesRegex(ValueError, "REQUIRED_TESTS.*" + extra):
            self.check(source)
        self.check(source, {NAME, extra})

    def test_duplicate_across_files(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.check(CASE, **{TEST_DIR + "Another.cpp": CASE})

    def test_cannot_hide_new_test_outside_tests_directory(self):
        with self.assertRaisesRegex(ValueError, "Move"):
            self.check(CASE, **{"CallOfProMod/Source/Another.cpp": CASE})

    def test_empty_suite_and_unrecognised_names_fail(self):
        with self.assertRaisesRegex(ValueError, "Empty"):
            self.check("", set())
        for bad in ('"OtherProject.Example"', "DynamicName"):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "literal"):
                self.check(CASE + "\n" + CASE.replace(f'"{NAME}"', bad))
