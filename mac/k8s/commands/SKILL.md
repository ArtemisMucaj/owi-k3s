---
name: mac
description: Use the user's Mac. For Apple apps (Reminders, Notes, Calendar, Messages, Safari...), and for websites where the user is signed in on the Mac. Read this before you use the Mac.
---

# Mac

You have two desktops. Your own runs Linux: `computer_use` and `browser_exec` work there. The other one is a Mac (macOS, 1024x768), in a virtual machine next to you. You reach it from your terminal, with the commands in `/mac`.

- **Apps**: `/mac/open-app`, `/mac/cua-driver` and `/mac/close-app`.
- **Websites**: `browser_exec`, in a session that starts with `mac-`. Use the Mac if the user asks for it, or is signed in there. Otherwise, use your own browser.

Everything takes a session: a short label for your task, like `buy-milk`. Use the same one in the whole task, and another one for each task. The Mac has one screen, so one bot uses its apps at a time: the commands wait for your turn. Chrome has no such limit.

## Apps

1. Open the app. This waits for its window, and prints its ids and its controls:

   ```sh
   /mac/open-app com.apple.reminders buy-milk
   ```

2. Act. Do all you can in one terminal command. To add a reminder, with the ids from step 1:

   ```sh
   /mac/cua-driver call invoke_menu '{"pid":PID,"window_id":WINDOW,"session":"buy-milk","path":["File","New Reminder"]}'
   /mac/cua-driver call run_steps '{"session":"buy-milk","observe":{},"steps":[{"tool":"type_text","args":{"pid":PID,"window_id":WINDOW,"text":"buy milk","delivery_mode":"foreground"}},{"tool":"press_key","args":{"pid":PID,"window_id":WINDOW,"key":"return","delivery_mode":"foreground"}}]}'
   ```

3. Check the controls in its answer, then close the app, which also lets the next bot use the Mac:

   ```sh
   /mac/close-app PID buy-milk
   ```

What you need to know:

- `open-app` replaces `launch_app`, `list_windows` and `sleep`. Do not run `describe`: the examples here work.
- Always type and press keys with `"delivery_mode":"foreground"`. Without it, many apps ignore Return and lose what you typed.
- To click a control, use the token of its row `[N]`: `{"tool":"click","args":{"pid":PID,"window_id":WINDOW,"element_token":"SNAPSHOT:N"}}`, with the `snapshot_id` of the last answer. An older token does not work.
- `run_steps` does not take `invoke_menu`: call it on its own, just before.
- In Reminders, an empty row stays below the new one. Ignore it. To complete one, click the circle before its name.
- In Notes (`com.apple.Notes`), make a note with File > New Note, then type. It saves by itself.
- Calendar is `com.apple.iCal`: File > New Event.
- The controls are quicker to read than a picture. If they do not tell enough: `/mac/cua-driver call get_window_state` with `"include_accessibility_tree":false` gives a screenshot.
- Leave the app open if the user asks, or if it was open before you.
- For anything else, the driver has its own guide: `/mac/cua-driver call get_guide '{"topic":"overview"}'`.

## Websites

Use `browser_exec` with a `session` that starts with `mac-`, like `mac-my-task`: it runs in your own tab of Chrome on the Mac. Everything else works as usual. Without `mac-`, it is your own browser, on Linux.

```python
new_tab("https://example.com")
wait_for_load()
print(js("document.body.innerText")[:3000])
```

- **Sign in** with `browser_vault`: open the page with `browser_exec`, then `list`, `fill`, and submit. It fills the page that you used last. If the login is not saved, `save_login` asks the user for it.
- **When you finish**, run `finish()` in the same session. It closes your tabs, and Chrome if nobody else uses it. Not before a step that needs the page.

Use Safari (`/mac/open-app com.apple.Safari my-task https://example.com`) only if the user asks for it: it is slower, because you use it like any other app.

## The user

- They see the Mac in your screen view, and can take control there. The commands then stop: wait until they hand it back.
- That view can show your Linux desktop instead: `/mac/screen linux`, and back with `/mac/screen mac`. Tell them to close and open it again.
- Never type passwords or codes yourself: on websites, use `browser_vault`. For an Apple Account, System Settings or a password in an app, ask them to take control and do it.
- Ask before you send a message, buy something or delete something.
- If the Mac does not answer, it is off. Tell them.
