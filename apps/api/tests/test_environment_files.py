from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
PUBLIC_FRONTEND_VARIABLES = {"VITE_API_BASE_URL"}


def _example_variables() -> set[str]:
    lines = (REPO_ROOT / ".env.example").read_text().splitlines()
    return {line.split("=", 1)[0] for line in lines if "=" in line and not line.startswith("#")}


def test_only_allowlisted_variables_are_exposed_to_the_browser() -> None:
    exposed = {name for name in _example_variables() if name.startswith("VITE_")}

    assert exposed <= PUBLIC_FRONTEND_VARIABLES


def test_real_environment_files_and_databases_are_git_ignored() -> None:
    ignored = (REPO_ROOT / ".gitignore").read_text().splitlines()

    assert {".env", ".env.*", "!.env.example", "var/", "*.db"} <= set(ignored)


def test_the_image_build_context_is_an_allow_list_without_environment_files() -> None:
    rules = [
        line
        for line in (REPO_ROOT / ".dockerignore").read_text().splitlines()
        if line and not line.startswith("#")
    ]

    assert rules[0] == "*"
    assert {".env", ".env.*"} <= set(rules)
    assert not any(rule.startswith("!") and ".env" in rule for rule in rules)
