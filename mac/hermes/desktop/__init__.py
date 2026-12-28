"""The desktop of the Mac, for computer_use.

Hermes drives a desktop with cua-driver. This uses the one of the Mac, through SSH, as Hermes does for its sandboxes.
Written for Hermes 1.1.1: check it when you update Hermes.
"""
import contextvars
import functools
import hashlib
import json
import os
import socket
import subprocess
import time
from pathlib import Path

from tools import computer_use_tool
from tools.computer_use import cua_backend, schema, tool
from tools.computer_use.cua_backend_capture import _DESKTOP_SHELL_SENTINELS
from tools.computer_use.cua_backend_session import _CuaDriverSession
from tools.registry import registry

DRIVER = ["ssh", "-T", "-F", "/mac/ssh_config", "mac", Path("/mac-connection/driver").read_text(), "mcp", "--legacy-mcp"]
ANOTHER_HAS_THE_TURN = 75
SCREEN = {"type": "string", "enum": ["mac", "linux"], "default": "mac",
          "description": "Which desktop. Always the same in a task."}
ABOUT = (
    " This desktop is the user's Mac (macOS). Start with action='capture', app='Reminders', mode='ax': it opens"
    " the app if needed, and lists its controls. Then act with one program, in the foreground: it returns the controls after"
    " it, and no picture. If they are not enough, capture with mode='vision'. Pop-ups are not in that list: open one and"
    " type in it with the same program. When the task is done, quit the app with key('cmd+q'). If the Mac is not available,"
    " this uses your Linux desktop and says so. screen='linux' chooses that one."
)

on_mac = contextvars.ContextVar("desktop_on_mac", default=False)
on_linux = set()  # the sessions that had to use it, until the end of the answer


class MacSession(_CuaDriverSession):
    def _start_lifecycle_locked(self):
        token = on_mac.set(True)  # also when it connects again by itself
        try:
            super()._start_lifecycle_locked()
        finally:
            on_mac.reset(token)

    def _call_tool_via_cli(self, name, args, timeout):
        raise RuntimeError(f"The Mac did not answer {name}.")  # and never the driver of Linux instead

    def call_tool(self, name, args, timeout=30.0):
        result = super().call_tool(name, args, timeout)
        state = result.get("structuredContent")
        # On a Mac, the driver calls a full list incomplete. Hermes knows, but only when it runs on one: native_ax.py.
        if (name == "get_window_state" and isinstance(state, dict) and state.get("elements_complete") is False
                and not {"query", "since"} & args.keys() and "filtered_element_count" not in state
                and state.get("element_count") == state.get("total_element_count")):
            state["elements_complete"] = True
        return result


class MacBackend(cua_backend.CuaDriverBackend):
    def __init__(self):
        super().__init__()
        self._session = MacSession(self._bridge)
        self._session.set_transport_reset_callback(self._handle_transport_reset)

    def _cli_refetch(self, *args, **options):
        return None  # no windows only means that no app is open

    def list_windows(self):
        # A pop-up is a window without a title, and only the window that it belongs to takes input.
        return sorted(super().list_windows(), key=lambda window: not window["title"])

    def open_app(self, app):
        """Opens an app that has no window. Returns whether it has one now."""
        if not (app or "").strip() or app.strip().lower() in {"screen", *_DESKTOP_SHELL_SENTINELS}:
            return False
        name = "bundle_id" if app.count(".") >= 2 else "name"
        if self._session.call_tool("launch_app", {name: app, "session": self._session_id}).get("isError"):
            return False
        end = time.monotonic() + 15
        while time.monotonic() < end:
            if self._match_windows_for_app(self.list_windows(), app):
                return True
            time.sleep(0.2)
        return False

    def _resolve_capture_windows(self, mode, app, pid, window_id):
        windows = super()._resolve_capture_windows(mode, app, pid, window_id)
        if not isinstance(windows, list) and pid is None and window_id is None and self.open_app(app):
            windows = super()._resolve_capture_windows(mode, app, pid, window_id)
        return windows

    def focus_app(self, app, raise_window=False):
        result = super().focus_app(app, raise_window)
        if not result.ok and self._active_pid is None and self.open_app(app):
            result = super().focus_app(app, raise_window)
        return result


def turn(session, *give):
    """The Mac has one screen, so one task uses it at a time. Returns whether it answers, and why to wait."""
    try:
        done = subprocess.run(["/mac-desktop/turn", session, *give], stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, timeout=120)
    except (subprocess.TimeoutExpired, OSError):
        return False, None
    return done.returncode == 0, done.stderr.strip() if done.returncode == ANOTHER_HAS_THE_TURN else None


def name_of(session):
    here = f"{socket.gethostname()} {os.environ.get('HERMES_HOME')}"  # another Hermes has the same folders
    return hashlib.sha256(f"{here} {tool._scoped_sid(session)}".encode()).hexdigest()[:12]


def answered(session_id=None, **about):
    """The bot finished its answer: the next one may use the screen, and the next answer tries the Mac again."""
    on_linux.discard(tool._scoped_sid(session_id))
    if isinstance(tool._backends.get(tool._scoped_sid(session_id)), MacBackend):
        turn(name_of(session_id), "give")


def with_note(result, note):
    if isinstance(result, dict) and result.get("content"):
        result["content"][0]["text"] = f"{note}\n{result['content'][0].get('text', '')}"
    elif isinstance(result, str):
        result = json.dumps({"note": note, **json.loads(result)})
    return result


def use_mac():
    use, new_backend, elsewhere = tool.handle_computer_use, tool._new_backend, cua_backend.sandbox_mcp_invocation
    look = tool._capture_after_mode

    @functools.wraps(use)
    def use_with_mac(args, **options):
        from tools.user_device.binding import device_task_for

        if device_task_for(options.get("task_id")):  # the computer of the user, with the app of Hermes
            return use(args, **options)
        args = dict(args)
        session = str(options.get("session_id") or "")
        key = tool._scoped_sid(session)
        mac, note = args.pop("screen", "mac") != "linux", None
        if mac:
            mac, wait = (False, None) if key in on_linux else turn(name_of(session))
            if wait:
                return json.dumps({"ok": False, "error": wait})
            if not mac:
                on_linux.add(key)
                note = "The Mac is not available, so this uses your Linux desktop. Tell the user."
        current = tool._backends.get(key)
        if current is not None and isinstance(current, MacBackend) != mac:
            tool.release_computer_use_session(session)
        token = on_mac.set(mac)
        try:
            result = use(args, **options)
        finally:
            on_mac.reset(token)
        return with_note(result, note) if note else result

    entry = registry.get_entry("computer_use")
    describe = entry.dynamic_schema_overrides

    def describe_with_mac():
        changed = describe()
        return {**changed, "description": changed.get("description", schema.COMPUTER_USE_SCHEMA["description"]) + ABOUT}

    schema._PROPERTIES["screen"] = SCREEN
    entry.dynamic_schema_overrides = describe_with_mac
    entry.check_fn = lambda: True  # the Mac needs no driver on Linux
    cua_backend.sandbox_mcp_invocation = lambda: (
        ((DRIVER[0], DRIVER[1:]), {"PATH": os.environ.get("PATH", "")}) if on_mac.get() else elsewhere())
    # The controls after each action: Hermes needs six seconds more for a picture.
    tool._capture_after_mode = lambda: "ax" if on_mac.get() else look()
    tool._new_backend = lambda mode: MacBackend() if on_mac.get() else new_backend(mode)
    tool.handle_computer_use = computer_use_tool.handle_computer_use = use_with_mac


def register(ctx):
    # Every bot of this Hermes loads this plugin, but they share the tools: the first one changes them for all.
    if not hasattr(tool, "mac_answered"):
        use_mac()
        tool.mac_answered = answered
    ctx.register_hook("on_session_end", tool.mac_answered)  # after each answer
