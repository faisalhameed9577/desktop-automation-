# Jarvis Desktop Assistant

A Python assistant for Windows that takes voice or typed commands to open apps and websites, control the keyboard and mouse, click text on the screen (OCR), and manage system settings.

## Requirements

- Windows
- Python 3.8 or newer
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki), installed at `C:\Program Files\Tesseract-OCR\tesseract.exe`
- A microphone and internet connection for voice mode (speech is sent to Google's recognition service)

## Installation

```bash
pip install SpeechRecognition PyAudio pyttsx3 screen-brightness-control pyautogui numpy rapidfuzz pygetwindow pytesseract Pillow opencv-python keyboard schedule plyer
```

## Usage

```bash
python the_dest_top_automation_tep_3.py
```

Choose `V` for voice or `T` for typing.

In voice mode, say a wake word (**Jarvis**, **Nova** or **Atlas**), then your command. Say `sleep` or `go to sleep` to pause listening. It also goes back to sleep after about 60 seconds of silence.

## Commands

| Category | Examples |
|---|---|
| Apps | `open calculator`, `open notepad`, `open paint`, `open cmd`, `open chrome`, `open vscode`, `open word` |
| Folders | `open downloads`, `open documents`, `open c drive` |
| Websites | `open youtube`, `open github`, `open example.com` |
| Search | `search python tutorials`, `play lofi music` (opens YouTube results) |
| Screen clicking | `click download`, `click second images` |
| Screen reading | `read screen`, `what is on screen`, `analyze screen` |
| Keyboard | `type hello`, `press enter`, `press down 3`, `copy`, `paste`, `undo`, `save` |
| Browser and windows | `new tab`, `close tab`, `refresh`, `maximize`, `show desktop`, `task manager` |
| Mouse | `mouse position`, `move mouse to 500 300`, `double click`, `right click`, `scroll down` |
| System | `brightness 60`, `brightness up`, `screenshot`, `wifi name`, `wifi on`, `wifi off` |
| Files | `create folder demo`, `delete folder demo`, `empty recycle bin` |
| Power | `shutdown`, `restart`, `lock`, `sign out` |
| Follow-ups | `again`, `close it` |
| Other | `time`, `date`, `help`, `exit` |

Screenshots are saved to `Pictures\Screenshots`.

## Warnings

- Shutdown, restart, sign out and recycle bin commands run **immediately, without confirmation**.
- **Danger:** `delete folder` permanently deletes from your user folder. Said with no folder name, it tries to delete your **entire user folder**. Do not run it until this is fixed.
- `wifi on` and `wifi off` usually need Administrator rights.

## Known Issues

- `show wifi password` does not work because of an indentation error in `show_wifi_password`.
- `type my name`, `type my phone` and `type today's date` type those words literally. `type my email` types a placeholder.
- `youtube search ...` searches Google instead of YouTube.
- `click at X Y` first looks for that text on screen before clicking the coordinates.
