"""Tests for the opaque window base, without requiring a GTK display."""
import ast
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
import weakref


ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(os.environ.get("FAUGUS_LAUNCHER_SOURCE", ROOT / "faugus/launcher.py"))
TREE = ast.parse(SOURCE.read_text())


def load_method(name, namespace):
    cls = next(node for node in TREE.body if isinstance(node, ast.ClassDef) and node.name == "Main")
    node = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == name)
    module = ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[]))
    exec(compile(module, str(SOURCE), "exec"), namespace)
    return namespace[name]


def rgba(r, g, b, a=1):
    return SimpleNamespace(red=r, green=g, blue=b, alpha=a)


class ThemeBackgroundTests(unittest.TestCase):
    def render_css(self, colors, foreground=(255, 255, 255)):
        calls = []
        context = SimpleNamespace(lookup_color=lambda name: (name in colors, colors.get(name)))
        window = SimpleNamespace(get_style_context=lambda: context,
                                 get_named_rgb=lambda name, fallback: foreground)
        update = load_method("update_window_background", {
            "Gtk": SimpleNamespace(STYLE_PROVIDER_PRIORITY_USER=800),
            "add_css_once": lambda *args: calls.append(args),
        })
        self.assertFalse(update(window))
        key, css, priority = calls[0]
        self.assertEqual(key, "main_window_background")
        self.assertEqual(priority, 801)
        self.assertIn("window.main-window", css)
        self.assertIn("background-image: none", css)
        return css

    def test_opaque_theme_color_and_alpha(self):
        self.assertIn("rgb(51, 102, 153)", self.render_css({"theme_bg_color": rgba(.2, .4, .6, .2)}))

    def test_transparent_color_uses_alternative(self):
        colors = {"theme_bg_color": rgba(0, 0, 0, 0), "window_bg_color": rgba(1, .5, 0)}
        self.assertIn("rgb(255, 128, 0)", self.render_css(colors))

    def test_missing_colors_have_readable_opaque_fallbacks(self):
        self.assertIn("rgb(246, 245, 244)", self.render_css({}, (10, 10, 10)))
        self.assertIn("rgb(30, 30, 34)", self.render_css({}, (255, 255, 255)))

    def test_theme_changes_schedule_refresh(self):
        signals, pending, calls = {}, [], []
        settings = SimpleNamespace(find_property=lambda name: name,
                                   connect=lambda name, fn: signals.setdefault(name, fn))
        style = SimpleNamespace(connect=lambda name, fn: signals.setdefault("adw:" + name, fn))
        namespace = {
            "weakref": weakref,
            "GLib": SimpleNamespace(idle_add=lambda fn: pending.append(fn)),
            "Gtk": SimpleNamespace(Settings=SimpleNamespace(get_default=lambda: settings)),
            "Adw": SimpleNamespace(StyleManager=SimpleNamespace(get_default=lambda: style)),
        }
        install = load_method("install_window_background", namespace)
        class Window:
            theme_engine = "adwaita"
            def update_window_background(self): calls.append("update")
            def connect(self, name, fn): signals[name] = fn
        window = Window()
        install(window)
        self.assertEqual(calls, ["update"])
        for name in ("realize", "notify::gtk-theme-name", "notify::gtk-application-prefer-dark-theme",
                     "notify::gtk-interface-color-scheme", "adw:notify::dark"):
            signals[name]()
        self.assertEqual(len(pending), 5)
        for fn in pending:
            self.assertFalse(fn())
        self.assertEqual(len(calls), 6)


if __name__ == "__main__":
    unittest.main()
