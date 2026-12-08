import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import sys
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PackagingTests(unittest.TestCase):
    def test_build_uses_spec_without_installing(self):
        build = load("packaging_build", ROOT / "build.py")
        with patch.object(build.subprocess, "run") as run:
            build.build_executable()
        args = run.call_args.args[0]
        self.assertEqual(args[:3], [build.sys.executable, "-m", "PyInstaller"])
        self.assertIn(str(ROOT / "PrivateAgent.spec"), args)
        self.assertEqual(run.call_args.kwargs["cwd"], ROOT)
        self.assertEqual(run.call_count, 1)

    def test_resources_exclude_secrets_user_data_and_symlinks(self):
        build = load("packaging_build", ROOT / "build.py")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for name in ("frontend/index.html", "plugins/skills/a/SKILL.md",
                         "plugins/.env", "plugins/.env.local", "plugins/data/token.txt",
                         "plugins/skills/a/__pycache__/a.pyc", "plugins/.git/config"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("test", encoding="utf-8")
            resources = build.resource_files(root)
            self.assertEqual({str(Path(src).relative_to(root)).replace("\\", "/")
                              for src, dest in resources},
                             {"frontend/index.html", "plugins/skills/a/SKILL.md"})
            self.assertIn((str(root / "frontend/index.html"), "frontend"), resources)

    def test_launcher_is_portable(self):
        launcher = (ROOT / "Start_Agent.bat").read_text()
        self.assertIn('%~dp0', launcher)
        self.assertIn('.venv\\Scripts\\python.exe', launcher)
        self.assertNotIn('C:\\Users\\', launcher)
        self.assertIn('-m backend.api.main', launcher)
        self.assertIn('exit /b', launcher.lower())

    def test_build_failure_propagates(self):
        build = load("packaging_build", ROOT / "build.py")
        with patch.object(build.subprocess, "run", side_effect=subprocess.CalledProcessError(2, "build")):
            with self.assertRaises(subprocess.CalledProcessError):
                build.build_executable()

    def test_resource_symlink_is_not_bundled(self):
        build = load("packaging_build", ROOT / "build.py")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "frontend").mkdir()
            (root / "private.txt").write_text("private")
            try:
                (root / "frontend/link.txt").symlink_to(root / "private.txt")
            except OSError:
                self.skipTest("symlink creation is unavailable")
            self.assertEqual(build.resource_files(root), [])

    def test_spec_packages_expected_resources(self):
        calls = {}
        class AnalysisResult:
            pure = scripts = binaries = datas = []
        def analysis(*args, **kwargs):
            calls.update(kwargs)
            return AnalysisResult()
        exec(compile((ROOT / "PrivateAgent.spec").read_text(), "spec", "exec"),
             {"SPECPATH": str(ROOT), "Analysis": analysis,
              "PYZ": lambda *a: None, "EXE": lambda *a, **k: None})
        destinations = [dest for src, dest in calls["datas"]]
        self.assertIn("frontend", destinations)
        self.assertTrue(any(dest.startswith("plugins") for dest in destinations))
        self.assertEqual(calls["pathex"], [str(ROOT)])

    def test_resource_contract_source_and_frozen(self):
        paths = load("source_paths", ROOT / "backend/core/paths.py")
        self.assertEqual(paths.FRONTEND_DIR, ROOT / "frontend")
        self.assertEqual(paths.PLUGINS_DIR, ROOT / "plugins")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with patch.object(sys, "_MEIPASS", str(folder / "bundle"), create=True), \
                    patch.object(sys, "frozen", True, create=True), \
                    patch.object(sys, "executable", str(folder / "PrivateAgent.exe")):
                paths = load("frozen_paths", ROOT / "backend/core/paths.py")
            self.assertEqual(paths.FRONTEND_DIR, folder / "bundle/frontend")
            self.assertEqual(paths.PLUGINS_DIR, folder / "bundle/plugins")
            self.assertEqual(paths.PROJECT_ROOT, folder)

    def test_requirements_declare_runtime_and_development_dependencies(self):
        requirements = (ROOT / "requirements.txt").read_text()
        for dependency in ("fastapi", "uvicorn", "chromadb", "requests", "pydantic", "httpx",
                           "python-dotenv", "PyYAML", "opencv-python", "numpy", "Pillow",
                           "imageio", "imageio-ffmpeg"):
            self.assertRegex(requirements, r"(?m)^" + dependency + r"(?:\[[^]]+\])?>=.+,<.+$")
        dev = (ROOT / "requirements-dev.txt").read_text()
        self.assertIn("-r requirements.txt", dev)
        self.assertIn("pytest>=", dev)
        self.assertIn("pyinstaller>=", dev)


class SkillAuditTests(unittest.TestCase):
    def audit(self):
        return load("skill_audit", ROOT / "scripts/audit_skills.py")

    def test_inventory_yaml_references_duplicates_and_credentials(self):
        audit = self.audit()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("a", "b"):
                path = root / "plugins/skills" / folder
                path.mkdir(parents=True)
                (path / "SKILL.md").write_text(
                    "---\nname: same\ndescription: example\n---\n"
                    "[missing](references/missing.md) `scripts/run.py` API_KEY\n")
            a = root / "plugins/skills/a"
            (a / "scripts").mkdir()
            (a / "scripts/run.py").write_text("import requests\n")
            (a / "requirements.txt").write_text("requests>=2\n")
            (a / ".env").write_text("SECRET_VALUE_DO_NOT_EXPORT")
            report = audit.audit_skills(root)
            self.assertEqual(len(report["skills"]), 2)
            self.assertEqual(report["status"], "static-only")
            self.assertTrue(report["duplicate_names"])
            self.assertTrue(report["duplicate_content"])
            first = report["skills"][0]
            self.assertEqual(first["kind"], "instruction-with-executables")
            self.assertTrue(first["dependency_manifests"])
            self.assertTrue(first["credential_indicators"])
            self.assertTrue(any(r["status"] == "missing" for r in first["path_references"]))
            self.assertNotIn("SECRET_VALUE_DO_NOT_EXPORT", json.dumps(report))

    def test_unsafe_yaml_is_reported_not_executed(self):
        audit = self.audit()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plugins/skills/a"
            path.mkdir(parents=True)
            (path / "SKILL.md").write_text(
                "---\n!!python/object/apply:os.system ['exit 1']\n---\n")
            self.assertTrue(audit.audit_skills(Path(tmp))["skills"][0]["issues"])

    def test_checked_in_inventory_matches_every_skill_and_is_repeatable(self):
        audit = self.audit()
        files = list(audit.files_under(ROOT / "plugins"))
        if (ROOT / ".git").exists():
            tracked = set(subprocess.check_output(
                ["git", "ls-files", "-z", "--", "plugins"], cwd=ROOT, encoding="utf-8"
            ).split("\0"))
            # The checked-in report inventories the files shipped in this repository.
            files = [path for path in files if path.relative_to(ROOT).as_posix() in tracked]
        with patch.object(audit, "files_under", return_value=files):
            report = audit.audit_skills(ROOT)
        expected = sorted(p.relative_to(ROOT).as_posix() for p in files if p.name == "SKILL.md")
        self.assertEqual([s["path"] for s in report["skills"]], expected)
        saved = json.loads((ROOT / "docs/architecture/SKILLS_AUDIT.json").read_text(encoding="utf-8"))
        self.assertEqual(report, saved)
        self.assertEqual(audit.markdown(report),
                         (ROOT / "docs/architecture/SKILLS_AUDIT.md").read_text(encoding="utf-8"))

    def test_environment_files_are_never_opened(self):
        audit = self.audit()
        original = Path.read_bytes
        def guarded(path):
            self.assertFalse(path.name.startswith(".env"), "audit opened an environment file")
            return original(path)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "plugins/skills/a"
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text("---\nname: a\ndescription: a\n---\n")
            (folder / ".env").write_text("DO_NOT_READ")
            (folder / ".env.local").write_text("DO_NOT_READ")
            with patch.object(Path, "read_bytes", guarded):
                self.assertEqual(audit.audit_skills(Path(tmp))["skill_count"], 1)

    def test_nested_skills_own_their_files_and_duplicate_yaml_is_flagged(self):
        audit = self.audit()
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "plugins/skills"
            child = parent / "child"
            child.mkdir(parents=True)
            (parent / "SKILL.md").write_text("---\nname: parent\ndescription: parent\n---\n")
            (child / "SKILL.md").write_text("---\nname: a\nname: b\n---\n")
            (child / "run.py").write_text("def broken(:\n")
            rows = audit.audit_skills(Path(tmp))["skills"]
            self.assertEqual(rows[0]["kind"], "instruction-only")
            self.assertTrue(rows[1]["issues"])
            self.assertEqual(rows[1]["executables"][0]["syntax"], "invalid")


if __name__ == "__main__":
    unittest.main()
