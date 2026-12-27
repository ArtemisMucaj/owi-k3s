"""owi mac check: fills a made-up login in Chrome on the Mac, with a vault that only exists for this."""
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

PAGE = "https://example.com"
PASSWORD = "made-up-42"
FORM = "<form><input type=email name=email autocomplete=username><input type=password name=password></form>"


def check():
    from agent.vault_store import get_vault_store
    from tools import browser_use_cli, browser_vault_tool  # noqa: F401, the second one registers its tool
    from tools.registry import registry

    spec = importlib.util.spec_from_file_location("mac_plugin", Path(__file__).with_name("__init__.py"))
    plugin = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(plugin)
    plugin.register(None)

    def use(tool, **arguments):
        answer = json.loads(registry.dispatch(tool, arguments, task_id="mac-check"))
        if not answer.get("success"):
            sys.exit(f"{tool} failed: {answer.get('error') or answer.get('stderr') or answer}")
        return answer

    def browse(code):
        return use("browser_exec", session="mac-check", code=code)["output"]

    login = {"identifier_type": "email", "identifier": "nobody@example.com", "password": PASSWORD}
    get_vault_store().add_item(kind="login", label="check", origin=PAGE, secret=login)
    where = browse(f"new_tab({PAGE!r}); wait_for_load(); js({f'document.body.innerHTML = {json.dumps(FORM)}'!r})\n"
                   "print(js('navigator.platform'))")
    try:
        if "MacIntel" not in where:
            sys.exit(f"The page did not open on the Mac: {where}")
        use("browser_vault", action="fill", handle=use("browser_vault", action="list")["items"][0]["handle"])
        filled = f"document.querySelector('[type=password]').value === {json.dumps(PASSWORD)}"
        if "True" not in browse(f"print(js({filled!r}))"):
            sys.exit("The password did not arrive in the page.")
    finally:
        browse("finish()")
    print("Hermes browses on the Mac, and its vault fills logins there.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as home:
        os.environ["HERMES_HOME"] = home
        sys.path.insert(0, "/opt/hermes")
        check()
