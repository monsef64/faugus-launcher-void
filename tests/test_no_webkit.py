"""Regression tests for the WebKit-free launcher (no GTK runtime required)."""
import ast
from pathlib import Path
from types import SimpleNamespace
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "faugus/launcher.py").read_text()
TREE = ast.parse(SOURCE)


def method(class_name, method_name, namespace):
    cls = next(node for node in TREE.body if isinstance(node, ast.ClassDef) and node.name == class_name)
    node = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == method_name)
    module = ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[]))
    exec(compile(module, str(ROOT / "faugus/launcher.py"), "exec"), namespace)
    return namespace[method_name]


class WebKitFreeTests(unittest.TestCase):
    def test_runtime_code_has_no_webkit_imports_or_removed_dialogs(self):
        for path in (ROOT / "faugus").glob("*.py"):
            source = path.read_text()
            self.assertNotIn("WebKit", source, str(path))
            self.assertNotIn("webkit", source, str(path))
        names = {node.name for node in TREE.body if isinstance(node, (ast.ClassDef, ast.FunctionDef))}
        self.assertTrue({"EpicLoginDialog", "GogLoginDialog", "WhatsNewDialog", "show_whats_new"}.isdisjoint(names))
        self.assertNotIn("checkbox_whats_new", SOURCE)

    def test_sign_in_button_only_explains_unavailability(self):
        calls = []
        handler = method("AddGame", "on_button_store_login_clicked", {"show_store_sign_in_unavailable": calls.append})
        parent = object()
        handler(parent, object())
        self.assertEqual(calls, [parent])

    def test_unauthenticated_store_game_warns_without_launching_login(self):
        calls = []
        game = SimpleNamespace(gameid="game")
        button = SimpleNamespace(set_sensitive=lambda value: None)
        parent = SimpleNamespace(button_play=button, running={}, edit_mode_visible=lambda: False)
        namespace = {
            "GLib": SimpleNamespace(timeout_add=lambda *args: None),
            "game_store": lambda game: "egs",
            "STORES": {"egs": {"account": lambda: None}},
            "show_store_sign_in_unavailable": calls.append,
        }
        handler = method("Main", "on_button_play_clicked", namespace)
        handler(parent, game=game)
        self.assertEqual(calls, [parent])

    def test_signed_in_and_running_games_are_not_blocked(self):
        class ReachedLaunch(Exception):
            pass

        def launch_path():
            raise ReachedLaunch

        game = SimpleNamespace(gameid="game")
        button = SimpleNamespace(set_sensitive=lambda value: None)
        for running, account in (({}, True), ({"game": 123}, False)):
            parent = SimpleNamespace(button_play=button, running=running,
                                     edit_mode_visible=lambda: False, carrousel_active=launch_path)
            namespace = {
                "GLib": SimpleNamespace(timeout_add=lambda *args: None),
                "game_store": lambda game: "egs",
                "STORES": {"egs": {"account": lambda: account}},
                "show_store_sign_in_unavailable": lambda parent: self.fail("blocked an existing game"),
            }
            handler = method("Main", "on_button_play_clicked", namespace)
            with self.assertRaises(ReachedLaunch):
                handler(parent, game=game)


if __name__ == "__main__":
    unittest.main()
