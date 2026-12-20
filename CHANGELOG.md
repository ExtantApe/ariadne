# Changelog

## Unreleased
- **CI follows the studio's CI rules** (LM-16). A newer push cancels the older run of the same pull request, every job stops after 20 minutes (the longest run so far took 10), draft pull requests wait until they're marked ready, and the app build skips pull requests that change only docs. The tests and leak check still run on every pull request. Every runner line says why it's on GitHub's runners. `release.json` tells the studio's Mac tag helper where the version lives and how tags are named. Tested: `tools/ci-check.py` from the standards passes, and the workflows parse. Not tested yet: the run on this pull request.
- **Use Ariadne with no app open: `ariadne mcp`** (LM-14). An MCP server over stdio, standard library only, that calls the same `ariadne` commands. Read and draft only: count, scan, dupes, where, secrets (names only), plans, show, check, history, doctor, Notes folders and search, and `draft_plan`, which writes a plan with every row unapproved. Approving, moving and undoing stay in the app and the command. Tested: two new tests (the protocol, the tool list has nothing that moves, a drafted plan stays unapproved and moves nothing, bad calls get errors). Not tested: with Claude Desktop, and the Notes tools on a Mac.
- **Ariadne runs only while it's open** (LM-13, owner's decision of 2026-12-19). The window opens every time you open the app, and a menu bar icon shows while it runs. Closing the window quits it, and it no longer opens at login or reopens itself. Updating removes the old launch agent (`com.ariadne.watchdog`), and it now has a Dock icon like other windowed apps. `open_at_login` in config.json is no longer read. Tested: CI builds the app. Not tested: on a Mac, which needs the owner.

## 0.4.0
- **The Mac app has a new identifier, so grant its permissions again after updating** (D280, K724). Ariadne now uses `com.extantape.ariadne`, the same family as the ExtantApe organisation, where it was `io.github.mgilardi.ariadne`. macOS ties each permission to that identifier, so the updated app starts with none: grant Files and Folders (Desktop, Documents, Downloads), Full Disk Access (for sorting Notes) and Automation (Notes) again in System Settings > Privacy & Security. Your Ariadne folder is not touched. On first launch the app copies any web view folders from the old identifier and leaves the old ones alone. It has no Keychain items. Signing is unchanged. Plan in `docs/bundle-id-move.md`. Tested: the copy with made-up folders (once only, never overwrites, old data untouched, missing and unreadable sources, links). Not tested: a real build and launch and the permission prompts on a Mac.
- **Cards have a hairline edge and no shadow** (D231), for a flatter, calmer look. The drag ghost and dialogs, which float above the page, keep theirs.
- **Controls and focus are easier to see, and motion can be turned off.** Text fields and outlined buttons now have an edge at 3.3:1 or more against every surface, where they were about 1.3:1. The focus ring in light mode is a darker orange, 4.2:1 or more where it was 2.9:1. With Reduce motion on in System Settings, spinners and transitions stand still. From the design audit of 2026-11-16 (K677). Tested: the colors measured against each surface. Not seen on screen.
- **Release builds are harder to tamper with.** GitHub Actions are pinned to exact commits, the signing secrets reach only the step that needs them, and the write token isn't left where an install script could use it.

## 0.3.0
- **Notes batches can be undone after a crash.** Ariadne now writes the log before moving anything. Undo moves a note back only if it's still where the batch put it, so a note you've moved since stays put.
- **Locked notes can be found by name.** `ariadne where` now finds them too.
- **Your Ariadne folder is private to your account.**
- **`/undo` is now `/restore`.** Claude Code uses `/undo` for its own command. `ariadne undo` in Terminal stays the same.
- **`ariadne where <name>`.** Find where a filed file or note went, instantly and without Claude.
- **A list of every command.** Run `/commands` in a session, or `ariadne help` in Terminal.

## 0.2.2
- **A new icon and color.** Ariadne is now a spool of thread on rose, with a deep rose accent inside the app. Theseus gets a matching change.

## 0.2.1
- **Just open the app, once.** Ariadne now opens at login and reopens after a crash, the same way Theseus does, with no Login Items step. Quitting from the menu bar is respected. If it can't read a folder it watches, its window opens to say so.

## 0.2.0
- **Protected folders can no longer be bypassed.** 0.1.0 compared path text, so `~/Downloads/../Code/x`, `~/code/x`, a symlink into `~/Code`, and `Documents/zoom` all got through. Ariadne now checks where a path really leads, ignoring capitalization, and checks again at the moment of each move, including inside folder merges. Undo can still put back anything an older version moved out.
- **Every move can be undone, even after a crash.** The log entry is written before the move, not after.
- Undoing a drag takes the correction back out of `filing-rules.md`.
- One unreadable plan no longer blanks the Plans page. It's listed on its own.
- Plans, rules and config are written whole, so a crash can't leave half a file.
- Releases are signed with a stable certificate, so updates keep your macOS permissions. This release asks for them one last time.
- A drag released outside the window ends.
- New: browser tests of the window in `apps/desktop/e2e`, run by CI, plus a check that files shared with Theseus stay identical.

## 0.1.0
- Drag a file to a different folder in a plan, with undo. Ariadne records the correction in `filing-rules.md` so it can learn from it. New `ariadne move-row`.
- Softer, pastel app icon.
- New interface on the shared design system with Theseus (`brand/README.md`): a sidebar, plans split into to-review and done, a clearer review screen. Built without Apple's hardened runtime, which can silently block macOS permission dialogs on unsigned apps.
- New identity: the Cretan labyrinth in ivory on Minoan red ochre, a monochrome menu bar icon that follows light and dark mode, and matching colors in the app.
- First standalone version, split out of Theseus: the `ariadne` command, `/tidy` `/file` `/undo`, and Ariadne for Mac (plan review, history with undo, permissions).
- Protection is now built in rather than config-only: `~/Code`, git repositories, the Library folder and Ariadne's own folder are always refused, and config can only add to the protected lists.
- A partly applied plan keeps its remaining rows available, and undoing a batch makes its plan ready again.
- Note batches appear in `history` and undo with `ariadne undo`.
- Safety: a plan row with a blank or relative path is refused (a blank source used to mean the current folder). Folders containing a git repository or app folder, standard folders like Documents, and anything outside your home folder or an external drive can't be moved.
- `ariadne secrets` never prints any part of a value. It used to include matched key text in its labels.
- One failed move no longer stops a batch, and undo can retry what it had to skip. Case-only renames work.
- Clear messages instead of crashes for unreadable folders, missing plans and unquoted commas in plans. `new-plan` picks a fresh name instead of failing.
- App: can install the `ariadne` command, stops a stuck plan draft after 15 minutes, gives Claude no file access beyond Ariadne's folder and no web access while drafting, and has a content security policy. `ariadne doctor` no longer opens Notes unless asked.
