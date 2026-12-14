# Deploying PARITY v0.9

## Supported: one laptop, used locally

1. Install Python 3.9 or newer. No packages are needed.
2. Extract the whole ZIP into a new folder.
3. Close any older PARITY window.
4. Double-click `START_PARITY_OFFLINE.bat`, or `START_PARITY_AI.bat` and paste your Groq key at the hidden prompt.
5. The app opens at http://127.0.0.1:8765. It accepts requests from that laptop only.

### Before a demo or pilot
- [ ] `python -m unittest discover` passes on that laptop
- [ ] One full assessment completed offline
- [ ] With AI: `python coach.py` prints `OK` twice, then one Hindi explanation generated in the browser
- [ ] No API key saved in the folder
- [ ] Participants told it is voluntary, exploratory and not graded

## Not supported: public website

The server refuses non-local requests on purpose. Do not work around this with port forwarding or a tunnel. A public version would need at least:

- HTTPS and a production web server or hosting platform, with the Host and Origin checks redesigned for the domain
- Server-side key storage, per-user rate limits and spending limits
- Shared session storage if more than one process runs
- A privacy notice and consent process suited to students, including children
- Security and accessibility reviews
