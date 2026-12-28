# Dandan-Planet-V2

English | [简体中文](README.zh-CN.md)

The course project of Generative Software Requirements Engineering, 2026 fall.

## Overview

Dandan Planet is a WeChat mini program for early learning, designed for children aged 3 to 6. Children choose what to explore, and an egg-shaped helper gives spoken hints step by step when they get stuck. The front end is written in WXML, WXSS and JavaScript, and the back end uses Python, Flask and SQLite.

- **Math**: numbers, counting, comparing, and simple addition and subtraction, with difficulty that follows the child's answers.
- **Chinese**: pinyin, and Chinese characters with stroke-by-stroke writing practice.
- **English**: letters, and picture word cards grouped by topic.
- **Picture books**: bilingual books in Chinese and English that read aloud when tapped.
- **Drawing**: a free drawing board that guesses what the child drew from 100 categories, and a gallery called Art Planet that keeps past drawings.
- **Parent center**: daily and continuous time limits, blocked hours, activity records and PDF reports, behind a separate parent verification.

## Project structure

| Path | Purpose |
| --- | --- |
| `miniprogram/` | Mini program source, components, front-end assets and npm dependencies |
| `backend/` | Flask service, data, static assets and asset generation scripts |
| `tests/` | Python and JavaScript regression tests |
| `documents/` | Software Requirements Specification (SRS), in English and Chinese |

In WeChat DevTools, open the project root, which contains `project.config.json`. Its `miniprogramRoot` setting points to `miniprogram/`, and routes inside the mini program still start with `/pages/...`. To reinstall the front-end dependencies, run `npm --prefix miniprogram ci` in the project root, then choose "Tools → Build npm" in DevTools.

## Running the back end locally

Run in the project root:

```powershell
python -m pip install -r backend/requirements.txt
python backend/app.py
```

The back end listens on `http://0.0.0.0:8000` by default. Open `http://127.0.0.1:8000/health` on the same computer to check its status. The first start creates a SQLite database at `backend/data/se_project.db` and a test account whose phone number and password are both `13800000000`.

Use `DANDAN_PORT` to change the port and `DANDAN_DB_PATH` to change the location of the SQLite file. To connect to an existing database, set `DANDAN_DATABASE_URL`.

To debug on a real phone, set `globalData.apiBaseUrl` in `miniprogram/app.js` to a back-end address the phone can reach. Check this address again whenever you change networks.

If Windows Firewall blocks the phone, run `.\backend\enable-lan-debug-firewall.ps1` in PowerShell as administrator to open port 8000 on private networks.

The local verification code endpoint returns the code directly in its response, which makes it easy to test registration and login by code.

### Local assets

- Speech uses synthetic child voices from edge-tts: Yunxia for Chinese and Maisie for English. Audio for pinyin, math, Chinese characters, English word cards and common prompts ships with the mini program. Bilingual picture books load audio from `backend/static/child/read/world/`, and each page preloads both languages.
- Speech generated on demand is cached in `backend/audio/` by voice and text. If the child voice is unavailable, the app asks the user to try again and never falls back to Windows system voices. `DANDAN_DISABLE_EDGE_TTS=1` turns off online synthesis only. After the back end has initialized the database for the first time, run `python backend/precache_voices.py --dry-run` to check the cache, or run it without `--dry-run` to generate the missing audio.
- Newly uploaded original drawings are used only temporarily, for recognition. For non-empty drawings submitted after login, a thumbnail is stored in the database and can be viewed after parent verification. `backend/uploads/cards/` holds public, generic cartoon cards.
- Git ignores the local database, the graded picture books in `backend/data/private-fox/`, the speech cache and the upload folder. Back them up separately if you want to keep them when moving to another computer.

### Loading the learning data

When the database is empty, the local back end automatically imports the Chinese, math, English and picture book data included in the repository. You can also request this explicitly:

```powershell
$env:DANDAN_SEED_DATA = "1"
python backend/app.py
```

To skip the import, set `$env:DANDAN_SEED_DATA = "0"`.

For more on the requirements, see the SRS in the `documents` folder: [English](documents/%E8%9B%8B%E8%9B%8B%E6%98%9F%E7%90%83_SRS_EN.docx) or [Chinese](documents/%E8%9B%8B%E8%9B%8B%E6%98%9F%E7%90%83_SRS.docx).

## Learning time and activity records

Log in again after updating the front end and back end. The back end creates the `study_visits` and `study_events` tables at startup, so the database does not need to be rebuilt. The login endpoint issues a separate learning credential that is valid for up to 7 days. Deployments with several processes must share the same random value in the `DANDAN_STUDY_SECRET` environment variable. If it is not set, learning credentials must be obtained again after a restart, and accounts on remembered devices try to recover automatically. The parent credential is still verified separately.

- Only time spent with a practice page in the foreground counts. Menus, the parent center and time in the background do not. Time is synced every 15 seconds and reported again when the page is hidden or closed, and updates for the same visit are matched by its identifier. Offline records are resent the next time the same account enters. Learning pauses when the rules cannot be checked. Old logs are kept, but time missed in the past cannot be recovered.
- Daily limits reset at midnight Beijing time. Continuous time resets after 10 minutes away from practice. New accounts are blocked from 22:00 to 6:00 the next day by default, and parents can clear this. Blocked hours include the start time but not the end time, and may cross midnight. Save after clearing them. When a limit is reached, the app returns to the home page, and the parent center stays available.
- Tapping "read along" only means that playback was tapped. The parent center shows the 50 most recent activity records, and the PDF lists the 12 most recent text records. When the best similarity among the top three guesses is below 0.67, or the top two differ by less than 0.045, the app says it is unsure. The child always makes the final choice. These thresholds are initial estimates based on experience.
- Run the regression tests with `python -m pytest tests/test_study.py -q` and `node --test tests/study-tracker.test.js`.

## Independent exploration for children

After updating, restart Flask and recompile the mini program. `db.create_all` creates the new `child_devices` and `study_activity` tables. An existing account remembers the current device after its first login. The device key is stored locally, the server keeps only a digest of it, and it expires after 30 days without a recovery. Changing the password invalidates the recovery credentials of old devices. The parent center has an option to sign out of the device, and parent verification remains separate. Do not use the local test verification code service or the HTTP debugging address in production.

Suggested acceptance steps:

1. Log in, close the app and open it again. Enter the children's home page, tap the egg in the upper right corner to replay the hint, and enter a learning page. A guide plays automatically on the first visit to a page. This is remembered per device for each account.
2. Go to Math → Compare or Calculate. Answer wrong three times in a row to hear a strategy, then see a quantity hint, then see the correct option. After a correct answer, the child can choose to move on to another question. On practice pages, the helper gives a cue after 10 seconds without a touch, reads a hint after 20 seconds and explains further after 35 seconds. After 60 seconds the estimated interaction time pauses, but the screen time limit keeps counting down.
3. Go to Drawing → choose a picture → count → tap the picture to mark the quantity → return to the board. Some picture cards also lead to local Chinese character tracing. Tap undo right after clearing the board to restore it. The drawing is kept when the child jumps to counting or writing and comes back. Leaving the drawing module clears the board and undo history, so the next visit starts with a blank board. Picture books remember the last page read aloud, and English remembers the last word in each topic.
4. In the parent center, set the continuous limit to 1 minute and enter a practice page. Check the reminder at 30 seconds left, the exit at the limit, the exploration summary, and the block on re-entry. If enough time remains, there is also a reminder at 2 minutes left. When offline, the check can be retried, and the module can be entered again once the connection is back.

Run all tests with `python -m pytest tests -q` and `node --test tests/*.test.js`. Picture books and on-demand speech need the mini program to reach the Flask server.

## Guardian consent and password reset

- The children's information rules are shown before registration, and the form can be filled in only after a parent agrees. The text of the rules is in `backend/child_rules.py`, where `CONTACT` is the email address for complaints. Update `VERSION` whenever you change the text. Consent records are stored by version in the `guardian_consents` table.
- The server checks the verification code for password resets, and each code works only once.
- After 5 wrong attempts in a row at the password, the verification code or the parent verification, that item is locked for the account for 10 minutes. Attempts are recorded in the `failed_attempts` table. A successful password reset unlocks password login.
- The child's gender is optional and is saved as `unset` when left blank. The PDF report hides the middle four digits of the phone number.

## Daily exploration, Art Planet and math practice

- The home page offers three optional activities. Using Beijing time, the server looks at the past seven full calendar days and picks different modules: one used more, one used less and one at random. Ties are broken by account and date. No history is needed on first use. English topics and Chinese characters rotate by date. Tap the small speaker on a card to hear its description. Free exploration at the bottom of the page is always available.
- An activity lights up on the day the child submits a non-empty drawing, completes a math question, finishes writing a character, taps an English pronunciation or taps to read a page inside a picture book. Opening a page does not count as completion, and skipping does not take stars away. Speech tasks record a tap and do not assess pronunciation.
- Art Planet uses the child's learning credential to load thumbnails of that child's drawings, 12 per page. Drawings that were not confirmed are not named after the recognition guess. The child can view a drawing, count its items, listen again to a confirmed name, or draw again using an old drawing as a reference. Drawing again starts with a blank board and adds a new drawing without overwriting the original. Time with the gallery in the foreground also counts.
- For the apple exercise, go to Math → Move the Apples. Choose plus or minus, drag apples to the target area below or tap them, move the given number, then choose the answer. Subtraction can take away every apple. Counting from pictures progresses through 3, 4 and 5 items, and the other math exercises progress through ranges of 3, 5 and 10. Progress is stored separately for each device, account and exercise, and addition and subtraction with apples are tracked separately. After three questions in a row answered correctly on the first try without help, the next question moves up one level. After two wrong answers to the same question, the next question moves down one level. Questions where the child asked for help do not count as independent answers. Tapping "make it easier" switches to a smaller number range.
- This version reuses the learning event table, so no manual migration is needed. Update the front end and back end together, because an older service does not provide the new endpoints.

### English picture cards

[Twemoji 16.0.1](https://github.com/jdecked/twemoji/tree/16.0.1/assets/svg) © Twitter, Inc. and other contributors, used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). In `miniprogram/pages/English/cards/`, SVG files named with hexadecimal codes are the original, unmodified icons. The other SVG files are learning illustrations drawn for this project.
