"""Chrome on the Mac, for the browser tools of Hermes.

A session of browser_exec whose name starts with mac- runs in Chrome on the Mac, in its own tab. The other sessions stay
in the browser of Hermes. browser_vault follows: it fills the page that browser_exec used last, wherever it is.
Written for Hermes 1.1.1: run `owi mac check` when you update Hermes.
"""
import functools
import subprocess

PREFIX = "mac-"
CHROME = "http://127.0.0.1:9222"
# One at a time. -o: the connection to the Mac, which stays open, must not keep the lock.
START = ["flock", "-o", "-w", "90", "/tmp/mac-chrome.lock", "/mac/chrome"]
# The last one to finish closes Chrome, unless the user has a page open.
FINISH = """\
def finish():
    tabs = [tab for tab in list_tabs() if not tab["url"].startswith(("about:", "chrome:"))]
    if any(tab["owner"] != "you" for tab in tabs):
        for tab in tabs:
            if tab["owner"] == "you":
                close_tab(tab)
    else:
        cdp("Browser.close")
    print("Closed.")
"""


def start_chrome():
    """Returns what went wrong, or None."""
    try:
        done = subprocess.run(START, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=150)
    except subprocess.TimeoutExpired:
        return "The Mac does not answer."
    return (done.stderr.strip() or "Chrome did not start on the Mac.") if done.returncode else None


def register(ctx):
    from tools import browser_use_cli as browser

    if getattr(browser, "has_mac", False):
        return  # another bot of this Hermes loaded it, and they share these functions
    route, execute = browser._route_backend, browser.browser_exec

    @functools.wraps(route)
    def route_with_mac(env, session, *args, **options):
        if not session.startswith(PREFIX):
            return route(env, session, *args, **options)
        problem = start_chrome()
        if not problem:
            env["BU_CDP_URL"] = CHROME
        return problem

    @functools.wraps(execute)
    def execute_with_mac(code, session="", *args, **options):
        if code and (session or "").startswith(PREFIX):
            code = FINISH + code
        return execute(code, session, *args, **options)

    browser._route_backend, browser.browser_exec = route_with_mac, execute_with_mac
    browser.has_mac = True
