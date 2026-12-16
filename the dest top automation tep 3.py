import os
import webbrowser
import speech_recognition as sr
import pyttsx3
import screen_brightness_control as sbc
import pyautogui
import numpy as np
from rapidfuzz import fuzz
import re
import pygetwindow as gw
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Tuple
import pytesseract
from PIL import Image
import cv2
import keyboard
import shutil
import zipfile
import subprocess
import json
import threading
import time
import schedule
from datetime import datetime, timedelta
from plyer import notification
@dataclass
class ScreenElement:
    element_type: str
    text: str = ""
    bbox: Tuple[int, int, int, int] = (0, 0, 0, 0)
    confidence: float = 0.0
    center: Tuple[int, int] = (0, 0)
    source: str = "unknown"

    def __post_init__(self):
        x, y, w, h = self.bbox
        self.center = (x + w // 2, y + h // 2)


@dataclass
class ScreenContext:
    active_window: str = ""
    application: str = ""
    elements: List[ScreenElement] = field(default_factory=list)
    last_action: str = ""
    last_target: Optional[ScreenElement] = None

# =====================================================
#               JARVIS DESKTOP ASSISTANT
# =====================================================

class Jarvis:

    def __init__(self):

        self.engine = pyttsx3.init()

        voices = self.engine.getProperty("voices")

        if len(voices) > 1:
            self.engine.setProperty("voice", voices[1].id)

        self.engine.setProperty("rate", 175)

        self.recognizer = sr.Recognizer()
        self.recognizer.pause_threshold = 0.8
        self.recognizer.dynamic_energy_threshold = True
        # =====================================================
# MODULE 10 - AI BRAIN
# =====================================================

        

        

        self.running = True
        self.sleeping = True
        self.input_mode = None
        self.conversation_timeout = 60

        self.context = {

          "last_command": None,
          "last_action": None,
          "last_opened": None,
          "last_search": None

}
        self.screen_context = ScreenContext()

        self.screen_elements = []

        self.last_screen_image = None

        self.screen_analysis_enabled = True

        self.target_confidence_threshold = 0.70
        self.wake_words = [

          "jarvis",
          "nova",
          "atlas"

         ]

        


        self.websites = {

            "google": "https://www.google.com",
            "youtube": "https://www.youtube.com",
            "gmail": "https://mail.google.com",
            "github": "https://github.com",
            "facebook": "https://facebook.com",
            "instagram": "https://instagram.com",
            "linkedin": "https://linkedin.com",
            "whatsapp": "https://web.whatsapp.com",
            "chatgpt": "https://chat.openai.com",
            "reddit": "https://www.reddit.com",
            "stackoverflow": "https://stackoverflow.com",
            "amazon": "https://www.amazon.com",
            "wikipedia": "https://www.wikipedia.org"


        }

    # =================================================
    #the osr portion
    #==================================================
    # ============================================================
# ADVANCED SCREEN ELEMENT SELECTION
# OCR + FUZZY MATCHING + MOUSE + ENTER
# ============================================================

    def normalize_screen_text(self, text):
     """Normalize OCR text and user command text."""

     if not text:
        return ""

     text = text.lower()

    # Common OCR problems
     text = text.replace("|", "i")

    # Remove special characters
     text = re.sub(r"[^a-z0-9\s]", " ", text)

    # Remove extra spaces
     text = re.sub(r"\s+", " ", text)

     return text.strip()


    def find_best_screen_targets(self, target_text, min_score=60):
     """
     Find visible screen elements matching target_text.

     Uses:
     - Exact matching
     - Contains matching
     - Partial fuzzy matching
     - Token matching
     - OCR confidence
     """

     print(
        f"\nSearching screen for: '{target_text}'"
    )

    # Refresh OCR
     elements = self.analyze_screen()

     target_text = self.normalize_screen_text(
        target_text
    )

     if not target_text:
        return []

     results = []

     for element in elements:

        # Safety check
        if not isinstance(element, ScreenElement):
            continue

        screen_text = self.normalize_screen_text(
            element.text
        )

        if not screen_text:
            continue

        # -----------------------------------------
        # Exact match
        # -----------------------------------------

        if target_text == screen_text:

            text_score = 100.0

        else:

            ratio_score = fuzz.ratio(
                target_text,
                screen_text
            )

            partial_score = fuzz.partial_ratio(
                target_text,
                screen_text
            )

            token_score = fuzz.token_set_ratio(
                target_text,
                screen_text
            )

            text_score = max(
                ratio_score,
                partial_score,
                token_score
            )

        # -----------------------------------------
        # Target contained inside detected text
        # -----------------------------------------

        if target_text in screen_text:

            text_score = max(
                text_score,
                95.0
            )

        # -----------------------------------------
        # Confidence
        # -----------------------------------------

        ocr_score = element.confidence * 100

        # -----------------------------------------
        # Combined score
        # -----------------------------------------

        final_score = (
            text_score * 0.85
            +
            ocr_score * 0.15
        )

        if final_score >= min_score:

            results.append(
                {
                    "element": element,
                    "score": final_score,
                    "text_score": text_score
                }
            )

    # Highest score first
     results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

     print("\nMATCHES:")

     for i, result in enumerate(results, start=1):

        element = result["element"]

        print(
            f"{i}. "
            f"{element.text} | "
            f"score={result['score']:.2f} | "
            f"confidence={element.confidence:.2f} | "
            f"position={element.center}"
        )

     return results


    def click_screen_button(self, target_text, index=1):
     """
     Find visible text on screen and click its center.

     Examples:
        click download
        click images
        click subscribe
        click second download
     """

     print("\n================================")
     print("SCREEN CLICK")
     print("================================")
     print("Requested:", target_text)
     print("Index:", index)

     matches = self.find_best_screen_targets(
        target_text,
        min_score=60
    )

     if not matches:

        self.speak(
            f"I couldn't find {target_text} on the screen."
        )

        return False

    # Validate index
     if index < 1 or index > len(matches):

        self.speak(
            f"I found {len(matches)} matching elements."
        )

        return False

    # Select match
     selected = matches[index - 1]

     element = selected["element"]
     score = selected["score"]

     print("\nSelected element:")
     print("Text:", element.text)
     print("Score:", round(score, 2))
     print("OCR confidence:", round(element.confidence, 2))
     print("Bounding box:", element.bbox)
     print("Center:", element.center)

    # -----------------------------------------
    # Safety check
    # -----------------------------------------

     if element.confidence < 0.30:

        self.speak(
            f"I found {target_text}, but the text is unclear."
        )

        return False

    # -----------------------------------------
    # Mouse coordinates
    # -----------------------------------------

     x, y = element.center

    # -----------------------------------------
    # Move mouse
    # -----------------------------------------

     pyautogui.moveTo(
        x,
        y,
        duration=0.4
    )

     time.sleep(0.3)

    # -----------------------------------------
    # Click
    # -----------------------------------------

     pyautogui.click(
        x,
        y
    )

    # -----------------------------------------
    # Save context
    # -----------------------------------------

     self.screen_context.last_target = element

     self.screen_context.last_action = (
        f"clicked {element.text}"
    )

     self.context["last_action"] = "click"

     self.context["last_target"] = element.text

     print(
        f"Clicked '{element.text}' "
        f"at ({x}, {y})"
    )

     self.speak(
        f"Clicked {element.text}"
    )

    # Refresh after click
     time.sleep(0.7)

     self.analyze_screen()

     return True


    def handle_button_click_command(self, command):
     """
     Handle commands such as:

        click download
        click images
        click subscribe
        click second download
        click first image
        press button download
     """

     command = command.lower().strip()

    # -----------------------------------------
    # Supported command prefixes
    # -----------------------------------------

     prefixes = [
        "click on ",
        "click ",
        "press button ",
        "press the button ",
        "select button ",
        "select the button "
    ]

     target = None

     for prefix in prefixes:

        if command.startswith(prefix):

            target = command[
                len(prefix):
            ].strip()

            break

     if not target:
        return False

    # -----------------------------------------
    # Get index
    # -----------------------------------------

     index = self.extract_index(target)

    # -----------------------------------------
    # Remove ordinal
    # -----------------------------------------

     target = self.remove_ordinal_words(
        target
    )

    # -----------------------------------------
    # Remove word "button"
    # -----------------------------------------

     target = re.sub(
        r"\bbutton\b",
        "",
        target
     ).strip()

     if not target:
        return False

     print(
        f"\nCLICK COMMAND:"
        f"\nTarget = {target}"
        f"\nIndex = {index}"
    )

     return self.click_screen_button(
        target,
        index
    )
# ============================================================
# SELECT SCREEN ELEMENT
# ============================================================

    def select_screen_element(self, target_text, index=1):
     """
     Find a visible element and move the mouse to it.

     Example:
        select subscribe
        select images
        select download
        select second download
     """

     matches = self.find_best_screen_targets(
        target_text
     )

     if not matches:

        self.speak(
            f"I couldn't find {target_text} on the screen."
        )

        return False

    # ----------------------------------------
    # Validate index
    # ----------------------------------------

     if index < 1 or index > len(matches):

        self.speak(
            f"I found {len(matches)} matching elements."
        )

        return False

     selected = matches[index - 1]

     element = selected["element"]
     score = selected["score"]

    # ----------------------------------------
    # Safety check
    # ----------------------------------------

     if element.confidence < 0.35:

        self.speak(
            f"I found {target_text}, but the screen text is unclear."
        )

        return False

    # ----------------------------------------
    # Coordinates
    # ----------------------------------------

     x, y = element.center

     print("\n================================")
     print("SCREEN TARGET SELECTED")
     print("================================")
     print("Requested :", target_text)
     print("Detected  :", element.text)
     print("Score     :", round(score, 2))
     print("Confidence:", round(element.confidence, 2))
     print("Position  :", x, y)
     print("================================")

    # ----------------------------------------
    # Move mouse
    # ----------------------------------------

     pyautogui.moveTo(
        x,
        y,
        duration=0.5
    )

     time.sleep(0.3)

    # Save context
     self.screen_context.last_target = element
     self.screen_context.last_action = (
        f"selected {element.text}"
    )

     self.context["last_action"] = "select"
     self.context["last_target"] = element.text

     self.speak(
        f"Selected {element.text}"
    )

     return True


# ============================================================
# SELECT + ENTER
# ============================================================

    def select_and_press_enter(
     self,
     target_text,
     index=1
):
     """
     Find an element, move to it, click it,
     then press Enter.

     Example:
        select images and press enter
        select subscribe and press enter
        open download
     """

     success = self.select_screen_element(
        target_text,
        index
    )

     if not success:
        return False

    # Get selected element
     element = self.screen_context.last_target

     if element is None:
        return False

     x, y = element.center

    # ----------------------------------------
    # Click selected element
    # ----------------------------------------

     pyautogui.click(
        x,
        y
    )

     time.sleep(0.3)

    # ----------------------------------------
    # Press Enter
    # ----------------------------------------

     pyautogui.press(
        "enter"
    )

     self.screen_context.last_action = (
        f"activated {element.text}"
    )

     self.context["last_action"] = (
        "select_and_enter"
    )

     self.speak(
        f"Activated {element.text}"
    )

    # ----------------------------------------
    # Refresh screen after navigation
    # ----------------------------------------

     time.sleep(1)

     self.analyze_screen()

     return True


# ============================================================
# SMART SCREEN SELECTION COMMAND PARSER
# ============================================================

    def handle_screen_selection_command(
     self,
     command
):
     """
     Understand commands such as:

        select subscribe
        select images
        select download

        select first result
        select second download

        select images and press enter
        select subscribe and press enter

        activate subscribe
        activate download
     """

     command = command.lower().strip()

    # ========================================================
    # SELECT + ENTER
    # ========================================================

     activate_phrases = [
        "select and press enter ",
        "select and open ",
        "select and activate ",
        "select and enter ",
        "activate ",
    ]

     for phrase in activate_phrases:

        if command.startswith(phrase):

            target = command[
                len(phrase):
            ].strip()

            if not target:
                return False

            index = self.extract_index(
                target
            )

            target = self.remove_ordinal_words(
                target
            )

            return self.select_and_press_enter(
                target,
                index
            )

    # ========================================================
    # "SELECT X AND PRESS ENTER"
    # ========================================================

     if " and press enter" in command:

        target = command.replace(
            " and press enter",
            "",
            1
        ).strip()

        if target.startswith("select "):

            target = target[
                len("select "):
            ].strip()

            index = self.extract_index(
                target
            )

            target = self.remove_ordinal_words(
                target
            )

            return self.select_and_press_enter(
                target,
                index
            )

    # ========================================================
    # SELECT ONLY
    # ========================================================

     select_phrases = [
        "select ",
        "choose ",
        "focus ",
        "highlight "
    ]

     for phrase in select_phrases:

        if command.startswith(phrase):

            target = command[
                len(phrase):
            ].strip()

            if not target:
                return False

            index = self.extract_index(
                target
            )

            target = self.remove_ordinal_words(
                target
            )

            return self.select_screen_element(
                target,
                index
            )

     return False


# ============================================================
# REMOVE ORDINAL WORDS
# ============================================================

    def remove_ordinal_words(self, text):

     ordinal_words = {
        "first",
        "second",
        "third",
        "fourth",
        "fifth",
        "sixth",
        "seventh",
        "eighth",
        "ninth",
        "tenth",
        "1st",
        "2nd",
        "3rd",
        "4th",
        "5th",
        "6th",
        "7th",
        "8th",
        "9th",
        "10th"
    }

     words = text.split()

     words = [
        word
        for word in words
        if word not in ordinal_words
    ]

     return " ".join(words).strip()


# ============================================================
# PRESS ENTER ON LAST SELECTED ELEMENT
# ============================================================

    def activate_selected_element(self):

     element = self.screen_context.last_target

     if element is None:

        self.speak(
            "No screen element is currently selected."
        )

        return False

     x, y = element.center

     pyautogui.moveTo(
        x,
        y,
        duration=0.3
    )

     pyautogui.click()

     time.sleep(0.2)

     pyautogui.press(
        "enter"
    )

     self.speak(
        f"Activated {element.text}"
    )

     self.screen_context.last_action = (
        f"activated {element.text}"
    )

     return True

    def speak(self, text):

         print("Jarvis :", text)

         self.engine.say(text)

         self.engine.runAndWait()

    # =================================================

    def listen(self):

        with sr.Microphone() as source:

          print("\nListening...")

          self.recognizer.adjust_for_ambient_noise(source, duration=1)

          audio = self.recognizer.listen(source)

        try:

            command = self.recognizer.recognize_google(audio)

            print("You :", command)

            return command.lower()
        

        except sr.UnknownValueError:

           return None

        except sr.RequestError as e:

           print("Speech Recognition Error:", e)

           return None
    def wait_for_wake_word(self):

      while self.running:

         command = self.listen()

         if not command:
            continue

         command = command.lower().strip()

         for wake in self.wake_words:

            if wake in command:

                self.sleeping = False

                self.speak("Yes?")

                return
    def conversation_mode(self):

      last_command = time.time()

      while self.running:

        if time.time() - last_command > self.conversation_timeout:

            self.sleeping = True

            self.speak("Going back to sleep.")

            return

        command = self.listen()

        if not command:
            continue

        last_command = time.time()

        if command in [

            "sleep",
            "go to sleep",
            "stop listening",
            "goodbye"

        ]:

            self.sleeping = True

            self.speak("Sleeping.")

            return

        self.execute(command)


    def get_active_window_info(self):
     """Return information about the currently active window."""

     try:
        window = gw.getActiveWindow()

        if window is None:
            return {
                "title": "",
                "application": "unknown"
            }

        title = window.title or ""

        return {
            "title": title,
            "application": self.detect_application_from_title(title)
        }

     except Exception as e:
        print(f"Active window detection error: {e}")

        return {
            "title": "",
            "application": "unknown"
        }
        
    # =================================================

    def get_command(self):

     if self.input_mode == "v":

        while self.running:

            if self.sleeping:

                print("Sleeping... Waiting for wake word...")
                self.wait_for_wake_word()

            self.conversation_mode()

        return None

     else:

        return input("\nEnter Command : ").lower()
    def detect_application_from_title(self, title):
     title_lower = title.lower()

     application_map = {
        "chrome": "Google Chrome",
        "edge": "Microsoft Edge",
        "firefox": "Firefox",
        "visual studio code": "VS Code",
        "notepad": "Notepad",
        "word": "Microsoft Word",
        "excel": "Microsoft Excel",
        "powerpoint": "Microsoft PowerPoint",
        "file explorer": "File Explorer",
    }

     for keyword, application in application_map.items():
        if keyword in title_lower:
            return application

     return "unknown"
    # =================================================

    def open_calculator(self):

        os.system("start calc")

        self.speak("Opening Calculator")

    def open_notepad(self):

        os.system("start notepad")

        self.speak("Opening Notepad")

    def open_paint(self):

        os.system("start mspaint")

        self.speak("Opening Paint")

    def open_cmd(self):

        os.system("start cmd")

        self.speak("Opening Command Prompt")

    def open_explorer(self):

        os.system("start explorer")

        self.speak("Opening File Explorer")

    def open_chrome(self):

        paths = [

            r"C:\Program Files\Google\Chrome\Application\chrome.exe",

            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"

        ]

        for path in paths:

            if os.path.exists(path):

                subprocess.Popen(path)

                self.speak("Opening Chrome")

                return

        self.speak("Chrome not found.")
    # =====================================================
# OPEN APPLICATIONS
# =====================================================

    def open_application(self, app):

       app = app.lower().strip()

       apps = {

            "vscode": "code",
            "visual studio code": "code",

            "word": "winword",
            "excel": "excel",
            "powerpoint": "powerpnt",

            "whatsapp": "WhatsApp",
            "telegram": "Telegram",
            "spotify": "Spotify",
            "discord": "Discord",

            "edge": "msedge",
            "firefox": "firefox"

    }

       if app in apps:

          try:

              subprocess.Popen(apps[app], shell=True)

              self.speak(f"Opening {app}")

          except:

              self.speak(f"{app} is not installed.")

       else:

          self.speak("Application not recognized.")
    # =====================================================
# OPEN WINDOWS FOLDERS & DRIVES
# =====================================================

    def open_folder(self, folder):

       folder = folder.lower().strip()

       folders = {
             "desktop": os.path.join(os.path.expanduser("~"), "Desktop"),
             "downloads": os.path.join(os.path.expanduser("~"), "Downloads"),
             "documents": os.path.join(os.path.expanduser("~"), "Documents"),
             "pictures": os.path.join(os.path.expanduser("~"), "Pictures"),
             "videos": os.path.join(os.path.expanduser("~"), "Videos"),
             "music": os.path.join(os.path.expanduser("~"), "Music"),
             "c drive": "C:\\",
             "d drive": "D:\\"
     }

       if folder in folders:

          path = folders[folder]

          if os.path.exists(path):

             os.startfile(path)
             self.speak(f"Opening {folder}")

          else:

             self.speak(f"{folder} not found.")

       else:

          self.speak("Folder not recognized.")
    # =====================================================
# CREATE FOLDER
# =====================================================

    def create_folder(self, folder_name):

        path = os.path.join(os.path.expanduser("~"), folder_name)

        try:
           os.makedirs(path, exist_ok=True)
           self.speak(f"Folder {folder_name} created.")

        except Exception as e:
           print(e)
           self.speak("Unable to create folder.")
    # =====================================================
# DELETE FOLDER
# =====================================================

    def delete_folder(self, folder_name):

        path = os.path.join(os.path.expanduser("~"), folder_name)

        try:
          shutil.rmtree(path)
          self.speak(f"{folder_name} deleted.")

        except Exception as e:
          print(e)
          self.speak("Folder not found.")
    # =====================================================
# RENAME FILE
# =====================================================

    def rename_file(self, old_path, new_path):

       try:
          os.rename(old_path, new_path)
          self.speak("File renamed.")

       except Exception as e:
          print(e)
          self.speak("Unable to rename file.")
    # =====================================================
# COPY FILE
# =====================================================

    def copy_file(self, source, destination):

       try:
          shutil.copy2(source, destination)
          self.speak("File copied.")

       except Exception as e:
          print(e)
          self.speak("Unable to copy file.")
    # =====================================================
# MOVE FILE
# =====================================================

    def move_file(self, source, destination):

       try:
          shutil.move(source, destination)
          self.speak("File moved.")

       except Exception as e:
          print(e)
          self.speak("Unable to move file.")
    # =====================================================
# COMPRESS FOLDER
# =====================================================

    def compress_folder(self, folder):

      try:
        shutil.make_archive(folder, "zip", folder)
        self.speak("Folder compressed.")

      except Exception as e:
        print(e)
        self.speak("Unable to compress folder.")
    # =====================================================
# EXTRACT ZIP
# =====================================================

    def extract_zip(self, zip_path, destination):

      try:

        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            zip_ref.extractall(destination)

        self.speak("Zip extracted.")

      except Exception as e:
        print(e)
        self.speak("Unable to extract zip.")
    # =================================================

    def open_website(self, name):

        name = name.lower().strip()

        if name in self.websites:

           webbrowser.open(self.websites[name])
           self.speak(f"Opening {name}")

        elif "." in name:

           webbrowser.open("https://" + name)
           self.speak(f"Opening {name}")

        else:

           self.search_google(name)
        # =====================================================
# SYSTEM POWER COMMANDS
# =====================================================

    def shutdown_computer(self):

        self.speak("Shutting down the computer.")
        os.system("shutdown /s /t 0")


    def restart_computer(self):

        self.speak("Restarting the computer.")
        os.system("shutdown /r /t 0")


    def lock_computer(self):

        self.speak("Locking the computer.")
        os.system("rundll32.exe user32.dll,LockWorkStation")


    def sign_out(self):

       self.speak("Signing out.")
       os.system("shutdown /l")


    def sleep_computer(self):

       self.speak("Putting the computer to sleep.")
       os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0") 
      
    
    # =====================================================
# KEYBOARD SHORTCUTS
# =====================================================

    def copy(self):

       pyautogui.hotkey("ctrl", "c")
       self.speak("Copied")


    def paste(self):

      pyautogui.hotkey("ctrl", "v")
      self.speak("Pasted")


    def cut(self):

      pyautogui.hotkey("ctrl", "x")
      self.speak("Cut")


    def select_all(self):

      pyautogui.hotkey("ctrl", "a")
      self.speak("Selected all")
    def move_mouse(self, x, y):

      pyautogui.moveTo(x, y, duration=0.5)


    def click_at(self, x, y):

      pyautogui.click(x, y)


    def drag_to(self, x, y):

      pyautogui.dragTo(x, y, duration=1)


# =====================================================
# BRIGHTNESS CONTROL
# =====================================================

    def set_brightness(self, value):

        try:
            sbc.set_brightness(value)
            self.speak(f"Brightness set to {value} percent")
        except:
           self.speak("Unable to change brightness.")


    def increase_brightness(self):

        try:
            current = sbc.get_brightness(display=0)[0]
            new = min(current + 10, 100)
            sbc.set_brightness(new)
            self.speak(f"Brightness {new} percent")
        except:
            self.speak("Unable to increase brightness.")


    def decrease_brightness(self):

        try:
            current = sbc.get_brightness(display=0)[0]
            new = max(current - 10, 0)
            sbc.set_brightness(new)
            self.speak(f"Brightness {new} percent")
        except:
           self.speak("Unable to decrease brightness.")

    # =====================================================
# SCREENSHOT
# =====================================================

    def take_screenshot(self):

        folder = os.path.join(os.path.expanduser("~"), "Pictures", "Screenshots")

        if not os.path.exists(folder):
           os.makedirs(folder)

        filename = datetime.now().strftime("Screenshot_%Y%m%d_%H%M%S.png")

        filepath = os.path.join(folder, filename)

        screenshot = pyautogui.screenshot()

        screenshot.save(filepath)

        self.speak("Screenshot saved successfully.")
        print("Saved to:", filepath)
    # =====================================================
# OCR COMPUTER VISION MODULE
# =====================================================


    def read_screen_text(self):

      try:

        pytesseract.pytesseract.tesseract_cmd = (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        )


        screenshot = pyautogui.screenshot()


        text = pytesseract.image_to_string(
            screenshot
        )


        if text.strip():

            print("\nSCREEN TEXT:")
            print(text)

            self.speak(
                "I found text on the screen."
            )

        else:

            self.speak(
                "No readable text found."
            )


      except Exception as e:

        print(e)

        self.speak(
        "Unable to read screen."
        )
    def detect_text_elements(self, image=None):
     """
     Detect visible text on the screen using Tesseract OCR.

     Returns:
        List[ScreenElement]
     """

     try:
        # If no image was supplied, capture the screen
        if image is None:
            image = pyautogui.screenshot()

        # Set Tesseract path
        pytesseract.pytesseract.tesseract_cmd = (
            r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        )

        # Convert PIL image to OpenCV format
        if isinstance(image, Image.Image):
            print("DEBUG: np =", np)
            print("DEBUG: numpy version =", np.__version__)
            image = np.array(image)

        # OCR
        data = pytesseract.image_to_data(
            image,
            output_type=pytesseract.Output.DICT,
            config="--psm 6"
        )

        text_elements = []

        for i in range(len(data["text"])):

            text = data["text"][i].strip()

            if not text:
                continue

            # Tesseract confidence is 0-100
            try:
                raw_confidence = float(data["conf"][i])
            except (ValueError, TypeError):
                raw_confidence = 0

            if raw_confidence < 40:
                continue

            # Convert confidence to 0-1
            confidence = raw_confidence / 100.0

            x = int(data["left"][i])
            y = int(data["top"][i])
            w = int(data["width"][i])
            h = int(data["height"][i])

            # Create ScreenElement object
            element = ScreenElement(
                element_type="text",
                text=text,
                bbox=(x, y, w, h),
                confidence=confidence,
                source="ocr"
            )

            text_elements.append(element)

        print(f"OCR detected {len(text_elements)} text elements.")

        for element in text_elements:
            print(
                f"  '{element.text}' "
                f"confidence={element.confidence:.2f} "
                f"center={element.center}"
            )

        return text_elements

     except Exception as e:

        print("OCR detection error:", e)

        return []

# =====================================================


    def extract_text_image(self, image_path):

      try:

        pytesseract.pytesseract.tesseract_cmd = (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        )


        image = Image.open(image_path)


        text = pytesseract.image_to_string(
            image
        )


        print(text)


        self.speak(
        "Text extraction completed."
        )


      except Exception as e:

        print(e)

        self.speak(
        "Unable to extract text."
        )
    # =====================================================
# MODULE 6 - SCREEN INTELLIGENCE
# =====================================================

    def get_screen_size(self):

        width, height = pyautogui.size()

        print(
            f"Screen Size: {width} x {height}"
        )

        self.speak(
            f"Your screen resolution is {width} by {height}"
        )


    # -------------------------------------------------

    def analyze_screen(self):
     """
     Capture the current screen and detect all visible text.
     """

     try:

        print("\n==============================")
        print("ANALYZING SCREEN")
        print("==============================")

        # Get active window
        active = self.get_active_window_info()

        # Capture screen
        screenshot = pyautogui.screenshot()

        # Save last screenshot
        self.last_screen_image = screenshot

        # Run OCR
        elements = self.detect_text_elements(screenshot)

        # Save screen context
        self.screen_context.active_window = active["title"]
        self.screen_context.application = active["application"]
        self.screen_context.elements = elements

        # Save elements
        self.screen_elements = elements

        print(
            f"Active window: {active['title']}"
        )

        print(
            f"Application: {active['application']}"
        )

        print(
            f"Detected elements: {len(elements)}"
        )

        print("==============================\n")

        return elements

     except Exception as e:

        print(
            f"Screen analysis error: {e}"
        )

        return []



     
    def find_screen_target(
        self,
        target_text,
        index=1
):
     """
     Find the best matching visible screen element.

     Supports:
        - Exact text
        - Partial text
        - OCR errors
        - Fuzzy matching
        - Multiple matching elements
        - First/second/third target selection
     """

     matches = self.find_best_screen_targets(
        target_text
    )

     if not matches:
        return None

    # Check requested index
     if index < 1 or index > len(matches):
        return None

    # Return the selected ScreenElement
     return matches[index - 1]["element"]
    # click screen target
    def click_screen_target(
     self,
     target_text,
     index=1
):
     """Find and click a visible screen target."""

     target = self.find_screen_target(
        target_text,
        index
    )

     if target is None:
        self.speak(
            f"I couldn't find {target_text} on the screen."
        )
        return False

     if target.confidence < self.target_confidence_threshold:
        self.speak(
            f"I'm not confident enough to click {target_text}."
        )
        return False

     x, y = target.center

     pyautogui.click(x, y)
    
     self.screen_context.last_target = target
     self.screen_context.last_action = f"clicked {target_text}"
    
     self.refresh_screen_context()
    
       
     return True
    # parser
    def handle_screen_scroll_command(self, command):

     command_lower = command.lower()

     if "scroll" not in command_lower:
        return False

     amount = 1

     number_map = {
        "once": 1,
        "twice": 2,
        "three times": 3,
        "four times": 4,
        "five times": 5,
    }

     for phrase, value in number_map.items():
        if phrase in command_lower:
            amount = value
            break

     if "up" in command_lower:
        direction = 1
     elif "down" in command_lower:
        direction = -1
     else:
        return False

     for _ in range(amount):
        pyautogui.scroll(
            direction * 5
        )

     self.refresh_screen_context()

     return True
    
    def extract_index(self, command):

     index_words = {

        "first": 1,
        "1st": 1,

        "second": 2,
        "2nd": 2,

        "third": 3,
        "3rd": 3,

        "fourth": 4,
        "4th": 4,

        "fifth": 5,
        "5th": 5,

        "sixth": 6,
        "6th": 6,

        "seventh": 7,
        "7th": 7,

        "eighth": 8,
        "8th": 8,

        "ninth": 9,
        "9th": 9,

        "tenth": 10,
        "10th": 10
    }

     command_lower = command.lower()

     for word, index in index_words.items():

        if re.search(
            rf"\b{re.escape(word)}\b",
            command_lower
        ):

            return index

     return 1
    
    def handle_screen_click_command(self, command):
     command_lower = command.lower().strip()

     click_phrases = [
        "click ",
        "click on ",
        "select ",
        "open the ",
    ]

     target_text = None

     for phrase in click_phrases:

        if command_lower.startswith(phrase):

            target_text = command_lower[
                len(phrase):
            ].strip()

            break

     if not target_text:
        return False

     index = self.extract_index(command_lower)

    # Remove ordinal words from target
     ordinal_words = [
        "first",
        "second",
        "third",
        "fourth",
        "fifth",
        "1st",
        "2nd",
        "3rd",
        "4th",
        "5th",
    ]

     for word in ordinal_words:
        target_text = target_text.replace(
            word,
            ""
        ).strip()

     return self.click_screen_target(
        target_text,
        index
    )
    #refresh screen
    def refresh_screen_context(self, delay=0.5):
     """Refresh screen understanding after an action."""

     time.sleep(delay)

     self.analyze_screen()

     return self.screen_elements

    # -------------------------------------------------

    def read_screen(self):

        try:

            screenshot = pyautogui.screenshot()


            text = pytesseract.image_to_string(
                screenshot
            )


            if text.strip():

                print("\nScreen Text:")
                print(text)


                self.speak(
                    "I found text on the screen."
                )

            else:

                self.speak(
                    "No text detected."
                )


        except Exception as e:

            print(e)

            self.speak(
                "Screen reading failed."
            )


    # -------------------------------------------------

    def find_color(self, color):

        try:

            screenshot = pyautogui.screenshot()

            image = cv2.cvtColor(
                __import__("numpy").array(screenshot),
                cv2.COLOR_RGB2BGR
            )


            print(
                "Screen scanned for:",
                color
            )


            self.speak(
                f"Searching screen for {color}"
            )


        except Exception as e:

            print(e)

            self.speak(
                "Unable to detect color."
            )


    # -------------------------------------------------

    def locate_image(self, image_path):

        try:

            location = pyautogui.locateOnScreen(
                image_path,
                confidence=0.8
            )


            if location:

                x, y = pyautogui.center(location)


                self.speak(
                    f"Image found at {x} {y}"
                )

                print(
                    "Found:",
                    x,
                    y
                )

            else:

                self.speak(
                    "Image not found."
                )


        except Exception as e:

            print(e)

            self.speak(
                "Image search failed."
            )
    # =====================================================
# KEYBOARD AUTOMATION
# =====================================================

    def type_text(self, text):

     pyautogui.write(text, interval=0.05)
     self.speak("Typing completed.")


    def press_enter(self):

     pyautogui.press("enter")
     self.speak("Enter pressed.")


    def press_windows(self):

     pyautogui.press("win")
     self.speak("Windows key pressed.")


    def press_ctrl_s(self):

     pyautogui.hotkey("ctrl", "s")
     self.speak("Saved.")


    def press_alt_tab(self):

     pyautogui.hotkey("alt", "tab")
     self.speak("Switched window.")
    # =====================================================
# SMART KEYBOARD AUTOMATION
# =====================================================

    def press_key(self, key, times=1):

        try:

            for _ in range(times):

                pyautogui.press(key)

            self.speak(f"Pressed {key} {times} time(s).")

        except Exception as e:

            print(e)

            self.speak("Unable to press key.")


# -----------------------------------------------------

    def hotkey(self, *keys):

        try:

            pyautogui.hotkey(*keys)

            self.speak("Done.")

        except Exception as e:

            print(e)

            self.speak("Unable to perform shortcut.")


# -----------------------------------------------------

    def delete_last_word(self):

        pyautogui.hotkey("ctrl", "backspace")

        self.speak("Deleted last word.")


# -----------------------------------------------------

    def delete_last_character(self):

        pyautogui.press("backspace")

        self.speak("Deleted last character.")


# -----------------------------------------------------

    def undo(self):

        pyautogui.hotkey("ctrl", "z")

        self.speak("Undo completed.")


# -----------------------------------------------------

    def redo(self):

        pyautogui.hotkey("ctrl", "y")

        self.speak("Redo completed.")


# -----------------------------------------------------

    def duplicate_line(self):

        pyautogui.hotkey("shift", "alt", "down")

        self.speak("Line duplicated.")


# -----------------------------------------------------

    def select_current_line(self):

        pyautogui.press("home")

        pyautogui.hotkey("shift", "end")

        self.speak("Current line selected.")


# -----------------------------------------------------

    def copy_current_line(self):

        self.select_current_line()

        pyautogui.hotkey("ctrl", "c")

        self.speak("Current line copied.")


# -----------------------------------------------------

    def cut_current_line(self):

        self.select_current_line()

        pyautogui.hotkey("ctrl", "x")

        self.speak("Current line cut.")


# -----------------------------------------------------

    def press_arrow(self, direction, times=1):

        pyautogui.press(direction, presses=times)

        self.speak(f"Pressed {direction} {times} time(s).")


# -----------------------------------------------------

    def press_space(self, times=1):

        pyautogui.press("space", presses=times)

        self.speak("Space pressed.")


# -----------------------------------------------------

    def press_escape(self):

        pyautogui.press("esc")

        self.speak("Escape pressed.")


# -----------------------------------------------------

    def press_delete(self):

        pyautogui.press("delete")

        self.speak("Delete pressed.")
    

    
    # =====================================================
# SMART TYPING & KEY CONTROL
# =====================================================

    def smart_typing(self, command):

        command = command.lower().strip()

        # ----------------------------
        # Personal Information
        # ----------------------------

        profile = {

                
            "my email": "YOUR_EMAIL@gmail.com",
            "my phone": "YOUR_PHONE",
            "my name": "YOUR_NAME"
        }

        

        # ----------------------------
        # Type Email
        # ----------------------------

        if command == "type my email":

            pyautogui.write(profile["my email"], interval=0.03)

            self.speak("Typing email.")

            return True

        # ----------------------------
        # Type Phone
        # ----------------------------

        if command == "type my phone":

            pyautogui.write(profile["my phone"], interval=0.03)

            self.speak("Typing phone number.")

            return True

        # ----------------------------
        # Type Name
        # ----------------------------

        if command == "type my name":

            pyautogui.write(profile["my name"], interval=0.03)

            self.speak("Typing your name.")

            return True

        # ----------------------------
        # Today's Date
        # ----------------------------

        if command in [

            "type today's date",

            "type today date"

        ]:

            today = datetime.now().strftime("%d-%m-%Y")

            pyautogui.write(today)

            self.speak("Typing today's date.")

            return True

        # ----------------------------
        # Current Time
        # ----------------------------

        if command in [

            "type current time",

            "type time"

        ]:

            current = datetime.now().strftime("%I:%M %p")

            pyautogui.write(current)

            self.speak("Typing current time.")

            return True

        # ----------------------------
        # Press Any Key
        # ----------------------------

        match = re.match(r"press (.+)", command)

        if match:

            key = match.group(1).strip()

            valid = [

                "enter","tab","esc","escape",

                "space","delete","backspace",

                "home","end","insert",

                "pageup","pagedown",

                "up","down","left","right"

            ]

            if key in valid:

                if key == "escape":

                    key = "esc"

                pyautogui.press(key)

                self.speak(f"Pressed {key}")

                return True

        # ----------------------------
        # Hold Key
        # ----------------------------

        match = re.match(r"hold (.+)", command)

        if match:

            key = match.group(1).strip()

            pyautogui.keyDown(key)

            self.speak(f"Holding {key}")

            return True

        # ----------------------------
        # Release Key
        # ----------------------------

        match = re.match(r"release (.+)", command)

        if match:

            key = match.group(1).strip()

            pyautogui.keyUp(key)

            self.speak(f"Released {key}")

            return True

        return False
    # =====================================================
# MODULE 5 - SMART MOUSE AUTOMATION
# =====================================================

    def get_mouse_position(self):

        try:

            x, y = pyautogui.position()

            print(f"Mouse Position: X={x}, Y={y}")

            self.speak(
                f"Mouse position is {x} {y}"
            )

            return True

        except Exception as e:

            print(e)

            self.speak(
                "Unable to get mouse position."
            )

            return False


    # -------------------------------------------------

    def move_mouse_to(self, x, y):

        try:

            pyautogui.moveTo(
                x,
                y,
                duration=0.5
            )

            self.speak(
                f"Moved mouse to {x} {y}"
            )

            return True

        except Exception as e:

            print(e)

            self.speak(
                "Unable to move mouse."
            )

            return False


    # -------------------------------------------------

    def left_click(self):

        pyautogui.click()

        self.speak(
            "Left click completed."
        )


    # -------------------------------------------------

    def double_click(self):

        pyautogui.doubleClick()

        self.speak(
            "Double click completed."
        )


    # -------------------------------------------------

    def right_click(self):

        pyautogui.rightClick()

        self.speak(
            "Right click completed."
        )


    # -------------------------------------------------

    def scroll_up(self):

        pyautogui.scroll(45)

        self.speak(
            "Scrolling up."
        )


    # -------------------------------------------------

    def scroll_down(self):

        pyautogui.scroll(-45)

        self.speak(
            "Scrolling down."
        )


    # -------------------------------------------------

    def drag_mouse(self, x, y):

        try:

            pyautogui.dragTo(
                x,
                y,
                duration=1
            )

            self.speak(
                "Drag completed."
            )

        except Exception as e:

            print(e)

            self.speak(
                "Unable to drag mouse."
            )
    
    # =====================================================
# WIFI INFORMATION
# =====================================================

    def connected_network(self):

        try:

           output = subprocess.check_output(
              "netsh wlan show interfaces",
              shell=True,
              text=True,
              encoding="utf-8",
              errors="ignore"
        )

           for line in output.splitlines():

              if "SSID" in line and "BSSID" not in line:

                  ssid = line.split(":")[1].strip()

                  self.speak(f"You are connected to {ssid}")
                  print("Connected Network :", ssid)
                  return

           self.speak("No Wi-Fi network is connected.")

        except Exception as e:

            print(e)
            self.speak("Unable to get Wi-Fi information.")


    def show_wifi_password(self):

        try:

           output = subprocess.check_output(
              "netsh wlan show interfaces",
              shell=True,
              text=True,
              encoding="utf-8",
              errors="ignore"
        )

           ssid = None

           for line in output.splitlines():

               if "SSID" in line and "BSSID" not in line:

                  ssid = line.split(":")[1].strip()
                  break

               if not ssid:

                  self.speak("No Wi-Fi network is connected.")
                  return

               profile = subprocess.check_output(
               f'netsh wlan show profile name="{ssid}" key=clear',
               shell=True,
               text=True,
               encoding="utf-8",
               errors="ignore"
            )

               match = re.search(r"Key Content\s*:\s*(.*)", profile)

               if match:

                 password = match.group(1)

                 print("Wi-Fi Name :", ssid)
                 print("Password   :", password)

                 self.speak("The Wi-Fi password has been displayed on the screen.")

               else:

                 self.speak("No saved password found.")

        except Exception as e:

            print(e)
            self.speak("Unable to retrieve the Wi-Fi password.")
    # =====================================================
# WIFI CONTROL
# =====================================================

    def wifi_on(self):

        self.speak("Turning Wi-Fi on.")

        os.system(
            'powershell -Command "Get-NetAdapter -Name *Wi-Fi* | Enable-NetAdapter -Confirm:$false"'
    )


    def wifi_off(self):

        self.speak("Turning Wi-Fi off.")

        os.system(
            'powershell -Command "Get-NetAdapter -Name *Wi-Fi* | Disable-NetAdapter -Confirm:$false"'
    )
    # =====================================================
# RECYCLE BIN
# =====================================================

    def empty_recycle_bin(self):

        try:

           os.system(
            'powershell.exe -Command "Clear-RecycleBin -Force"'
        )

           self.speak("Recycle Bin emptied.")

        except:

           self.speak("Unable to empty the Recycle Bin.")
    # =====================================================
    # TIME
    # =====================================================

    def tell_time(self):

        current = datetime.now().strftime("%I:%M %p")

        self.speak(f"The time is {current}")

    # =====================================================
    # DATE
    # =====================================================

    def tell_date(self):

        today = datetime.now().strftime("%A %d %B %Y")

        self.speak(f"Today is {today}")

    # =====================================================
    # HELP
    # =====================================================

    def help(self):

        print("\n========== COMMANDS ==========\n")

        print("Applications")
        print("  Open calculator")
        print("  Open notepad")
        print("  Open paint")
        print("  Open command prompt")
        print("  Open explorer")
        print("  Open chrome")
        print("\nSystem")
        print("  Shutdown computer")
        print("  Restart computer")
        print("  Lock computer")
        print("  Sleep computer")
        print("  Sign out")
        print("\nWebsites")
        print("  Open google")
        print("  Open youtube")
        print("  Open gmail")
        print("  Open github")
        print("  Open facebook")
        print("  Open instagram")
        print("  Open linkedin")

        print("\nSearch")
        print("  Google search Python")
        print("  YouTube search AI")

        print("\nUtility")
        print("  Time")
        print("  Date")
        print("  Help")
        print("  Exit")

        print("\n==============================\n")

    # =================================================
        # =================================================
    # Search Functions
    # =================================================

    def search_google(self, query):

        if not query:
            self.speak("Please tell me what to search.")
            return

        url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
        webbrowser.open(url)
        self.speak(f"Searching Google for {query}")

    # =================================================

    def search_youtube(self, query):

        if not query:
            self.speak("Please tell me what to search.")
            return

        url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
        webbrowser.open(url)
        self.speak(f"Searching YouTube for {query}")
    # =====================================================
# MODULE 7 - AI DECISION ENGINE
# =====================================================


    def clean_command(self, command):

        command = command.lower()

        remove_words = [

            "please",
            "can you",
            "could you",
            "would you",
            "jarvis",
            "kindly"

        ]


        for word in remove_words:

            command = command.replace(
                word,
                ""
            )


        return command.strip()



    # -------------------------------------------------


    def ai_decision_engine(self, command):

        command = self.clean_command(command)



        intents = {


            "open_application": [

                "open",
                "launch",
                "start",
                "run"

            ],


            "open_folder": [

                "folder",
                "directory",
                "downloads",
                "documents",
                "desktop"

            ],


            "search_google": [

                "search",
                "find",
                "look for"

            ],


            "youtube": [

                "watch",
                "play",
                "youtube"

            ],


            "system": [

                "shutdown",
                "restart",
                "lock"

            ]

        }

        for intent, keywords in intents.items():


            for word in keywords:


                if word in command:


                    return {

                        "intent": intent,

                        "command": command

                    }



        return {

            "intent": "unknown",

            "command": command

        }



    # -------------------------------------------------


    def execute_ai_decision(self, command):


        result = self.ai_decision_engine(command)



        intent = result["intent"]



        if intent == "open_application":


            item = command.replace(
                "open",
                ""
            ).strip()


            self.open_application(item)

            return True



        elif intent == "open_folder":


            self.open_folder(command)

            return True



        elif intent == "search_google":


            query = command.replace(
                "search",
                ""
            ).strip()


            self.search_google(query)

            return True



        elif intent == "youtube":


            self.search_youtube(command)

            return True



        return False
    # =====================================================
# AI COMMAND UNDERSTANDING
# =====================================================

    def ai_understand(self, command):

        command = command.lower()

        intents = {

           "youtube": [
              "i want to watch",
              "watch",
              "play video",
              "learn",
              "tutorial"
        ],

           "google": [
              "search",
              "find",
              "look up",
              "tell me about",
              "what is"
        ],

           "assignment": [
              "assignment",
              "homework",
              "project folder"
        ],

          "notes": [
              "notes",
              "ai notes",
              "lecture notes"
        ]

    }

    # ---------- YouTube ----------

        for phrase in intents["youtube"]:

          if fuzz.partial_ratio(command, phrase) > 80:

            query = command.replace(phrase, "").strip()

            if query:
                self.search_youtube(query)
            else:
                self.speak("What should I search on YouTube?")
            return True

    # ---------- Google ----------

        for phrase in intents["google"]:

          if fuzz.partial_ratio(command, phrase) > 80:

            query = command.replace(phrase, "").strip()

            if query:
                self.search_google(query)
            else:
                self.speak("What should I search?")
            return True

    # ---------- Notes ----------

          if "notes" in command:

           self.open_folder("documents")
           return True

    # ---------- Assignment ----------

          if "assignment" in command:

           self.open_folder("documents")
           return True

        return False
    


   
    # =====================================================
# MODULE 8 - CONTEXT AWARE COMMAND SYSTEM
# =====================================================


    def update_context(self, command, action=None, value=None):
     self.context["last_command"] = command


     if action:
        self.context["last_action"] = action

     if action == "open":
        self.context["last_opened"] = value

     if action == "search":
        self.context["last_search"] = value

# -----------------------------------------------------

    def context_understand(self, command):

     command = command.lower().strip()

    # Close previous opened item

     if command in [
        "close it",
        "close that",
        "close this"
     ]:
        if self.context["last_opened"]:

            self.speak(
                f"Closing {self.context['last_opened']}"
            )

            pyautogui.hotkey(
                "alt",
                "f4"
            )
            return True

    # Open previous item again
     if command in [
        "open it",
        "open that again"
    ]:
        if self.context["last_opened"]:

            self.open_website(
                self.context["last_opened"]
            )

            return True
    # Repeat previous command

     if command in [
        "do the same",
        "repeat that",
        "again"
    ]:

        if self.context["last_command"]:
            self.execute(
                self.context["last_command"]
            )
            return True

    # Search previous thing

     if command == "search this":

        if self.context["last_search"]:
            self.search_google(
                self.context["last_search"]
            )
            return True

     return False
    # =====================================================
# PLAY YOUTUBE VIDEO
# =====================================================

    def play_youtube(self, query):
      url = "https://www.youtube.com/results?search_query=" + query.replace(" ", "+")
      webbrowser.open(url)
      self.speak(f"Playing {query} on YouTube")
    def search_in_current_app(self, text):

     try:

        window = gw.getActiveWindow()

        if window is None:
            self.speak("No active window found.")
            return

        title = window.title.lower()

        if any(browser in title for browser in ["chrome", "edge", "firefox"]):

            pyautogui.hotkey("ctrl", "l")
            time.sleep(0.2)
            pyautogui.write(text, interval=0.03)
            pyautogui.press("enter")
            self.speak(f"Searching {text} in browser.")
            return

        elif "whatsapp" in title:

            pyautogui.hotkey("ctrl", "f")
            time.sleep(0.2)
            pyautogui.write(text, interval=0.03)
            pyautogui.press("enter")
            self.speak(f"Searching {text} in WhatsApp.")
            return

        elif "explorer" in title:

            pyautogui.hotkey("ctrl", "e")
            time.sleep(0.2)
            pyautogui.write(text, interval=0.03)
            pyautogui.press("enter")
            self.speak(f"Searching {text} in Explorer.")
            return

        else:

            pyautogui.hotkey("ctrl", "f")
            time.sleep(0.2)
            pyautogui.write(text, interval=0.03)
            pyautogui.press("enter")
            self.speak(f"Searching {text}.")

     except Exception as e:

        print(e)
        self.speak("Unable to search.")

    # =====================================================
# NATURAL LANGUAGE UNDERSTANDING MODULE
# =====================================================
    def understand_command(self, command):
      command = command.lower()


    # -----------------------------
    # Chrome Intent
    # -----------------------------
      chrome_words = [
        "open chrome",
        "launch chrome",
        "start chrome",
        "run chrome",
        "open browser",
        "start browser",
        "launch browser",
        "google chrome"
    ]
      for word in chrome_words:
        if word in command:
            return "open_chrome"
    # -----------------------------
    # Time Intent
    # -----------------------------
      time_words = [
        "time",
        "what time is it",
        "tell me the time",
        "current time",
        "what is the current time",
        "can you tell me time"
    ]

      for word in time_words:

        if word in command:
            return "tell_time"
    # -----------------------------
    # Date Intent
    # -----------------------------
      date_words = [
        "date",
        "what is today's date",
        "today date",
        "tell me today's date"
    ]

      for word in date_words:

        if word in command:
            return "tell_date"

      return None
    # =====================================================
# UNIVERSAL OPEN COMMAND PARSER
# =====================================================
    def parse_open_command(self, command):
      command = command.lower().strip()

      triggers = [
        "open",
        "launch",
        "start",
        "run",
        "execute",
        "go to",
        "take me to",
        "show me",
        "bring up",
        "load",
        "access",
        "display"

      ]

      for trigger in triggers:
        if command.startswith(trigger):
            item = command[len(trigger):].strip()

            if item:
                return item

      return None
    # =====================================================
# APPLICATION COMMANDS
# =====================================================
    def handle_application_commands(self, command):

       commands = {
        "calculator": self.open_calculator,
        "notepad": self.open_notepad,
        "paint": self.open_paint,
        "command prompt": self.open_cmd,
        "cmd": self.open_cmd,
        "explorer": self.open_explorer,
        "chrome": self.open_chrome

    }
       for keyword, action in commands.items():

        if keyword in command:
            action()
            return True

       return False
    # =====================================================
# TIME & DATE
# =====================================================

    def handle_time_date(self, command):

      commands = {
        "time": self.tell_time,
        "date": self.tell_date

    }

      if command in commands:
        commands[command]()
        return True
      return False
    # =====================================================
# BROWSER & WINDOW AUTOMATION
# =====================================================

    def handle_browser_window_commands(self, command):

      commands = {
        # Browser Tabs
        "open new tab": lambda: pyautogui.hotkey("ctrl", "t"),
        "new tab": lambda: pyautogui.hotkey("ctrl", "t"),
        "close tab": lambda: pyautogui.hotkey("ctrl", "w"),
        "reopen closed tab": lambda: pyautogui.hotkey("ctrl", "shift", "t"),
        "next tab": lambda: pyautogui.hotkey("ctrl", "tab"),
        "previous tab": lambda: pyautogui.hotkey("ctrl", "shift", "tab"),
        # Browser Windows
        "new window": lambda: pyautogui.hotkey("ctrl", "n"),
        "incognito": lambda: pyautogui.hotkey("ctrl", "shift", "n"),
        "incognito window": lambda: pyautogui.hotkey("ctrl", "shift", "n"),
        # Navigation
        "refresh": lambda: pyautogui.press("f5"),
        "hard refresh": lambda: pyautogui.hotkey("ctrl", "shift", "r"),
        "back": lambda: pyautogui.hotkey("alt", "left"),
        "forward": lambda: pyautogui.hotkey("alt", "right"),
        "home": lambda: pyautogui.press("home"),
        # Browser Pages
        "downloads": lambda: pyautogui.hotkey("ctrl", "j"),
        "history": lambda: pyautogui.hotkey("ctrl", "h"),
        "bookmarks": lambda: pyautogui.hotkey("ctrl", "shift", "o"),
        "developer tools": lambda: pyautogui.press("f12"),
        "view source": lambda: pyautogui.hotkey("ctrl", "u"),
        # Window Controls
        "minimize": lambda: pyautogui.hotkey("win", "down"),
        "maximize": lambda: pyautogui.hotkey("win", "up"),
        "restore": lambda: pyautogui.hotkey("win", "down"),
        "fullscreen": lambda: pyautogui.press("f11"),
        "exit fullscreen": lambda: pyautogui.press("f11"),
        "switch window": lambda: pyautogui.hotkey("alt", "tab"),
        "close window": lambda: pyautogui.hotkey("alt", "f4"),
        "close current window": lambda: pyautogui.hotkey("alt", "f4"),
        "show desktop": lambda: pyautogui.hotkey("win", "d"),
        # Windows
        "lock screen": self.lock_computer,
        "task manager": lambda: pyautogui.hotkey("ctrl", "shift", "esc"),
        "run": lambda: pyautogui.hotkey("win", "r"),
        "settings": lambda: pyautogui.hotkey("win", "i")

    }
      for phrase, action in commands.items():
        if command==phrase:
            action()
            self.speak("Done.")
            return True
      return False
    # =====================================================
# MODULE 4 - SMART KEYBOARD AUTOMATION
# =====================================================

    def handle_keyboard_commands(self, command):
      key_map = {
        "enter": "enter",
        "tab": "tab",
        "escape": "esc",
        "esc": "esc",
        "backspace": "backspace",
        "delete": "delete",
        "space": "space",
        "up": "up",
        "down": "down",
        "left": "left",
        "right": "right",
        "home": "home",
        "end": "end",
        "page up": "pageup",
        "page down": "pagedown"
    }

      hotkeys = {
        "copy": ("ctrl", "c"),
        "paste": ("ctrl", "v"),
        "cut": ("ctrl", "x"),
        "undo": ("ctrl", "z"),
        "redo": ("ctrl", "y"),
        "select all": ("ctrl", "a"),
        "save": ("ctrl", "s"),
        "print": ("ctrl", "p"),
        "find": ("ctrl", "f"),
        "replace": ("ctrl", "h")
    }

    # ----------------------------
    # TYPE TEXT
    # ----------------------------
      if command.startswith("type "):
        text = command.replace("type ", "").strip()
        replacements = {

            "my email": "YOUR_EMAIL@gmail.com",
            "my password": "YOUR_PASSWORD"

        }

        text = replacements.get(text, text)
        pyautogui.write(text, interval=0.03)
        self.speak("Typing completed.")
        return True

    # ----------------------------
    # PRESS KEY
    # ----------------------------

      if command.startswith("press "):
        text = command.replace("press ", "").strip()
        words = text.split()
        number = 1

        if words and words[-1].isdigit():
            number = int(words[-1])
            key_name = " ".join(words[:-1])
        else:

            key_name = text
        if key_name in key_map:
            pyautogui.press(key_map[key_name], presses=number)
            self.speak("Done.")
            return True

    # ----------------------------
    # HOTKEYS
    # ----------------------------

      if command in hotkeys:
        pyautogui.hotkey(*hotkeys[command])
        self.speak("Done.")
        return True

    # ----------------------------
    # DELETE LAST CHARACTER
    # ----------------------------

      if command == "delete last character":
        pyautogui.press("backspace")
        self.speak("Deleted.")
        return True

    # ----------------------------
    # DELETE LAST WORD
    # ----------------------------
      if command == "delete last word":
        pyautogui.hotkey("ctrl", "backspace")
        self.speak("Deleted.")
        return True
      return False

    
    def execute(self, command):

     command = command.lower().strip()

    # =====================================================
    # MODULE 8 - CONTEXT AWARENESS
    # =====================================================

     if self.context_understand(command):
        return

     if self.handle_button_click_command(command):
        return

    # =====================================================
    # MODULE 4 - KEYBOARD AUTOMATION
    # =====================================================


     if self.handle_keyboard_commands(command):
        return

    # =====================================================
    # BROWSER / WINDOW COMMANDS
    # =====================================================

     if self.handle_browser_window_commands(command):
        return

    # =====================================================
    # APPLICATION COMMANDS
    # =====================================================

     if self.handle_application_commands(command):
        return

    # =====================================================
    # TIME / DATE
    # =====================================================

     if self.handle_time_date(command):
        return

    # =====================================================
    # SMART TYPING
    # =====================================================

     if self.smart_typing(command):
        return

    
    # SCREEN-AWARE SCROLLING
    # NEW
    # =====================================================

     if self.handle_screen_scroll_command(command):
        return

    # =====================================================
    # NATURAL LANGUAGE COMMAND UNDERSTANDING
    # =====================================================

     intent = self.understand_command(command)

     if intent == "open_chrome":

        self.open_chrome()
        return

     elif intent == "tell_time":

        self.tell_time()
        return

     elif intent == "tell_date":

        self.tell_date()
        return

    # =====================================================
    # AI COMMAND UNDERSTANDING
    # =====================================================

     if self.ai_understand(command):
        return

    # =====================================================
    # UNIVERSAL OPEN COMMAND
    # =====================================================

     item = self.parse_open_command(command)

     if item is not None:

        apps = {
            "vscode": "vscode",
            "visual studio code": "visual studio code",
            "word": "word",
            "excel": "excel",
            "powerpoint": "powerpoint",
            "whatsapp": "whatsapp",
            "telegram": "telegram",
            "spotify": "spotify",
            "discord": "discord",
            "edge": "edge",
            "firefox": "firefox",
            "illustrator": "illustrator",
            "photoshop": "photoshop"
        }

        folders = {
            "desktop": "desktop",
            "desktop folder": "desktop",
            "downloads": "downloads",
            "downloads folder": "downloads",
            "documents": "documents",
            "documents folder": "documents",
            "pictures": "pictures",
            "pictures folder": "pictures",
            "videos": "videos",
            "videos folder": "videos",
            "music": "music",
            "music folder": "music",
            "c": "c drive",
            "c drive": "c drive",
            "drive c": "c drive",
            "d": "d drive",
            "d drive": "d drive",
            "drive d": "d drive"
        }

        if item in apps:

            self.open_application(apps[item])

            self.update_context(
                command,
                "open",
                item
            )

            return

        elif item in folders:

            self.open_folder(folders[item])

            self.update_context(
                command,
                "open",
                item
            )

            return

        else:

            self.open_website(item)

            self.update_context(
                command,
                "open",
                item
            )

            return

    # =====================================================
    # GOOGLE SEARCH
    # =====================================================

     if command.startswith("google search"):

        query = command.replace(
            "google search",
            "",
            1
        ).strip()

        self.search_google(query)

        self.update_context(
            command,
            "search",
            query
        )

        return

    # =====================================================
    # YOUTUBE SEARCH
    # =====================================================

     if command.startswith("youtube search"):

        query = command.replace(
            "youtube search",
            "",
            1
        ).strip()

        self.search_youtube(query)

        return

    # =====================================================
    # CURRENT APPLICATION SEARCH
    # =====================================================

     if command.startswith("search "):

        query = command.replace(
            "search",
            "",
            1
        ).strip()

        self.search_in_current_app(query)

        return

    # =====================================================
    # PLAY YOUTUBE
    # =====================================================

     if command.startswith("play "):

        query = command.replace(
            "play",
            "",
            1
        ).strip()

        self.play_youtube(query)

        return

    # =====================================================
    # SYSTEM POWER COMMANDS
    # =====================================================

     if command in [
        "shutdown",
        "shutdown computer",
        "turn off computer"
    ]:

        self.shutdown_computer()
        return

     if command in [
        "restart",
        "restart computer",
        "reboot computer"
    ]:

        self.restart_computer()
        return

     if command in [
        "lock",
        "lock computer",
        "lock pc"
    ]:

        self.lock_computer()
        return

     if command in [
        "sleep",
        "sleep computer"
    ]:

        self.sleep_computer()
        return

     if command in [
        "sign out",
        "logout",
        "log off"
    ]:

        self.sign_out()
        return

    # =====================================================
    # KEYBOARD SHORTCUTS
    # =====================================================

     if command == "copy":

        self.copy()
        return

     if command == "paste":

        self.paste()
        return

     if command == "cut":

        self.cut()
        return

     if command in [
        "select all",
        "select"
    ]:

        self.select_all()
        return

    # =====================================================
    # BRIGHTNESS
    # =====================================================

     if command.startswith("brightness"):

        try:

            value = int(
                command.replace(
                    "brightness",
                    "",
                    1
                ).strip()
            )

            self.set_brightness(value)

        except Exception:

            self.speak(
                "Please say a brightness value."
            )

        return

     if command in [
        "increase brightness",
        "brightness up"
    ]:

        self.increase_brightness()
        return

     if command in [
        "decrease brightness",
        "brightness down"
    ]:

        self.decrease_brightness()
        return

    # =====================================================
    # WIFI
    # =====================================================

     if command in [
        "show wifi password",
        "wifi password"
    ]:

        self.show_wifi_password()
        return

     if command in [
        "connected network",
        "current wifi",
        "wifi name"
    ]:

        self.connected_network()
        return

     if command in [
        "wifi on",
        "turn on wifi"
    ]:

        self.wifi_on()
        return

     if command in [
        "wifi off",
        "turn off wifi"
    ]:

        self.wifi_off()
        return

    # =====================================================
    # RECYCLE BIN
    # =====================================================

     if command in [
        "empty recycle bin",
        "clear recycle bin"
    ]:

        self.empty_recycle_bin()
        return

    # =====================================================
    # FILE MANAGEMENT
    # =====================================================

     if command.startswith("create folder"):

        folder = command.replace(
            "create folder",
            "",
            1
        ).strip()

        self.create_folder(folder)
        return

     if command.startswith("delete folder"):

        folder = command.replace(
            "delete folder",
            "",
            1
        ).strip()

        self.delete_folder(folder)
        return

    # =====================================================
    # SCREENSHOT
    # =====================================================

     if command in [
        "take screenshot",
        "capture screen",
        "save screenshot",
        "screenshot"
    ]:

        self.take_screenshot()
        return

    # =====================================================
    # OCR / SCREEN READING
    # =====================================================

     if command in [
        "read screen",
        "read my screen",
        "extract screen text"
    ]:

        self.read_screen_text()
        return

     if command in [
        "read screen text",
        "what is on screen"
    ]:

        self.read_screen()
        return

     if command.startswith("extract text"):

        image = command.replace(
            "extract text",
            "",
            1
        ).strip()

        if image:

            self.extract_text_image(image)

        else:

            self.speak(
                "Please provide image path."
            )

        return

    # =====================================================
    # SCREEN SIZE
    # =====================================================

     if command == "screen size":

        self.get_screen_size()
        return

    # =====================================================
    # EXISTING SCREEN ANALYSIS
    # =====================================================

     if command in [
        "analyze screen",
        "capture screen",
        "screen analysis"
    ]:

        self.analyze_screen()
        return

    # =====================================================
    # COORDINATE MOUSE CONTROL
    # =====================================================

     if command.startswith("move mouse to"):

        try:

            values = command.replace(
                "move mouse to",
                "",
                1
            ).split()

            x = int(values[0])
            y = int(values[1])

            self.move_mouse(x, y)

            self.speak(
                f"Moving mouse to {x}, {y}"
            )

        except Exception:

            self.speak(
                "Give coordinates like move mouse to 500 300."
            )

        return

     if command.startswith("click at"):

        try:

            values = command.replace(
                "click at",
                "",
                1
            ).split()

            x = int(values[0])
            y = int(values[1])

            self.click_at(x, y)

            self.speak("Clicked.")

        except Exception:

            self.speak(
                "Please provide valid coordinates."
            )

        return

     if command.startswith("drag to"):

        try:

            values = command.replace(
                "drag to",
                "",
                1
            ).split()

            x = int(values[0])
            y = int(values[1])

            self.drag_to(x, y)

            self.speak(
                "Dragging completed."
            )

        except Exception:

            self.speak(
                "Please provide valid coordinates."
            )

        return

    # =====================================================
    # BASIC MOUSE COMMANDS
    # =====================================================

     if command == "mouse position":

        self.get_mouse_position()
        return

     if command == "click":

        self.left_click()
        return

     if command == "double click":

        self.double_click()
        return

     if command == "right click":

        self.right_click()
        return

     if command == "scroll up":

        self.scroll_up()
        return

     if command == "scroll down":

        self.scroll_down()
        return

    # =====================================================
    # HELP
    # =====================================================

     if command == "help":

        self.help()
        return

    # =====================================================
    # EXIT
    # =====================================================

     if command in [
        "exit",
        "quit",
        "bye",
        "stop"
    ]:

        self.speak("Goodbye.")

        self.running = False

        return

    # =====================================================
    # MODULE 7 - EXISTING AI DECISION ENGINE
    # FINAL FALLBACK
    # =====================================================

     if self.execute_ai_decision(command):
        return

     self.speak("Command not recognized.")

    def start(self):
       self.speak("Hello. I am Jarvis.")
       while self.input_mode not in ["v", "t"]:
             print("\nChoose Input Mode")
             print("[V] Voice")
             print("[T] Type")
             self.input_mode = input("Choose : ").lower().strip()
       while self.running:
            try:
              if self.input_mode == "v":
                 self.get_command()

              else:
                  command = self.get_command()
                  if command:
                     self.execute(command)

            except KeyboardInterrupt:
                  self.speak("Goodbye.")
                  break
            except Exception as e:
                 print("Error:", e)
                 self.speak("An error occurred.")
if __name__ == "__main__":

    jarvis = Jarvis()

    jarvis.start()