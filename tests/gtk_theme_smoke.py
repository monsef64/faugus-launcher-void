"""Render the actual GTK window background under Xvfb and sample its pixels."""
import ast
import os
from pathlib import Path
import subprocess
import tempfile

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
source = Path(os.environ.get("FAUGUS_LAUNCHER_SOURCE", ROOT / "faugus/launcher.py"))
tree = ast.parse(source.read_text())
main = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "Main")
methods = [node for node in main.body if isinstance(node, ast.FunctionDef)
           and node.name in ("get_named_rgb", "update_window_background")]
providers = {}


def add_css_once(key, css, priority):
    if key not in providers:
        providers[key] = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), providers[key], priority)
    providers[key].load_from_data(css.encode())


namespace = {"Gtk": Gtk, "add_css_once": add_css_once}
exec(compile(ast.fix_missing_locations(ast.Module(body=methods, type_ignores=[])), str(source), "exec"), namespace)


class Window(Gtk.Window):
    get_named_rgb = namespace["get_named_rgb"]
    update_window_background = namespace["update_window_background"]


window = Window()
window.add_css_class("main-window")
window.set_decorated(False)
window.set_default_size(240, 160)
window.set_child(Gtk.Box())
window.present()
theme = Gtk.CssProvider()
Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), theme, Gtk.STYLE_PROVIDER_PRIORITY_USER)
loop = GLib.MainLoop()
errors = []
cases = [("#367ba2", (54, 123, 162)), ("#a45a30", (164, 90, 48))]


def apply_theme(index):
    color, _ = cases[index]
    theme.load_from_data((f"@define-color theme_bg_color {color}; "
                          "window.main-window { background-color: transparent; background-image: none; }").encode())
    GLib.timeout_add(300, apply_fix, index)
    return False


def apply_fix(index):
    window.update_window_background()
    GLib.timeout_add(500, check_pixel, index)
    return False


def check_pixel(index):
    try:
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "screen.png"
            subprocess.run(["import", "-window", "root", str(image)], check=True)
            with Image.open(image) as screenshot:
                actual = screenshot.convert("RGB").getpixel((100, 80))
        expected = cases[index][1]
        if any(abs(a - b) > 3 for a, b in zip(actual, expected)):
            raise AssertionError(f"theme {index}: expected {expected}, got {actual}")
        print(f"theme {index}: opaque background {actual}", flush=True)
        if index + 1 < len(cases):
            GLib.timeout_add(100, apply_theme, index + 1)
        else:
            loop.quit()
    except Exception as exc:
        errors.append(exc)
        loop.quit()
    return False


GLib.timeout_add(200, apply_theme, 0)
loop.run()
window.destroy()
if errors:
    raise errors[0]
