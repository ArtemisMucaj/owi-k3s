---
name: mac
description: The user's Reminders, Notes, Calendar and other apps, on their Mac. Read this when they ask for a reminder, a note or an event, unless they want you to message them at some time.
---

# Mac

`computer_use` and `browser_exec` work on the user's Mac (macOS, 1024x768), in a virtual machine next to you. Your own Linux desktop is `screen="linux"`.

## Apps

Two calls are enough for most tasks. To add a reminder:

1. `{"action": "capture", "app": "Reminders", "mode": "ax"}` opens it, and lists its controls.
2. `{"action": "program", "code": "key('cmd+n');type('buy milk');key('return')"}` returns the controls after it: check them there.

Then quit with `{"action": "program", "code": "key('cmd+q')"}`. Leave the app open if the user asks, or if it was open before you.

- **Reminders**: do not ask for a date if the user gave none. An empty row stays below the new one. Ignore it. To complete one, press the circle before its name.
- **Notes**: `key('cmd+n');wait(700);type('Title');key('return');type('text')`. It saves by itself.
- **Calendar**: `press(find(/^Add Event$/)[0].index);wait(700);type('Lunch tomorrow at 13:00');key('return');wait(1000)`. The list then has the event, with its date and times.

## Websites

- **Sign in** with `browser_vault`: open the page with `browser_exec`, then `list`, `fill`, and submit. If the login is not saved, `save_login` asks the user for it.
- To download or upload files, use a session of `browser_exec` whose name starts with `linux-`: the Mac would keep them on its own disk.
- Use Safari only if the user asks for it.

## The user

- They see the Mac in your screen view, and can take control there. Your calls are then refused: wait until they hand it back.
- That view can show your Linux desktop instead: run `/mac-screen/show linux`, and back with `/mac-screen/show mac`. Tell them to close and open it again.
- Never type passwords or codes yourself. For an Apple Account, System Settings or a password in an app, ask them to take control and do it.
- Ask before you send a message, buy something or delete something.
