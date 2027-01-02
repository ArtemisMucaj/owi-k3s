"""Chrome on the Mac, as the browser of the bots.

browser_exec runs there, each session in its own tab. It runs in the Linux browser of Hermes if the Mac does not answer,
or if the name of the session starts with linux-. browser_vault follows: it fills the page that browser_exec used last.
Written for Hermes 1.1.3: check it when you update Hermes.
"""
import contextvars
import functools
import hashlib
import os
import subprocess

MAC, LINUX = "mac-", "linux-"
CHROME = "http://127.0.0.1:9222"
# One at a time, also with the other Hermes. -o: what chrome leaves running must not keep the lock.
START = ["flock", "-o", "-w", "90", "/mac-lock/chrome.lock", "/mac-browser/chrome"]
USER_HAS_CONTROL = 75
ABOUT = (
    " This browser is Chrome on the user's Mac, where they may be signed in. If the Mac is not available, the code runs in "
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
on_linux = set()  # the tasks and sessions that had to use it, until the end of the answer


def start_chrome():
    """Returns whether Chrome is ready, and what to tell the bot if it must wait for the user."""
    try:
        done = subprocess.run(START, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=150)
    except (subprocess.TimeoutExpired, OSError):
        return False, None
    return done.returncode == 0, done.stderr.strip() if done.returncode == USER_HAS_CONTROL else None


def name_on_mac(session, conversation):
    """Without a name, a session would share the first tab of Chrome with the other bots."""
    if session.startswith(MAC):
        return session
    if session and len(session) <= 60:
        return MAC + session
    return MAC + hashlib.sha256(f"{os.environ.get('HERMES_HOME')} {conversation} {session}".encode()).hexdigest()[:12]


def answered(task_id=None, **about):
    """The next answer tries the Mac again."""
    on_linux.difference_update([known for known in on_linux if known[0] == task_id])


def use_mac():
    from tools import browser_use_cli as browser
    from tools.registry import tool_error

    route, execute, describe = browser._route_backend, browser.browser_exec, browser._description_header

    @functools.wraps(route)
    def route_with_mac(env, *args, **options):
        if not on_mac.get():
            return route(env, *args, **options)
        env["BU_CDP_URL"] = CHROME

    @functools.wraps(execute)
    def execute_with_mac(code, session="", timeout_s=browser._DEFAULT_TIMEOUT_S, task_id=None, local=False,
                         conversation=None):
        session = session or ""
        if not (code and code.strip()) or local:
            return execute(code, session, timeout_s, task_id, local, conversation)
        if session.startswith(LINUX):
            return execute(NOTHING_TO_FINISH + code, session, timeout_s, task_id, conversation=conversation)
        name = name_on_mac(session, conversation or task_id)  # a task may last one answer, a conversation stays
        if (task_id, name) not in on_linux:
            ready, wait = start_chrome()
            if wait:
                return tool_error(wait)
            if ready:
                token = on_mac.set(True)
                try:
                    return execute(FINISH + code, name, timeout_s, task_id, conversation=conversation)
                finally:
                    on_mac.reset(token)
        on_linux.add((task_id, name))
        note = 'print("The Mac is not available, so this uses your Linux browser. Tell the user.")\n'
        return execute(NOTHING_TO_FINISH + note + code, session.removeprefix(MAC), timeout_s, task_id,
                       conversation=conversation)

    browser._route_backend, browser.browser_exec = route_with_mac, execute_with_mac
    browser._description_header = lambda: describe() + ABOUT


def register(ctx):
    from tools import browser_use_cli as browser

    # Every bot of this Hermes loads this plugin, but they share the tools: the first one changes them for all.
    if not hasattr(browser, "mac_answered"):
        use_mac()
        browser.mac_answered = answered
    ctx.register_hook("on_session_end", browser.mac_answered)  # after each answer
