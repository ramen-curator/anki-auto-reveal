# Auto Reveal (Customizable Answer Timer)

An Anki add-on that automatically flips the card and shows the answer after a customizable delay.

## Why?

When reviewing flashcards, it's easy to overthink — spending 30+ seconds struggling to remember a word or concept, often ending in frustration.

This add-on helps break that cycle by automatically showing the answer after a set time: just enough to test recall, not long enough to get stuck.

> **Note for Anki 23.12+ users:** Anki now includes a built-in *Auto Advance* feature in Deck Options. This add-on remains useful if you want auto-reveal to stay **always on** without toggling it each session, filter by **Note Type**, or apply an automatic **2× delay** for cards tagged `longform`.

## Features

- Automatically shows the answer side after a user-defined delay (supports decimals, minimum 1s)
- Supports filtering by **Note Type** and **Deck Name** (includes subdecks; leave blank to apply to all)
- Automatic **2× delay** for cards tagged as `longform`
- Built on official Anki `gui_hooks` (safe timer cancellation when flipping manually, leaving review, or switching profiles)
- Lightweight, self-contained, GUI-based configuration (no code editing required)

## Install

Install from AnkiWeb:  
[Auto Reveal on AnkiWeb](https://ankiweb.net/shared/info/1616044684) (Code: `1616044684`)

## Settings

Find the settings in the Anki top menu:  
**Tools → Auto Reveal Settings**

## Packaging for AnkiWeb

To generate an `.ankiaddon` package for AnkiWeb or manual installation, run:

```powershell
powershell.exe -File build.ps1
```

This creates auto-reveal.ankiaddon in the project directory containing:

- `__init__.py`
- `manifest.json`
- `README.md`

If PowerShell blocks script execution, run once:

```powershell
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
```

## License

MIT. You can use it, modify it, or ignore it. Just don't set it to 0 seconds — that’s cheating.
