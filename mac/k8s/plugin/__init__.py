"""The browser and the desktop of the bots are on the Mac, or on Linux if the Mac does not answer.

Written for Hermes 1.1.1: check it when you update Hermes.
"""


def register(ctx):
    from tools import registry

    # Every bot of this Hermes loads this plugin, but they share the tools: the first one changes them for all.
    if not hasattr(registry, "mac"):
        from . import browser, desktop

        browser.use_mac()
        desktop.use_mac()
        registry.mac = browser, desktop
    for part in registry.mac:
        ctx.register_hook("on_session_end", part.answered)  # after each answer
