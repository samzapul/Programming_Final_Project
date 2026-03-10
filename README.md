# ClassMind 🎩✨
### An Akinator-style class guesser — think of a classmate, I'll figure it out.

---

## Overview

ClassMind is a desktop guessing game built in Python (Tkinter) for Programming II.  
Think of anyone in your class. ClassMind asks a series of Yes/No questions and
tries to identify who you're thinking of in **~5–10 questions** using information
entropy to pick the most useful question each round.

If it's wrong, it enters **Learning Mode** — you tell it who you meant and it
updates its database so it improves next time.

---

## Requirements

| Dependency | Purpose              | Install                    |
|------------|----------------------|----------------------------|
| Python 3.9+| Language             | https://python.org         |
| Pillow     | Image loading/resize | `pip install Pillow`       |
| tkinter    | GUI (stdlib)         | Included with Python       |

> **Pillow is optional but recommended.** Without it, images show as gray placeholders.

---

## How to Run

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/classmind.git
cd classmind

# 2. (Recommended) Create a virtual environment
python -m venv venv
source venv/bin/activate      # macOS/Linux
venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install Pillow

# 4. Run the app
python main.py
```

**In PyCharm:** Right-click `main.py` → Run 'main'

---

## How to Add Photos

1. Save each photo as a `.jpg` or `.png` file.
2. Place it in the `assets/people/` folder.
3. Name it consistently, e.g. `alex_rivera.jpg`.
4. In `data/people.json`, set `"photo_path": "assets/people/alex_rivera.jpg"`.

**Professor/Genie image:**  
Replace `assets/professor_genie.png` with your professor's photo.  
The app will display it with a circular crop and glowing ring effect.

---

## Adding Your Class

Edit `data/people.json` to include your actual classmates.  
Each person entry looks like:

```json
{
  "name": "Alex Rivera",
  "photo_path": "assets/people/alex_rivera.jpg",
  "attributes": {
    "wears_glasses": true,
    "has_beard": false,
    "has_long_hair": false,
    "often_sits_front": true,
    "wears_hats": false,
    "has_curly_hair": false,
    "tall": true,
    "often_wears_hoodie": true,
    "has_tattoos": false,
    "plays_sports": true
  }
}
```

You can also add/remove people from inside the app using the **Manage Roster** screen.

---

## How the Guessing Logic Works

ClassMind uses a **binary entropy approach** (similar to 20 Questions / Akinator):

1. **All classmates start as candidates.**
2. Each round, ClassMind evaluates every unanswered attribute and asks:
   > *"If I ask this question, how evenly does it split the remaining candidates?"*
3. It picks the attribute with the **highest information gain** — the one closest
   to splitting the pool 50/50 (maximum uncertainty → maximum information from the answer).
4. Your answer filters the pool:
   - **Yes** → keep only people who have that attribute
   - **No** → keep only people who don't
   - **Don't Know** → pool unchanged
5. This repeats until either:
   - Only **1 candidate remains** → ClassMind guesses them
   - **10 questions** have been asked → ClassMind guesses the best remaining candidate
6. If wrong → **Learning Mode**: you enter the correct name + check their attributes.
   The database is updated and saved.

**Why entropy?**  
Asking "Does this person wear glasses?" when only 1 of 20 people wears glasses is
inefficient — a "No" barely narrows things down. Entropy selects questions that
give the most information regardless of the answer.

---

## File Structure

```
classmind/
├── main.py                 # Entry point (run this)
├── README.md
├── requirements.txt
├── data/
│   └── people.json         # Class database (people + questions)
├── assets/
│   ├── professor_genie.png # Professor face image
│   └── people/             # Individual classmate photos
│       ├── alex_rivera.jpg
│       └── ...
└── src/
    ├── app.py              # Main GUI application (all screens)
    ├── data_manager.py     # JSON load/save + person CRUD
    ├── guesser.py          # Entropy engine + GameState
    └── image_utils.py      # Image loading + placeholders
```

---

## Keyboard Shortcuts

| Key     | Action              |
|---------|---------------------|
| `Y`     | Answer Yes          |
| `N`     | Answer No           |
| `D`     | Answer Don't Know   |
| `Esc`   | Return to main menu |

---

## Screens

| Screen          | Description                                              |
|-----------------|----------------------------------------------------------|
| **Start**       | Title screen with Play and Manage Roster buttons         |
| **Question**    | Displays current question with Yes/No/Don't Know buttons |
| **Guess**       | Reveals ClassMind's guess with photo + confirm buttons   |
| **Wrong**       | Learning mode — enter correct name + attributes          |
| **Roster**      | Gallery of all people; add/remove support                |

---

## Error Handling

| Scenario                      | Behavior                                         |
|-------------------------------|--------------------------------------------------|
| `people.json` missing         | Starts with empty database                       |
| Corrupt JSON                  | Falls back to empty database; prints warning     |
| Photo file missing            | Shows gray placeholder with person icon          |
| Pillow not installed          | Falls back to basic Tkinter image loading        |
| Fewer than 2 people in DB     | Warns user before starting a game                |

---

## Professor Requirements Checklist

- [x] Written entirely in Python
- [x] Organized into multiple functions
- [x] Every function has a docstring (purpose, parameters, returns)
- [x] Uses dictionaries and lists extensively
- [x] Runs without errors
- [x] `try/except` for JSON loading, image loading, corrupt data
- [x] Meaningful variable/function names, modular design
- [x] Sample `people.json` included

---

## Next Steps / Future Improvements

- [ ] Add a confidence percentage display during questioning
- [ ] Export/import roster as CSV
- [ ] Add audio feedback (correct/wrong sounds)
- [ ] Support more attribute types (numeric: height, age)
- [ ] Network multiplayer: one player picks, another's app guesses
