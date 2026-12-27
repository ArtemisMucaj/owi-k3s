"""Chrome on the Mac, as the browser of the bots.

browser_exec runs there, each session in its own tab. It runs in the Linux browser of Hermes if the Mac does not answer,
or if the name of the session starts with linux-. browser_vault follows: it fills the page that browser_exec used last.
Written for Hermes 1.1.1: check it when you update Hermes.
"""
import contextvars
import functools
import hashlib
import os
import subprocess
import time

MAC, LINUX = "mac-", "linux-"
CHROME = "http://127.0.0.1:9222"
# One at a time. -o: what /mac/chrome leaves running must not keep the lock.
START = ["flock", "-o", "-w", "90", "/tmp/mac-chrome.lock", "/mac/chrome"]
USER_HAS_CONTROL = 75
STAY = 600  # seconds: a task that had to start on Linux stays there while it goes on
ABOUT = (
    " This browser is Chrome on the user's Mac, where they may be signed in. If the Mac does not answer, the code runs in "
    "your Linux browser and the output says so: other tabs, other sign-ins. To choose Linux, start the name of the session "
    "with linux-: do so to download or upload files, which the Mac would keep on its own disk. When the task is done, "
    "call finish() to close your tabs."
)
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
NOTHING_TO_FINISH = "finish = lambda: None\n"

on_mac = contextvars.ContextVar("on_mac", default=False)
on_linux = {}  # the sessions that had to start there, and when they were last used


def start_chrome():
    """Returns whether Chrome is ready, and what to tell the bot if it must wait for the user."""
    try:
        done = subprocess.run(START, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=150)
    except (subprocess.TimeoutExpired, OSError):
        return False, None
    return done.returncode == 0, done.stderr.strip() if done.returncode == USER_HAS_CONTROL else None


def name_on_mac(session, task):
    """Without a name, a session would share the first tab of Chrome with the other bots."""
    if session.startswith(MAC):
        return session
    if session and len(session) <= 60:
        return MAC + session
    return MAC + hashlib.sha256(f"{os.environ.get('HERMES_HOME')} {task} {session}".encode()).hexdigest()[:12]


def register(ctx):
    from tools import browser_use_cli as browser
    from tools.registry import tool_error

    if getattr(browser, "has_mac", False):
        return  # another bot of this Hermes loaded it, and they share these functions
    route, execute, describe = browser._route_backend, browser.browser_exec, browser._description_header

    @functools.wraps(route)
    def route_with_mac(env, *args, **options):
        if not on_mac.get():
            return route(env, *args, **options)
        env["BU_CDP_URL"] = CHROME

    @functools.wraps(execute)
    def execute_with_mac(code, session="", timeout_s=browser._DEFAULT_TIMEOUT_S, task_id=None, local=False):
        session = session or ""
        if not (code and code.strip()) or local:
            return execute(code, session, timeout_s, task_id, local)
        if session.startswith(LINUX):
            return execute(NOTHING_TO_FINISH + code, session, timeout_s, task_id)
        name = name_on_mac(session, task_id)
        if time.monotonic() - on_linux.get((task_id, name), -STAY) >= STAY:
            ready, wait = start_chrome()
            if wait:
                return tool_error(wait)
            if ready:
                on_linux.pop((task_id, name), None)
                token = on_mac.set(True)
                try:
                    return execute(FINISH + code, name, timeout_s, task_id)
                finally:
                    on_mac.reset(token)
        on_linux[task_id, name] = time.monotonic()
        note = 'print("The Mac does not answer: this runs in your Linux browser.")\n'
        return execute(NOTHING_TO_FINISH + note + code, session.removeprefix(MAC), timeout_s, task_id)

    browser._route_backend, browser.browser_exec = route_with_mac, execute_with_mac
    browser._description_header = lambda: describe() + ABOUT
    browser.has_mac = True
