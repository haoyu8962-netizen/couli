#!/usr/bin/env python3
"""Regression tests for the brand generator and the board's two brand assets."""

import base64
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


brand = load("sync-brand")
board = load("kanban")


class BrandTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.config = json.loads((ROOT / "brand.config.json").read_text(encoding="utf-8"))
        for field in ("assets", "documentation", "preview", "tokens"):
            for name in self.config[field].values():
                self.copy(name)
        for name in ("preview.js", "apply-brand.js", "preview.css"):
            self.copy("design/brand/" + name)
        for module in (brand, board):
            patch = mock.patch.object(module, "ROOT", self.root)
            patch.start()
            self.addCleanup(patch.stop)
        self.css = self.root / self.config["tokens"]["css"]
        self.js = self.root / self.config["preview"]["browserConfig"]

    def copy(self, name):
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)

    def build(self):
        (self.root / "brand.config.json").write_text(json.dumps(self.config), encoding="utf-8")
        return brand.build_outputs()[0]

    def test_handwritten_dependencies_are_never_outputs(self):
        for section, key, name in [("preview", "browserConfig", "preview.js"),
                                   ("preview", "browserConfig", "apply-brand.js"),
                                   ("tokens", "css", "preview.css")]:
            with self.subTest(name=name), mock.patch.dict(self.config[section], {key: "design/brand/" + name}):
                path = self.root / self.config[section][key]
                before = path.read_bytes()
                with self.assertRaises(brand.BrandError):
                    brand.write_outputs(self.build())
                self.assertEqual(path.read_bytes(), before)

    def test_require_every_consumer_role(self):
        for role in ("rebateText", "rebateBackground", "sourceText", "adminCanvas"):
            with self.subTest(role=role), mock.patch.dict(self.config["semantics"]):
                del self.config["semantics"][role]
                with self.assertRaisesRegex(brand.BrandError, role):
                    self.build()

    def test_reject_asset_outside_the_preview_root(self):
        path = "site/assets/images/logo-mark.svg"
        self.copy(path)
        self.config["assets"]["logoMark"] = path
        with self.assertRaises(brand.BrandError):
            self.build()

    def test_unavailable_second_destination_restores_the_first(self):
        outputs = self.build()
        original = {p: p.read_bytes() for p in outputs}
        replace = Path.replace

        def fail_js(path, target):
            if target == self.js:
                raise OSError("cannot replace JS")
            return replace(path, target)

        for exists in (True, False):
            with self.subTest(existing_css=exists), mock.patch.object(Path, "replace", fail_js):
                if not exists:
                    self.css.unlink()
                with self.assertRaisesRegex(OSError, "cannot replace JS"):
                    brand.write_outputs({p: body + "\n" for p, body in outputs.items()})
                self.assertEqual(self.js.read_bytes(), original[self.js])
                self.assertEqual(self.css.exists(), exists)
                if exists:
                    self.assertEqual(self.css.read_bytes(), original[self.css])
                self.assertFalse(list(self.root.rglob(".sync-brand-*")))

    def test_semantic_roles_and_relocated_assets_reach_routes_and_export(self):
        self.config["semantics"].update(sourceText="color.text.primary", adminCanvas="color.background.canvas")
        self.config["assets"]["logoMark"] = self.config["assets"]["logoMono"]
        self.config["tokens"]["css"] = "design/tokens/new.css"
        entry = self.root / self.config["preview"]["entry"]
        entry.write_text(entry.read_text(encoding="utf-8").replace("variables.css", "new.css"), encoding="utf-8")
        self.css.unlink()
        brand.write_outputs(self.build())
        css = (self.root / self.config["tokens"]["css"]).read_bytes()
        for role, token in [("source-text", "text-primary"), ("admin-canvas", "background-canvas")]:
            self.assertIn(f"--brand-{role}: var(--color-{token});".encode(), css)
        svg = (self.root / self.config["assets"]["logoMark"]).read_bytes()
        handler = board.handler_for(None, {"example"})
        req = handler.__new__(handler)
        req.headers = {"Host": "example"}
        for req.path, body in [("/logo.svg", svg), ("/tokens.css", css)]:
            req.send = mock.Mock()
            req.do_GET()
            req.send.assert_called_once_with(200, body, mock.ANY)
        page = board.export_html({})
        self.assertIn(css.decode(), page)
        self.assertEqual(page.count(base64.b64encode(svg).decode()), 2)


if __name__ == "__main__":
    unittest.main()
