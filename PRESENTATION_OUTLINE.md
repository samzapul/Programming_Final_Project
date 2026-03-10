# ClassMind — 10-Minute Presentation Outline

---

## Slide 1 — Title (0:00–0:30) | **Member A**

**"ClassMind: An Akinator-Style Class Guesser"**

- Programming II Final Project
- Team: [Member A], [Member B], [Member C]
- Quick hook: *"Think of anyone in this room. Our app will guess them in under 10 questions."*

---

## Slide 2 — What Is It & Why? (0:30–1:30) | **Member A**

**Topic + Motivation**

- Akinator (akinator.com) guesses any real or fictional character using yes/no questions
- We built a **classroom-specific version** — seeded with people from this class
- Why this project?
  - Practical application of **data structures** (dictionaries, lists)
  - Real-world use of **logic / decision-making algorithms**
  - Fun, interactive demo for class
  - Demonstrates everything from Programming II: functions, error handling, file I/O, OOP

---

## Slide 3 — Architecture & Tech (1:30–2:30) | **Member B**

**How It's Built**

- 100% Python — `tkinter` for GUI, `Pillow` for images, `json` for storage
- **4 modules:**
  | File | Purpose |
  |------|---------|
  | `main.py` | Entry point |
  | `app.py` | All 5 screens (Tkinter) |
  | `data_manager.py` | JSON load/save/CRUD |
  | `guesser.py` | Entropy algorithm + GameState |
  | `image_utils.py` | Photo loading + placeholders |

- **Data stored as JSON:** list of people, each with name, photo path, attributes dict

---

## Slide 4 — The Algorithm (2:30–4:00) | **Member B**

**How ClassMind Guesses**

1. All classmates start as **candidates**
2. Each round → pick the question with highest **information gain** (binary entropy)
   - Formula: `H(p) = -p·log₂(p) - (1-p)·log₂(1-p)`
   - Best question = one closest to splitting pool **50/50**
3. Your Yes/No answer filters the pool
4. Repeat until 1 candidate or 10 questions
5. **Learning mode:** if wrong → collect correct name + attributes → save to JSON

**Why this matters:**  
Naive random question order → 10+ questions for 8 people  
Entropy order → often guesses correctly in **3–5 questions**

---

## Slide 5 — Demo (4:00–7:00) | **Member C**

**Live Demo**

Walk through:
1. Launch app → Start screen with Professor Genie image
2. Click Play → Think of a classmate
3. Answer 3–5 questions
4. ClassMind guesses → show photo reveal screen
5. Click "No, wrong" → show Learning Mode
6. Open Manage Roster → show thumbnails, add/remove a person
7. Keyboard shortcuts: Y / N / D / Esc

**Backup:** If live demo fails, show screenshots pre-loaded in slides.

---

## Slide 6 — Challenges & Solutions (7:00–8:00) | **Member A + B**

| Challenge | Solution |
|-----------|----------|
| Images missing/corrupt at runtime | `try/except` in `image_utils.py`; graceful placeholder fallback |
| JSON database could be corrupted | `try/except` + validation on load; empty DB fallback |
| Choosing the right question order | Implemented binary Shannon entropy for info gain |
| Tkinter images getting garbage-collected | Stored all `PhotoImage` refs in instance variables |
| Game doesn't narrow fast enough | Tuned `guess_threshold` and entropy selection |

---

## Slide 7 — Comparison to Akinator (8:00–9:00) | **Member C**

**ClassMind vs. Akinator**

| Feature | Akinator | ClassMind |
|---------|----------|-----------|
| Scope | Millions of characters | Our class only |
| Algorithm | Probabilistic neural net | Binary entropy filtering |
| Learning | Crowdsourced from millions | Single-session + JSON update |
| Platform | Web / mobile app | Desktop Python (PyCharm) |
| Images | Stock photos | Real classmate photos |
| Genie | Cartoon character | Professor's face 😄 |

**Key difference:** Akinator uses probability weights; we use strict boolean filtering.  
Akinator handles "maybe" answers probabilistically — we treat "Don't Know" as no filter.

---

## Slide 8 — Next Steps (9:00–9:30) | **Member B**

**What We'd Add With More Time**

- Confidence percentage display during questioning
- More attributes per person (hair color, clothing style, etc.)
- CSV import for the whole class roster at once
- Probabilistic scoring instead of hard boolean filters (closer to real Akinator)
- Audio feedback (correct guess fanfare, wrong buzz)
- Multiplayer: one student picks, the other's device guesses

---

## Slide 9 — Q&A (9:30–10:00) | **All Members**

**Questions?**

- *"How do you add photos?"* → Drop jpg/png into `assets/people/`, update `people.json`
- *"What if the photo is missing?"* → Gray placeholder shown, game still works
- *"What happens if nobody matches?"* → Guesses the first remaining candidate
- *"Can we add more people?"* → Yes, via Manage Roster screen in-app or by editing JSON

---

## Speaking Notes

**Member A** covers: Title, Why, Error handling challenge  
**Member B** covers: Architecture, Algorithm, Next Steps, One challenge  
**Member C** covers: Demo (has the laptop), Comparison  

**Rehearsal tip:** Do a full run-through with the demo twice before presenting.  
Have the JSON pre-loaded with your actual classmates' data.
