"""
app.py
------
Main entry point for ClassMind — the Akinator-style class guesser.

Builds and manages the Tkinter application window and all screens:
  - StartScreen   : Welcome splash with Play button
  - QuestionScreen: Yes/No question loop with progress bar
  - GuessScreen   : Reveals the guessed person with their photo
  - WrongScreen   : Handles incorrect guess + learning mode
  - RosterScreen  : View/add/remove class members

Run with:
    python app.py
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from typing import Optional

# Make sure src/ is on the path when running from project root
_SRC_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT_DIR = os.path.dirname(_SRC_DIR)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from data_manager import (
    load_database, save_database, get_people, get_questions,
    find_person_by_name, add_person, remove_person,
    update_person_attributes, add_question, get_asset_path, photo_exists
)
from guesser import GameState, pick_best_question, get_question_text
from image_utils import (
    load_genie_image, load_person_result_image, load_thumbnail,
    check_pil_available
)


# ── Design constants ───────────────────────────────────────────────────────────

COLORS = {
    "bg":           "#0f0f1a",
    "surface":      "#1a1a2e",
    "surface2":     "#252540",
    "accent":       "#7c6af7",
    "accent2":      "#a89cf5",
    "accent_glow":  "#5548c8",
    "text":         "#e8e8f0",
    "text_dim":     "#9090aa",
    "yes_btn":      "#2d6a4f",
    "yes_hover":    "#40916c",
    "no_btn":       "#6b2737",
    "no_hover":     "#9d3a4a",
    "dk_btn":       "#3a3a5c",
    "dk_hover":     "#4a4a7a",
    "correct":      "#52b788",
    "wrong":        "#e07a5f",
    "border":       "#2e2e50",
}

FONTS = {
    "title":    ("Georgia", 28, "bold"),
    "subtitle": ("Georgia", 16, "italic"),
    "heading":  ("Helvetica", 18, "bold"),
    "question": ("Helvetica", 17),
    "body":     ("Helvetica", 13),
    "small":    ("Helvetica", 11),
    "btn":      ("Helvetica", 14, "bold"),
    "btn_sm":   ("Helvetica", 12),
    "counter":  ("Courier", 12),
}

WIN_W, WIN_H = 900, 640


# ── Helper widgets ─────────────────────────────────────────────────────────────

def styled_button(parent, text, command, bg, hover_bg,
                  fg="#ffffff", font=None, width=16, pady=10, padx=0):
    """
    Create a styled flat button with hover effect.

    Parameters:
        parent: Tkinter parent widget.
        text (str): Button label.
        command (callable): Click callback.
        bg (str): Normal background color.
        hover_bg (str): Background color on hover.
        fg (str): Foreground (text) color.
        font (tuple): Font tuple; defaults to FONTS['btn'].
        width (int): Button width in characters.
        pady (int): Internal vertical padding.
        padx (int): Internal horizontal padding.

    Returns:
        tk.Button: The created button widget.
    """
    if font is None:
        font = FONTS["btn"]
    btn = tk.Button(
        parent, text=text, command=command,
        bg=bg, fg=fg, activebackground=hover_bg,
        activeforeground=fg, font=font, width=width,
        relief="flat", cursor="hand2",
        pady=pady, padx=padx, bd=0,
        highlightthickness=0,
    )
    btn.bind("<Enter>", lambda e: btn.config(bg=hover_bg))
    btn.bind("<Leave>", lambda e: btn.config(bg=bg))
    return btn


def separator(parent, color=None, pady=8):
    """
    Create a thin horizontal separator line.

    Parameters:
        parent: Tkinter parent widget.
        color (str): Line color; defaults to COLORS['border'].
        pady (int): Vertical padding around the line.

    Returns:
        tk.Frame: The separator frame.
    """
    c = color or COLORS["border"]
    sep = tk.Frame(parent, height=1, bg=c)
    sep.pack(fill="x", pady=pady)
    return sep


# ── Main Application ──────────────────────────────────────────────────────────

class ClassMindApp(tk.Tk):
    """
    Root application window. Manages screen switching and shared state.

    All screens are created once and toggled via pack/pack_forget.
    The database and game state are held here and passed into screens.
    """

    def __init__(self):
        """Initialize the app window, load data, and show the start screen."""
        super().__init__()

        self.title("ClassMind — Who Am I Thinking Of?")
        self.geometry(f"{WIN_W}x{WIN_H}")
        self.resizable(False, False)
        self.configure(bg=COLORS["bg"])

        # Center window on screen
        self.update_idletasks()
        x = (self.winfo_screenwidth() - WIN_W) // 2
        y = (self.winfo_screenheight() - WIN_H) // 2
        self.geometry(f"+{x}+{y}")

        # Load database
        self.db = load_database()
        self.game: Optional[GameState] = None
        self.current_attribute: Optional[str] = None

        # Keyboard shortcuts
        self.bind("<y>", lambda e: self._key_answer(True))
        self.bind("<Y>", lambda e: self._key_answer(True))
        self.bind("<n>", lambda e: self._key_answer(False))
        self.bind("<N>", lambda e: self._key_answer(False))
        self.bind("<d>", lambda e: self._key_answer(None))
        self.bind("<D>", lambda e: self._key_answer(None))
        self.bind("<Escape>", lambda e: self._on_escape())

        # Build screen container
        self.container = tk.Frame(self, bg=COLORS["bg"])
        self.container.pack(fill="both", expand=True)

        # Screen instances (created lazily or upfront)
        self._screens = {}
        self._active_screen = None

        self.show_start()

    # ── Screen management ──────────────────────────────────────────────────────

    def _get_screen(self, name: str) -> tk.Frame:
        """
        Retrieve or create a screen by name.

        Parameters:
            name (str): Screen identifier ('start', 'question', 'guess',
                        'wrong', 'roster').

        Returns:
            tk.Frame: The requested screen widget.
        """
        if name not in self._screens:
            constructors = {
                "start":    StartScreen,
                "question": QuestionScreen,
                "guess":    GuessScreen,
                "wrong":    WrongScreen,
                "roster":   RosterScreen,
            }
            self._screens[name] = constructors[name](self.container, self)

        return self._screens[name]

    def _show_screen(self, name: str) -> None:
        """
        Hide the currently active screen and display the named one.

        Parameters:
            name (str): Screen identifier to show.
        """
        if self._active_screen:
            self._active_screen.pack_forget()

        screen = self._get_screen(name)
        screen.pack(fill="both", expand=True)
        self._active_screen = screen

        if hasattr(screen, "on_show"):
            screen.on_show()

    # ── Public navigation ──────────────────────────────────────────────────────

    def show_start(self) -> None:
        """Navigate to the start/welcome screen."""
        self._show_screen("start")

    def start_game(self) -> None:
        """
        Initialize a new game session and navigate to the question screen.
        Reloads the database to pick up any recent changes.
        """
        self.db = load_database()
        people = get_people(self.db)

        if len(people) < 2:
            messagebox.showwarning(
                "Not Enough People",
                "Please add at least 2 people to the roster before playing.",
                parent=self,
            )
            return

        self.game = GameState(people, question_limit=10, guess_threshold=1)
        self.current_attribute = None
        self._show_screen("question")
        self._advance_question()

    def _advance_question(self) -> None:
        """
        Determine the next question or trigger a guess.

        Called after each answer is recorded. Either asks the next question
        or transitions to the guess/wrong screen.
        """
        questions = get_questions(self.db)
        screen = self._get_screen("question")

        if self.game.should_guess():
            self._make_guess()
            return

        attr = pick_best_question(self.game.candidates, questions, self.game.asked)
        if attr is None:
            self._make_guess()
            return

        self.current_attribute = attr
        question_text = get_question_text(questions, attr)
        screen.set_question(
            question_text,
            self.game.questions_asked() + 1,
            self.game.candidates_remaining(),
        )

    def answer_question(self, answer: Optional[bool]) -> None:
        """
        Record the player's answer and advance the game.

        Parameters:
            answer (bool or None): True=Yes, False=No, None=Don't know.
        """
        if self.game is None or self.current_attribute is None:
            return
        self.game.apply_answer(self.current_attribute, answer)
        self.current_attribute = None
        self._advance_question()

    def _make_guess(self) -> None:
        """
        Transition to the guess screen with the top candidate.
        If no candidates remain, show a 'I give up' fallback.
        """
        guess = self.game.best_guess()
        guess_screen = self._get_screen("guess")
        guess_screen.set_guess(guess)
        self._show_screen("guess")

    def confirm_guess(self, correct: bool) -> None:
        """
        Handle the player's response to whether our guess was right.

        Parameters:
            correct (bool): True if the player confirms the guess; False if wrong.
        """
        if correct:
            self.show_start()
        else:
            wrong_screen = self._get_screen("wrong")
            wrong_screen.prepare(self.game.best_guess())
            self._show_screen("wrong")

    def finish_learning(self, correct_name: Optional[str],
                        new_attrs: dict) -> None:
        """
        Process learning-mode input: update or add a person, save the database.

        Parameters:
            correct_name (str or None): The name the player provided.
            new_attrs (dict): New attribute key/value pairs to record.
        """
        if correct_name:
            existing = find_person_by_name(self.db, correct_name)
            if existing:
                update_person_attributes(self.db, correct_name, new_attrs)
            else:
                add_person(self.db, correct_name, "", new_attrs)
            save_database(self.db)

        self.show_start()

    def show_roster(self) -> None:
        """Navigate to the roster management screen."""
        self._show_screen("roster")

    # ── Keyboard handlers ──────────────────────────────────────────────────────

    def _key_answer(self, answer: Optional[bool]) -> None:
        """
        Handle Y/N/D keyboard shortcuts during the question screen.

        Parameters:
            answer (bool or None): Mapped keyboard shortcut answer.
        """
        if self._active_screen is self._screens.get("question"):
            self.answer_question(answer)

    def _on_escape(self) -> None:
        """Handle Escape key: return to start from any screen."""
        if self._active_screen is not self._screens.get("start"):
            self.show_start()


# ── Screen: Start ─────────────────────────────────────────────────────────────

class StartScreen(tk.Frame):
    """
    Welcome splash screen displayed when the app first opens.

    Shows the game title, the professor/genie image, and navigation buttons.
    """

    def __init__(self, parent, app: ClassMindApp):
        """
        Parameters:
            parent: Tkinter parent widget.
            app (ClassMindApp): Reference to the root app for navigation.
        """
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self._genie_img = None
        self._build()

    def _build(self) -> None:
        """Construct all widgets for the start screen."""
        # ── Left panel: genie image ──
        left = tk.Frame(self, bg=COLORS["bg"], width=320)
        left.pack(side="left", fill="y", padx=0)
        left.pack_propagate(False)

        # Decorative background strip
        strip = tk.Frame(left, bg=COLORS["surface"], width=280)
        strip.pack(fill="y", expand=True, padx=20)

        genie_frame = tk.Frame(strip, bg=COLORS["surface"])
        genie_frame.pack(expand=True)

        genie_path = get_asset_path("assets/professor_genie.png")
        self._genie_img = load_genie_image(genie_path, size=(200, 200))
        genie_label = tk.Label(genie_frame, image=self._genie_img,
                               bg=COLORS["surface"])
        genie_label.pack(pady=(60, 12))

        tk.Label(genie_frame, text="The All-Knowing\nProfessor Genie",
                 font=FONTS["small"], fg=COLORS["accent2"],
                 bg=COLORS["surface"], justify="center").pack()

        # ── Right panel: title + buttons ──
        right = tk.Frame(self, bg=COLORS["bg"])
        right.pack(side="right", fill="both", expand=True, padx=40, pady=60)

        tk.Label(right, text="ClassMind",
                 font=FONTS["title"], fg=COLORS["accent"],
                 bg=COLORS["bg"]).pack(anchor="w")

        tk.Label(right, text="I can guess anyone in your class.",
                 font=FONTS["subtitle"], fg=COLORS["text_dim"],
                 bg=COLORS["bg"]).pack(anchor="w", pady=(4, 30))

        separator(right, pady=0)

        info_frame = tk.Frame(right, bg=COLORS["bg"])
        info_frame.pack(anchor="w", pady=20)

        for icon, text in [
            ("🎯", "Think of someone in class"),
            ("❓", "Answer a few yes/no questions"),
            ("✨", "I'll guess who you're thinking of"),
        ]:
            row = tk.Frame(info_frame, bg=COLORS["bg"])
            row.pack(anchor="w", pady=4)
            tk.Label(row, text=icon, font=FONTS["body"],
                     bg=COLORS["bg"]).pack(side="left", padx=(0, 8))
            tk.Label(row, text=text, font=FONTS["body"],
                     fg=COLORS["text_dim"], bg=COLORS["bg"]).pack(side="left")

        separator(right, pady=0)

        btn_frame = tk.Frame(right, bg=COLORS["bg"])
        btn_frame.pack(anchor="w", pady=20)

        play_btn = styled_button(
            btn_frame, "▶  Play", self.app.start_game,
            COLORS["accent"], COLORS["accent2"],
            width=14, pady=12,
        )
        play_btn.pack(side="left", padx=(0, 12))

        roster_btn = styled_button(
            btn_frame, "👥  Manage Roster", self.app.show_roster,
            COLORS["surface2"], COLORS["dk_hover"],
            width=18, pady=12,
        )
        roster_btn.pack(side="left")

        tk.Label(right,
                 text=f"Keyboard: [Y] Yes  [N] No  [D] Don't Know  [Esc] Back",
                 font=FONTS["small"], fg=COLORS["border"],
                 bg=COLORS["bg"]).pack(anchor="w", pady=(10, 0))


# ── Screen: Question ──────────────────────────────────────────────────────────

class QuestionScreen(tk.Frame):
    """
    Displays the current yes/no question and answer buttons.

    Shows a progress indicator, the genie image, the question text,
    and Yes / No / Don't Know buttons.
    """

    def __init__(self, parent, app: ClassMindApp):
        """
        Parameters:
            parent: Tkinter parent widget.
            app (ClassMindApp): Reference to the root app.
        """
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self._genie_img = None
        self._question_var = tk.StringVar(value="")
        self._counter_var = tk.StringVar(value="Question 1")
        self._candidates_var = tk.StringVar(value="")
        self._build()

    def _build(self) -> None:
        """Construct all widgets for the question screen."""
        # Header bar
        header = tk.Frame(self, bg=COLORS["surface"], height=52)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="ClassMind", font=("Georgia", 15, "bold"),
                 fg=COLORS["accent"], bg=COLORS["surface"]).pack(side="left", padx=20)

        self._counter_label = tk.Label(header, textvariable=self._counter_var,
                                       font=FONTS["counter"], fg=COLORS["text_dim"],
                                       bg=COLORS["surface"])
        self._counter_label.pack(side="right", padx=20)

        self._candidates_label = tk.Label(header, textvariable=self._candidates_var,
                                          font=FONTS["small"], fg=COLORS["text_dim"],
                                          bg=COLORS["surface"])
        self._candidates_label.pack(side="right", padx=10)

        # Progress bar
        self._progress_var = tk.DoubleVar(value=0)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Accent.Horizontal.TProgressbar",
                        troughcolor=COLORS["surface2"],
                        background=COLORS["accent"],
                        borderwidth=0, thickness=4)
        pb = ttk.Progressbar(self, variable=self._progress_var,
                              maximum=10,
                              style="Accent.Horizontal.TProgressbar")
        pb.pack(fill="x")

        # Body
        body = tk.Frame(self, bg=COLORS["bg"])
        body.pack(fill="both", expand=True)

        # Left: genie panel
        left = tk.Frame(body, bg=COLORS["surface"], width=280)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        genie_path = get_asset_path("assets/professor_genie.png")
        self._genie_img = load_genie_image(genie_path, size=(180, 180))
        tk.Label(left, image=self._genie_img, bg=COLORS["surface"]).pack(
            expand=True, pady=20)

        tk.Label(left, text="🤔  Hmm, let me think...",
                 font=FONTS["small"], fg=COLORS["accent2"],
                 bg=COLORS["surface"]).pack(pady=(0, 40))

        # Right: question area
        right = tk.Frame(body, bg=COLORS["bg"])
        right.pack(side="right", fill="both", expand=True, padx=50, pady=40)

        tk.Label(right, text="My question for you:",
                 font=FONTS["small"], fg=COLORS["text_dim"],
                 bg=COLORS["bg"]).pack(anchor="w")

        question_box = tk.Frame(right, bg=COLORS["surface2"],
                                relief="flat", bd=0)
        question_box.pack(fill="x", pady=16)

        tk.Label(question_box, textvariable=self._question_var,
                 font=FONTS["question"], fg=COLORS["text"],
                 bg=COLORS["surface2"], wraplength=460,
                 justify="left", pady=20, padx=20).pack(fill="x")

        # Answer buttons
        btn_frame = tk.Frame(right, bg=COLORS["bg"])
        btn_frame.pack(anchor="w", pady=8)

        self._yes_btn = styled_button(
            btn_frame, "✓  Yes (Y)", lambda: self.app.answer_question(True),
            COLORS["yes_btn"], COLORS["yes_hover"], width=14, pady=14,
        )
        self._yes_btn.pack(side="left", padx=(0, 10))

        self._no_btn = styled_button(
            btn_frame, "✗  No (N)", lambda: self.app.answer_question(False),
            COLORS["no_btn"], COLORS["no_hover"], width=14, pady=14,
        )
        self._no_btn.pack(side="left", padx=(0, 10))

        self._dk_btn = styled_button(
            btn_frame, "?  Don't Know (D)", lambda: self.app.answer_question(None),
            COLORS["dk_btn"], COLORS["dk_hover"],
            font=FONTS["btn_sm"], width=16, pady=14,
        )
        self._dk_btn.pack(side="left")

        separator(right)

        tk.Label(right, text="Think carefully — I might be able to guess\n"
                             "your classmate in just a few questions!",
                 font=FONTS["small"], fg=COLORS["text_dim"],
                 bg=COLORS["bg"], justify="left").pack(anchor="w")

        # Back button
        styled_button(right, "← Back to Menu", self.app.show_start,
                      COLORS["bg"], COLORS["surface2"],
                      fg=COLORS["text_dim"], font=FONTS["small"],
                      width=16, pady=4).pack(anchor="w", pady=(12, 0))

    def set_question(self, text: str, question_num: int,
                     candidates_remaining: int) -> None:
        """
        Update the displayed question and progress indicators.

        Parameters:
            text (str): The question text to display.
            question_num (int): Current question number (1-based).
            candidates_remaining (int): How many candidates are still possible.
        """
        self._question_var.set(text)
        self._counter_var.set(f"Question {question_num}")
        self._candidates_var.set(f"{candidates_remaining} possible")
        self._progress_var.set(min(question_num - 1, 10))


# ── Screen: Guess ─────────────────────────────────────────────────────────────

class GuessScreen(tk.Frame):
    """
    Displays the app's final guess with the person's photo and name.

    Asks the player to confirm whether the guess is correct.
    """

    def __init__(self, parent, app: ClassMindApp):
        """
        Parameters:
            parent: Tkinter parent widget.
            app (ClassMindApp): Reference to the root app.
        """
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self._photo_img = None
        self._genie_img = None
        self._name_var = tk.StringVar(value="")
        self._build()

    def _build(self) -> None:
        """Construct all widgets for the guess screen."""
        # Header
        header = tk.Frame(self, bg=COLORS["surface"], height=52)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="ClassMind  —  My Guess",
                 font=("Georgia", 15, "bold"), fg=COLORS["accent"],
                 bg=COLORS["surface"]).pack(side="left", padx=20, pady=12)

        # Body
        body = tk.Frame(self, bg=COLORS["bg"])
        body.pack(fill="both", expand=True)

        # Left: genie
        left = tk.Frame(body, bg=COLORS["surface"], width=260)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        genie_path = get_asset_path("assets/professor_genie.png")
        self._genie_img = load_genie_image(genie_path, size=(160, 160))
        tk.Label(left, image=self._genie_img, bg=COLORS["surface"]).pack(
            expand=True, pady=(40, 8))
        tk.Label(left, text="✨  I've got it!",
                 font=FONTS["body"], fg=COLORS["accent2"],
                 bg=COLORS["surface"]).pack(pady=(0, 40))

        # Right: guess reveal
        right = tk.Frame(body, bg=COLORS["bg"])
        right.pack(side="right", fill="both", expand=True, padx=50, pady=30)

        tk.Label(right, text="I think you're thinking of...",
                 font=FONTS["small"], fg=COLORS["text_dim"],
                 bg=COLORS["bg"]).pack(anchor="w", pady=(0, 12))

        # Photo
        self._photo_label = tk.Label(right, bg=COLORS["bg"])
        self._photo_label.pack(anchor="w", pady=(0, 12))

        # Name
        tk.Label(right, textvariable=self._name_var,
                 font=("Georgia", 26, "bold"), fg=COLORS["text"],
                 bg=COLORS["bg"]).pack(anchor="w")

        separator(right, pady=12)

        tk.Label(right, text="Am I right?",
                 font=FONTS["heading"], fg=COLORS["text_dim"],
                 bg=COLORS["bg"]).pack(anchor="w", pady=(0, 10))

        btn_frame = tk.Frame(right, bg=COLORS["bg"])
        btn_frame.pack(anchor="w")

        styled_button(
            btn_frame, "🎉  Yes, correct!",
            lambda: self.app.confirm_guess(True),
            COLORS["correct"], "#74c69d",
            width=16, pady=12,
        ).pack(side="left", padx=(0, 12))

        styled_button(
            btn_frame, "✗  No, wrong!",
            lambda: self.app.confirm_guess(False),
            COLORS["wrong"], "#e89080",
            width=14, pady=12,
        ).pack(side="left")

    def set_guess(self, person: Optional[dict]) -> None:
        """
        Populate the guess screen with a person's data.

        Parameters:
            person (dict or None): The guessed person dict, or None if no guess.
        """
        if person is None:
            self._name_var.set("I give up! 🤷")
            self._photo_img = None
            self._photo_label.config(image="")
            return

        self._name_var.set(person.get("name", "Unknown"))

        photo_path = get_asset_path(person.get("photo_path", ""))
        self._photo_img = load_person_result_image(photo_path, size=(200, 200))
        self._photo_label.config(image=self._photo_img)


# ── Screen: Wrong (Learning Mode) ────────────────────────────────────────────

class WrongScreen(tk.Frame):
    """
    Shown when the app's guess was incorrect.

    Prompts the player to reveal who they were thinking of and asks
    1–3 distinguishing attribute questions to improve future accuracy.
    The answers are saved back to the database.
    """

    def __init__(self, parent, app: ClassMindApp):
        """
        Parameters:
            parent: Tkinter parent widget.
            app (ClassMindApp): Reference to the root app.
        """
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self._wrong_guess: Optional[dict] = None
        self._correct_name_var = tk.StringVar()
        self._attr_checks: dict = {}
        self._build()

    def _build(self) -> None:
        """Construct the wrong-guess / learning mode screen."""
        # Header
        header = tk.Frame(self, bg=COLORS["surface"], height=52)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="ClassMind  —  Teach Me",
                 font=("Georgia", 15, "bold"), fg=COLORS["accent"],
                 bg=COLORS["surface"]).pack(side="left", padx=20, pady=12)

        # Scrollable body
        canvas = tk.Canvas(self, bg=COLORS["bg"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)

        self._inner = tk.Frame(canvas, bg=COLORS["bg"])
        self._canvas_window = canvas.create_window(
            (0, 0), window=self._inner, anchor="nw")

        def _on_resize(e):
            canvas.itemconfig(self._canvas_window, width=e.width)
        canvas.bind("<Configure>", _on_resize)

        self._inner.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        # Intro text
        pad = tk.Frame(self._inner, bg=COLORS["bg"])
        pad.pack(fill="x", padx=50, pady=30)

        tk.Label(pad, text="Oops! I was wrong. 😅",
                 font=FONTS["heading"], fg=COLORS["wrong"],
                 bg=COLORS["bg"]).pack(anchor="w")

        tk.Label(pad,
                 text="Help me learn so I can do better next time.\n"
                      "Tell me who you were thinking of:",
                 font=FONTS["body"], fg=COLORS["text_dim"],
                 bg=COLORS["bg"], justify="left").pack(anchor="w", pady=(8, 16))

        # Name input
        name_frame = tk.Frame(pad, bg=COLORS["bg"])
        name_frame.pack(anchor="w", pady=4)
        tk.Label(name_frame, text="Their name:",
                 font=FONTS["body"], fg=COLORS["text"],
                 bg=COLORS["bg"]).pack(side="left", padx=(0, 8))
        self._name_entry = tk.Entry(name_frame, textvariable=self._correct_name_var,
                                    font=FONTS["body"], width=26,
                                    bg=COLORS["surface2"], fg=COLORS["text"],
                                    insertbackground=COLORS["text"],
                                    relief="flat", highlightthickness=1,
                                    highlightcolor=COLORS["accent"],
                                    highlightbackground=COLORS["border"])
        self._name_entry.pack(side="left")

        separator(pad)

        tk.Label(pad,
                 text="Now answer a few questions about them so I remember:",
                 font=FONTS["body"], fg=COLORS["text"],
                 bg=COLORS["bg"]).pack(anchor="w", pady=(4, 12))

        # Attribute checkboxes (use the first 5 questions from the DB)
        self._checks_frame = tk.Frame(pad, bg=COLORS["bg"])
        self._checks_frame.pack(anchor="w", fill="x")

        separator(pad)

        btn_frame = tk.Frame(pad, bg=COLORS["bg"])
        btn_frame.pack(anchor="w", pady=8)

        styled_button(
            btn_frame, "💾  Save & Continue",
            self._on_save, COLORS["accent"], COLORS["accent2"],
            width=18, pady=10,
        ).pack(side="left", padx=(0, 12))

        styled_button(
            btn_frame, "Skip (don't save)", self._on_skip,
            COLORS["surface2"], COLORS["dk_hover"],
            font=FONTS["btn_sm"], width=16, pady=10,
        ).pack(side="left")

    def prepare(self, wrong_guess: Optional[dict]) -> None:
        """
        Reset the learning form with fresh attribute checkboxes.

        Parameters:
            wrong_guess (dict or None): The person that was incorrectly guessed.
        """
        self._wrong_guess = wrong_guess
        self._correct_name_var.set("")
        self._attr_checks.clear()

        # Destroy old checkboxes
        for widget in self._checks_frame.winfo_children():
            widget.destroy()

        questions = get_questions(self.app.db)
        shown = list(questions.items())[:6]  # Show up to 6 attributes

        for attr, q_text in shown:
            var = tk.BooleanVar(value=False)
            self._attr_checks[attr] = var
            cb = tk.Checkbutton(
                self._checks_frame,
                text=q_text,
                variable=var,
                font=FONTS["body"],
                fg=COLORS["text"], bg=COLORS["bg"],
                selectcolor=COLORS["surface2"],
                activeforeground=COLORS["accent2"],
                activebackground=COLORS["bg"],
                relief="flat", bd=0,
            )
            cb.pack(anchor="w", pady=3)

    def _on_save(self) -> None:
        """
        Collect name + attribute answers and delegate to the app's learning handler.
        Validates that a name was entered before saving.
        """
        name = self._correct_name_var.get().strip()
        if not name:
            messagebox.showwarning(
                "Name Required",
                "Please enter the person's name before saving.",
                parent=self,
            )
            return

        new_attrs = {attr: var.get() for attr, var in self._attr_checks.items()}
        self.app.finish_learning(name, new_attrs)

    def _on_skip(self) -> None:
        """Skip the learning step and return to the start screen."""
        self.app.finish_learning(None, {})


# ── Screen: Roster ────────────────────────────────────────────────────────────

class RosterScreen(tk.Frame):
    """
    Gallery/roster management screen.

    Displays all people in the database as thumbnail cards.
    Allows adding new people and removing existing ones.
    """

    def __init__(self, parent, app: ClassMindApp):
        """
        Parameters:
            parent: Tkinter parent widget.
            app (ClassMindApp): Reference to the root app.
        """
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self._thumb_images: list = []  # Keep refs to prevent GC
        self._build()

    def _build(self) -> None:
        """Construct the roster screen layout."""
        # Header
        header = tk.Frame(self, bg=COLORS["surface"], height=52)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="ClassMind  —  Manage Roster",
                 font=("Georgia", 15, "bold"), fg=COLORS["accent"],
                 bg=COLORS["surface"]).pack(side="left", padx=20, pady=12)

        btn_bar = tk.Frame(header, bg=COLORS["surface"])
        btn_bar.pack(side="right", padx=20)

        styled_button(btn_bar, "+ Add Person", self._add_person,
                      COLORS["accent"], COLORS["accent2"],
                      font=FONTS["btn_sm"], width=12, pady=6).pack(side="left", padx=4)

        styled_button(btn_bar, "← Back", self.app.show_start,
                      COLORS["surface2"], COLORS["dk_hover"],
                      font=FONTS["btn_sm"], width=8, pady=6).pack(side="left", padx=4)

        # Scrollable canvas for people cards
        frame = tk.Frame(self, bg=COLORS["bg"])
        frame.pack(fill="both", expand=True)

        self._canvas = tk.Canvas(frame, bg=COLORS["bg"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(frame, orient="vertical",
                                  command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self._canvas.pack(fill="both", expand=True)

        self._grid_frame = tk.Frame(self._canvas, bg=COLORS["bg"])
        self._canvas_win = self._canvas.create_window(
            (0, 0), window=self._grid_frame, anchor="nw")

        self._canvas.bind("<Configure>", self._on_canvas_resize)
        self._grid_frame.bind(
            "<Configure>",
            lambda e: self._canvas.configure(
                scrollregion=self._canvas.bbox("all")))

        # Mouse wheel scrolling
        self._canvas.bind_all("<MouseWheel>",
                              lambda e: self._canvas.yview_scroll(
                                  -1 * (e.delta // 120), "units"))

    def _on_canvas_resize(self, event) -> None:
        """Ensure the grid frame stretches to fill canvas width."""
        self._canvas.itemconfig(self._canvas_win, width=event.width)

    def on_show(self) -> None:
        """Refresh the roster grid whenever this screen is shown."""
        self._populate_grid()

    def _populate_grid(self) -> None:
        """
        Rebuild the people card grid from the current database.
        Destroys existing cards first.
        """
        for widget in self._grid_frame.winfo_children():
            widget.destroy()
        self._thumb_images.clear()

        people = get_people(self.app.db)

        if not people:
            tk.Label(self._grid_frame,
                     text="No people in the database yet.\nClick '+ Add Person' to start.",
                     font=FONTS["body"], fg=COLORS["text_dim"],
                     bg=COLORS["bg"], justify="center").pack(expand=True, pady=60)
            return

        cols = 4
        for idx, person in enumerate(people):
            row_num = idx // cols
            col_num = idx % cols
            card = self._make_card(person)
            card.grid(row=row_num, column=col_num,
                      padx=12, pady=12, sticky="n")

    def _make_card(self, person: dict) -> tk.Frame:
        """
        Create a single person card widget with thumbnail, name, and remove button.

        Parameters:
            person (dict): Person dict from the database.

        Returns:
            tk.Frame: The assembled card frame.
        """
        card = tk.Frame(self._grid_frame, bg=COLORS["surface"],
                        relief="flat", bd=0, width=160)

        name = person.get("name", "Unknown")
        photo_path = get_asset_path(person.get("photo_path", ""))

        thumb = load_thumbnail(photo_path, size=(140, 140))
        self._thumb_images.append(thumb)

        tk.Label(card, image=thumb, bg=COLORS["surface"]).pack(
            padx=10, pady=(12, 4))
        tk.Label(card, text=name, font=FONTS["small"],
                 fg=COLORS["text"], bg=COLORS["surface"],
                 wraplength=140, justify="center").pack(pady=4)

        remove_btn = tk.Button(
            card, text="✕ Remove",
            command=lambda n=name: self._remove_person(n),
            bg=COLORS["surface2"], fg=COLORS["text_dim"],
            activebackground=COLORS["no_btn"],
            activeforeground="#ffffff",
            font=("Helvetica", 10), relief="flat",
            cursor="hand2", pady=4, bd=0, highlightthickness=0,
        )
        remove_btn.pack(fill="x", padx=10, pady=(0, 10))

        return card

    def _add_person(self) -> None:
        """
        Open a simple dialog to collect name and photo path for a new person.
        Adds the person to the database and refreshes the grid.
        """
        dialog = AddPersonDialog(self, self.app.db)
        self.wait_window(dialog)

        if dialog.result:
            name, photo_path, attrs = dialog.result
            add_person(self.app.db, name, photo_path, attrs)
            save_database(self.app.db)
            self._populate_grid()

    def _remove_person(self, name: str) -> None:
        """
        Confirm and remove a person from the database.

        Parameters:
            name (str): Name of the person to remove.
        """
        confirmed = messagebox.askyesno(
            "Remove Person",
            f"Remove '{name}' from the database?",
            parent=self,
        )
        if confirmed:
            remove_person(self.app.db, name)
            save_database(self.app.db)
            self._populate_grid()


# ── Dialog: Add Person ────────────────────────────────────────────────────────

class AddPersonDialog(tk.Toplevel):
    """
    Modal dialog for adding a new person to the class roster.

    Collects name, optional photo path, and attribute checkboxes.
    Sets self.result to (name, photo_path, attributes) on save,
    or None if cancelled.
    """

    def __init__(self, parent, db: dict):
        """
        Parameters:
            parent: Tkinter parent widget.
            db (dict): Full database dict (to read available attributes).
        """
        super().__init__(parent)
        self.title("Add New Person")
        self.configure(bg=COLORS["bg"])
        self.resizable(False, False)
        self.result = None

        self._db = db
        self._name_var = tk.StringVar()
        self._photo_var = tk.StringVar()
        self._attr_vars: dict = {}

        self._build()
        self.grab_set()
        self.update_idletasks()
        pw = parent.winfo_rootx() + parent.winfo_width() // 2 - 240
        ph = parent.winfo_rooty() + parent.winfo_height() // 2 - 300
        self.geometry(f"480x580+{pw}+{ph}")

    def _build(self) -> None:
        """Construct the add-person dialog layout."""
        pad = tk.Frame(self, bg=COLORS["bg"])
        pad.pack(fill="both", expand=True, padx=28, pady=20)

        tk.Label(pad, text="Add New Person",
                 font=FONTS["heading"], fg=COLORS["accent"],
                 bg=COLORS["bg"]).pack(anchor="w", pady=(0, 14))

        # Name
        self._add_field(pad, "Full Name *", self._name_var)

        # Photo path
        self._add_field(pad, "Photo path (e.g. assets/people/name.jpg)",
                        self._photo_var,
                        placeholder="Leave blank if not available")

        separator(pad)

        tk.Label(pad, text="Attributes (check all that apply):",
                 font=FONTS["body"], fg=COLORS["text"],
                 bg=COLORS["bg"]).pack(anchor="w", pady=(4, 8))

        # Attribute checkboxes
        attrs_frame = tk.Frame(pad, bg=COLORS["bg"])
        attrs_frame.pack(anchor="w", fill="x")

        questions = get_questions(self._db)
        for attr, q_text in questions.items():
            var = tk.BooleanVar(value=False)
            self._attr_vars[attr] = var
            tk.Checkbutton(
                attrs_frame, text=q_text, variable=var,
                font=FONTS["small"], fg=COLORS["text"],
                bg=COLORS["bg"], selectcolor=COLORS["surface2"],
                activeforeground=COLORS["accent2"],
                activebackground=COLORS["bg"],
                relief="flat", bd=0,
            ).pack(anchor="w", pady=2)

        separator(pad)

        btn_frame = tk.Frame(pad, bg=COLORS["bg"])
        btn_frame.pack(anchor="w", pady=6)

        styled_button(btn_frame, "Add Person", self._on_save,
                      COLORS["accent"], COLORS["accent2"],
                      width=12, pady=8).pack(side="left", padx=(0, 10))
        styled_button(btn_frame, "Cancel", self.destroy,
                      COLORS["surface2"], COLORS["dk_hover"],
                      width=10, pady=8).pack(side="left")

    def _add_field(self, parent, label: str,
                   var: tk.StringVar, placeholder: str = "") -> None:
        """
        Add a labeled text entry field to the given parent.

        Parameters:
            parent: Tkinter parent widget.
            label (str): Field label text.
            var (tk.StringVar): Variable bound to the entry.
            placeholder (str): Hint text shown below the field.
        """
        tk.Label(parent, text=label, font=FONTS["small"],
                 fg=COLORS["text_dim"], bg=COLORS["bg"]).pack(
            anchor="w", pady=(8, 2))
        entry = tk.Entry(parent, textvariable=var,
                         font=FONTS["body"], width=38,
                         bg=COLORS["surface2"], fg=COLORS["text"],
                         insertbackground=COLORS["text"],
                         relief="flat", highlightthickness=1,
                         highlightcolor=COLORS["accent"],
                         highlightbackground=COLORS["border"])
        entry.pack(anchor="w")
        if placeholder:
            tk.Label(parent, text=placeholder, font=("Helvetica", 10, "italic"),
                     fg=COLORS["text_dim"], bg=COLORS["bg"]).pack(anchor="w")

    def _on_save(self) -> None:
        """
        Validate inputs and store result before closing.
        Shows a warning if the name field is empty.
        """
        name = self._name_var.get().strip()
        if not name:
            messagebox.showwarning("Name Required",
                                   "Please enter the person's name.",
                                   parent=self)
            return

        photo = self._photo_var.get().strip()
        attrs = {attr: var.get() for attr, var in self._attr_vars.items()}
        self.result = (name, photo, attrs)
        self.destroy()


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    """
    Launch the ClassMind application.

    Checks for Pillow availability, initializes the Tk root window,
    and starts the main event loop.
    """
    if not check_pil_available():
        print("[ClassMind] Pillow not found. Images will use basic placeholders.")
        print("            Install with: pip install Pillow")

    app = ClassMindApp()
    app.mainloop()


if __name__ == "__main__":
    main()
