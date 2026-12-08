# eng — free Mac app that runs your coding tasks on its own branch

**English** · [Deutsch](#deutsch)

eng is a free Mac app from [Werkbank Tools](https://werkbank-tools.github.io/). You queue a task in plain English. eng hands it to the coding agent you already use (goose by default, or opencode), works on a **separate git branch** so your main branch is never touched, runs your own test command, retries once if the tests fail, and reports the result. Everything runs on your Mac. Nothing is sent to us. No account, no tracking. (Formerly named Helm ENG in v1.0.0; your task queue still lives in `~/.helm/`, so nothing needs to be moved.)

**Price:** the core app is free. Pro is planned at $10 per month (see the site); you do not need it for anything in this repo.

## What it does today (v1.0.1)

- Queue of tasks stored locally in `~/.helm/tasks.db` (SQLite).
- For each task: checks out your base branch, creates `eng/task-<id>`, asks your coding agent to do the work, then runs your `verify_cmd` (for example `pytest -q` or `npx playwright test`). If it fails, the agent gets the test output and one more try.
- Commits locally on that branch and shows the diff summary. It never pushes.
- Window with a live log and a "Run Next Queued Task Now" button. It also checks the queue every 5 seconds.
- Add tasks from the terminal (`eng_cli.py add`) or by mail: send yourself a message with `[ENG]` in the subject; only mail from your own address is accepted (`eng_cli.py poll`).

What it does **not** do (yet): it does not install a coding agent for you, it has no model routing, no automatic rollback, and no scheduled morning brief. Those are ideas for later versions, not features of this download.

## Requirements

- A Mac with Python 3 that includes Tk (python.org installer, or `brew install python-tk`).
- `git`.
- A coding agent CLI on your PATH: [goose](https://github.com/block/goose) (default) or `opencode`.

## Install

1. Download **eng-1.0.1-mac.zip** and `SHA256SUMS.txt` from the [latest release](../../releases/latest).
2. Optional check: `shasum -a 256 -c SHA256SUMS.txt` in the download folder.
3. Double-click the zip, then drag **eng.app** to Applications.
4. **The app is not signed with a paid Apple developer account**, so macOS asks before the first start:
   - macOS 14 and earlier: right-click (or Control-click) **eng.app** → **Open** → **Open**.
   - macOS 15 and newer: double-click once and close the warning, then go to **System Settings → Privacy & Security**, scroll down and press **Open Anyway** next to "eng".
   - Terminal alternative: `xattr -dr com.apple.quarantine "/Applications/eng.app"`

   You only do this once.
5. Create the config file:
   ```
   mkdir -p ~/.helm
   cp "/Applications/eng.app/Contents/Resources/app/projects.example.json" ~/.helm/projects.json
   ```
   Open `~/.helm/projects.json` and set your own repo paths, `default_branch`, `verify_cmd` and `agent_cli`.
6. Start the app, then queue a task:
   ```
   python3 "/Applications/eng.app/Contents/Resources/app/eng_cli.py" add my-site "Fix footer link" "The footer link on /contact goes nowhere. Fix it."
   ```
   The app picks it up within five seconds. Review the branch `eng/task-1` in your repo and merge it when you are happy.

Email bridge (optional): set `HELM_EMAIL_USER` and `HELM_EMAIL_APP_PASSWORD` (an app password) in your shell, set `owner_email` in the config, then run `eng_cli.py poll` and `eng_cli.py report`. The credentials stay in your environment and are never written to disk by eng.

## Build from source

```
bash build_mac_app.sh      # writes dist/eng.app
```

## Safety notes

- eng runs the commands in your `verify_cmd` and starts your coding agent in your repo. Only point it at repos you trust, and use test commands you wrote.
- Work happens on a new branch and is committed locally only. Look at the diff before merging.

License: MIT. Questions and ideas: open an issue.

---

## Deutsch

**eng** ist eine kostenlose Mac-App von [Werkbank Tools](https://werkbank-tools.github.io/de/). Sie stellen eine Aufgabe in einfachen Worten in die Warteschlange. eng gibt sie an den Coding-Agenten weiter, den Sie schon nutzen (standardmäßig goose, alternativ opencode), arbeitet auf einem **eigenen Git-Branch**, sodass Ihr Hauptzweig unberührt bleibt, führt Ihren eigenen Testbefehl aus, versucht es bei fehlgeschlagenen Tests einmal erneut und meldet das Ergebnis. Alles läuft auf Ihrem Mac. Es werden keine Daten an uns gesendet. Kein Konto, kein Tracking. (In v1.0.0 hieß die App noch Helm ENG; Ihre Aufgaben-Warteschlange bleibt in `~/.helm/`, es muss nichts verschoben werden.)

**Preis:** Die Basis-App ist kostenlos. Pro ist mit 10 $ pro Monat geplant (siehe Website); für diesen Download brauchen Sie Pro nicht.

### Was die App heute kann (v1.0.1)

- Lokale Aufgaben-Warteschlange in `~/.helm/tasks.db` (SQLite).
- Pro Aufgabe: wechselt auf Ihren Basis-Branch, legt `eng/task-<id>` an, lässt den Coding-Agenten arbeiten und führt dann Ihren `verify_cmd` aus (z. B. `pytest -q`). Schlägt er fehl, bekommt der Agent die Testausgabe und einen weiteren Versuch.
- Commit nur lokal auf diesem Branch, mit Zusammenfassung der Änderungen. eng pusht nie.
- Fenster mit Live-Protokoll und der Schaltfläche „Run Next Queued Task Now“. Die Warteschlange wird zusätzlich alle 5 Sekunden geprüft.
- Aufgaben per Terminal (`eng_cli.py add`) oder per E-Mail mit `[ENG]` im Betreff; es werden nur Mails von Ihrer eigenen Adresse angenommen (`eng_cli.py poll`).

Was die App **noch nicht** kann: Sie installiert keinen Coding-Agenten für Sie, und es gibt keine Modellauswahl, kein automatisches Zurückrollen und keinen geplanten Morgenbericht. Das sind Ideen für spätere Versionen, keine Funktionen dieses Downloads.

### Voraussetzungen

- Ein Mac mit Python 3 inklusive Tk (Installer von python.org oder `brew install python-tk`).
- `git`.
- Ein Coding-Agent im PATH: [goose](https://github.com/block/goose) (Standard) oder `opencode`.

### Installation

1. Laden Sie **eng-1.0.1-mac.zip** und `SHA256SUMS.txt` aus dem [neuesten Release](../../releases/latest) herunter.
2. Optional prüfen: `shasum -a 256 -c SHA256SUMS.txt` im Download-Ordner.
3. Zip-Datei doppelklicken und **eng.app** in den Ordner „Programme“ ziehen.
4. **Die App ist nicht mit einem kostenpflichtigen Apple-Entwicklerkonto signiert**, deshalb fragt macOS beim ersten Start nach:
   - macOS 14 und älter: Rechtsklick (oder Control-Klick) auf **eng.app** → **Öffnen** → **Öffnen**.
   - macOS 15 und neuer: einmal doppelklicken und die Warnung schließen, dann **Systemeinstellungen → Datenschutz & Sicherheit**, nach unten scrollen und bei „eng“ auf **Dennoch öffnen** klicken.
   - Alternative im Terminal: `xattr -dr com.apple.quarantine "/Applications/eng.app"`

   Das ist nur einmal nötig.
5. Konfigurationsdatei anlegen:
   ```
   mkdir -p ~/.helm
   cp "/Applications/eng.app/Contents/Resources/app/projects.example.json" ~/.helm/projects.json
   ```
   Tragen Sie in `~/.helm/projects.json` Ihre eigenen Repo-Pfade, `default_branch`, `verify_cmd` und `agent_cli` ein.
6. App starten und eine Aufgabe einstellen:
   ```
   python3 "/Applications/eng.app/Contents/Resources/app/eng_cli.py" add my-site "Footer-Link reparieren" "Der Footer-Link auf /contact führt ins Leere. Bitte reparieren."
   ```
   Die App nimmt sie innerhalb von fünf Sekunden auf. Prüfen Sie den Branch `eng/task-1` in Ihrem Repo und mergen Sie ihn, wenn Sie zufrieden sind.

### Sicherheitshinweise

- eng führt die Befehle aus Ihrem `verify_cmd` aus und startet Ihren Coding-Agenten in Ihrem Repo. Verwenden Sie nur Repos, denen Sie vertrauen, und Testbefehle, die Sie selbst geschrieben haben.
- Gearbeitet wird auf einem neuen Branch, committet wird nur lokal. Prüfen Sie die Änderungen vor dem Merge.

Lizenz: MIT.
