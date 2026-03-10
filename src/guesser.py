"""
guesser.py
----------
Core Akinator-style guessing logic.

Uses an information-entropy approach to select the next best yes/no question,
filters the candidate pool based on answers, and makes a final guess when
confident enough.
"""

import math
from typing import Optional


# ── Entropy helpers ────────────────────────────────────────────────────────────

def compute_entropy(probability: float) -> float:
    """
    Compute binary Shannon entropy for a given probability.

    H(p) = -p*log2(p) - (1-p)*log2(1-p)

    Parameters:
        probability (float): Probability of the 'true' outcome (0.0–1.0).

    Returns:
        float: Entropy value between 0.0 and 1.0.
    """
    if probability <= 0.0 or probability >= 1.0:
        return 0.0
    return -(probability * math.log2(probability) +
             (1 - probability) * math.log2(1 - probability))


def information_gain(candidates: list, attribute: str) -> float:
    """
    Compute the information gain of asking a question about a given attribute
    over the current candidate pool.

    A higher value means this attribute splits the candidates more evenly
    (i.e., is more informative).

    Parameters:
        candidates (list): List of person dicts currently in the pool.
        attribute (str): The attribute key to evaluate.

    Returns:
        float: Information gain value (0.0–1.0).
    """
    total = len(candidates)
    if total == 0:
        return 0.0

    true_count = sum(
        1 for p in candidates if p.get("attributes", {}).get(attribute, False)
    )
    probability = true_count / total
    return compute_entropy(probability)


# ── Candidate filtering ────────────────────────────────────────────────────────

def filter_candidates(candidates: list, attribute: str, answer: bool) -> list:
    """
    Remove people from the candidate pool who do not match the given answer.

    Parameters:
        candidates (list): Current list of person dicts.
        attribute (str): The attribute key just answered.
        answer (bool): True for 'Yes', False for 'No'.

    Returns:
        list: Filtered list of person dicts that match the answer.
    """
    return [
        p for p in candidates
        if p.get("attributes", {}).get(attribute, False) == answer
    ]


def filter_with_unknown(candidates: list, attribute: str, answer: Optional[bool]) -> list:
    """
    Filter candidates, allowing for an 'I don't know' (None) answer
    which leaves the pool unchanged.

    Parameters:
        candidates (list): Current list of person dicts.
        attribute (str): The attribute key just answered.
        answer (bool or None): True/'Yes', False/'No', None/'Don't know'.

    Returns:
        list: Filtered (or unchanged) list of person dicts.
    """
    if answer is None:
        return candidates
    return filter_candidates(candidates, attribute, answer)


# ── Question selection ─────────────────────────────────────────────────────────

def pick_best_question(candidates: list, questions: dict, asked: list) -> Optional[str]:
    """
    Select the attribute key whose yes/no question provides the most
    information gain over the current candidate pool.

    Skips attributes that have already been asked.

    Parameters:
        candidates (list): Current list of candidate person dicts.
        questions (dict): {attribute_key: question_text} mapping.
        asked (list): List of attribute keys already asked this game.

    Returns:
        str or None: The attribute key of the best next question,
                     or None if no questions remain.
    """
    if not candidates or not questions:
        return None

    best_attr = None
    best_gain = -1.0

    for attr in questions:
        if attr in asked:
            continue
        gain = information_gain(candidates, attr)
        if gain > best_gain:
            best_gain = gain
            best_attr = attr

    return best_attr


def get_question_text(questions: dict, attribute: str) -> str:
    """
    Retrieve the human-readable question text for an attribute key.

    Parameters:
        questions (dict): {attribute_key: question_text} mapping.
        attribute (str): The attribute key to look up.

    Returns:
        str: The question text, or a generic fallback string.
    """
    return questions.get(attribute, f"Does this person have '{attribute}'?")


# ── Game state ─────────────────────────────────────────────────────────────────

class GameState:
    """
    Tracks the state of a single guessing game session.

    Attributes:
        candidates (list): People still in contention.
        asked (list): Attribute keys already asked.
        answers (dict): {attribute_key: bool/None} for answers given so far.
        question_limit (int): Max questions before forcing a guess.
        guess_threshold (int): Candidate count at which to make a guess.
    """

    def __init__(self, all_people: list, question_limit: int = 10,
                 guess_threshold: int = 1):
        """
        Initialize a new game session.

        Parameters:
            all_people (list): Full list of person dicts from the database.
            question_limit (int): Stop asking and guess after this many questions.
            guess_threshold (int): Make a guess when candidates ≤ this number.
        """
        self.candidates = list(all_people)
        self.asked: list = []
        self.answers: dict = {}
        self.question_limit = question_limit
        self.guess_threshold = guess_threshold

    def apply_answer(self, attribute: str, answer: Optional[bool]) -> None:
        """
        Record an answer and filter the candidate pool accordingly.

        Parameters:
            attribute (str): The attribute key that was answered.
            answer (bool or None): True for Yes, False for No, None for unknown.
        """
        self.asked.append(attribute)
        self.answers[attribute] = answer
        self.candidates = filter_with_unknown(self.candidates, attribute, answer)

    def should_guess(self) -> bool:
        """
        Determine whether the game should now make a final guess.

        Returns True when:
        - The candidate pool is at or below the guess threshold, OR
        - The question limit has been reached, OR
        - There are no more questions to ask.

        Returns:
            bool: True if it's time to guess.
        """
        if len(self.candidates) <= self.guess_threshold:
            return True
        if len(self.asked) >= self.question_limit:
            return True
        return False

    def best_guess(self) -> Optional[dict]:
        """
        Return the single best candidate as the game's guess.

        If multiple candidates remain, returns the first (arbitrary).
        If no candidates remain, returns None.

        Returns:
            dict or None: The guessed person dict, or None.
        """
        if not self.candidates:
            return None
        return self.candidates[0]

    def questions_asked(self) -> int:
        """
        Return the number of questions asked so far.

        Returns:
            int: Count of attributes already asked.
        """
        return len(self.asked)

    def candidates_remaining(self) -> int:
        """
        Return the current size of the candidate pool.

        Returns:
            int: Number of people still in contention.
        """
        return len(self.candidates)

    def reset(self, all_people: list) -> None:
        """
        Reset the game state for a new round using the provided people list.

        Parameters:
            all_people (list): Fresh list of person dicts.
        """
        self.candidates = list(all_people)
        self.asked = []
        self.answers = {}
