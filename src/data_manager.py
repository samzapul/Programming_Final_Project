"""
data_manager.py
---------------
Handles all reading, writing, and validation of the people.json database.

Provides functions for loading, saving, updating, and querying the people
and questions data structures used by the Akinator-style guessing game.
"""

import json
import os
from typing import Optional


# ── Path helpers ──────────────────────────────────────────────────────────────

def get_data_path() -> str:
    """
    Return the absolute path to people.json relative to this file's location.

    Returns:
        str: Absolute path to data/people.json.
    """
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, "data", "people.json")


def get_asset_path(relative_path: str) -> str:
    """
    Convert a relative asset path stored in the JSON to an absolute path.

    Parameters:
        relative_path (str): Path like 'assets/people/photo.jpg'.

    Returns:
        str: Absolute filesystem path.
    """
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, relative_path)


# ── Load / Save ───────────────────────────────────────────────────────────────

def load_database() -> dict:
    """
    Load and validate the people.json database from disk.

    Returns a dict with keys 'people' (list) and 'questions' (dict).
    Falls back to an empty database structure on any error.

    Returns:
        dict: {'people': [...], 'questions': {...}}
    """
    path = get_data_path()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Validate top-level keys
        if "people" not in data or "questions" not in data:
            raise ValueError("Database missing required keys 'people' or 'questions'.")

        # Validate each person entry
        validated_people = []
        for person in data["people"]:
            if not isinstance(person, dict):
                continue
            if "name" not in person or "attributes" not in person:
                continue
            person.setdefault("photo_path", "")
            if not isinstance(person["attributes"], dict):
                person["attributes"] = {}
            validated_people.append(person)

        data["people"] = validated_people
        return data

    except FileNotFoundError:
        print(f"[DataManager] Database not found at '{path}'. Using empty database.")
        return _empty_database()
    except json.JSONDecodeError as e:
        print(f"[DataManager] JSON parse error: {e}. Using empty database.")
        return _empty_database()
    except Exception as e:
        print(f"[DataManager] Unexpected error loading database: {e}. Using empty database.")
        return _empty_database()


def save_database(data: dict) -> bool:
    """
    Save the in-memory database dict back to people.json.

    Parameters:
        data (dict): The full database dict {'people': [...], 'questions': {...}}.

    Returns:
        bool: True if save succeeded, False otherwise.
    """
    path = get_data_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except PermissionError as e:
        print(f"[DataManager] Permission denied saving database: {e}")
        return False
    except Exception as e:
        print(f"[DataManager] Error saving database: {e}")
        return False


def _empty_database() -> dict:
    """
    Return a minimal empty database structure.

    Returns:
        dict: {'people': [], 'questions': {}}
    """
    return {"people": [], "questions": {}}


# ── Person helpers ─────────────────────────────────────────────────────────────

def get_people(data: dict) -> list:
    """
    Return the list of person dicts from the database.

    Parameters:
        data (dict): Full database dict.

    Returns:
        list: List of person dicts.
    """
    return data.get("people", [])


def get_questions(data: dict) -> dict:
    """
    Return the attribute→question-text mapping from the database.

    Parameters:
        data (dict): Full database dict.

    Returns:
        dict: {attribute_key: question_string, ...}
    """
    return data.get("questions", {})


def find_person_by_name(data: dict, name: str) -> Optional[dict]:
    """
    Find and return a person dict by exact name match (case-insensitive).

    Parameters:
        data (dict): Full database dict.
        name (str): The person's name to search for.

    Returns:
        dict or None: The person dict if found, otherwise None.
    """
    name_lower = name.strip().lower()
    for person in get_people(data):
        if person.get("name", "").lower() == name_lower:
            return person
    return None


def add_person(data: dict, name: str, photo_path: str, attributes: dict) -> dict:
    """
    Add a new person to the in-memory database (does not save to disk).

    Parameters:
        data (dict): Full database dict to modify in place.
        name (str): The person's display name.
        photo_path (str): Relative path to their photo asset.
        attributes (dict): {attribute_key: bool, ...}

    Returns:
        dict: The newly created person dict.
    """
    person = {
        "name": name.strip(),
        "photo_path": photo_path.strip(),
        "attributes": {k: bool(v) for k, v in attributes.items()},
    }
    data["people"].append(person)
    return person


def remove_person(data: dict, name: str) -> bool:
    """
    Remove a person from the in-memory database by name (case-insensitive).

    Parameters:
        data (dict): Full database dict to modify in place.
        name (str): Name of the person to remove.

    Returns:
        bool: True if someone was removed, False if not found.
    """
    original_len = len(data["people"])
    data["people"] = [
        p for p in data["people"]
        if p.get("name", "").lower() != name.strip().lower()
    ]
    return len(data["people"]) < original_len


def update_person_attributes(data: dict, name: str, new_attributes: dict) -> bool:
    """
    Merge new attribute key/value pairs into an existing person's attributes.

    Parameters:
        data (dict): Full database dict.
        name (str): Name of the person to update.
        new_attributes (dict): Attribute keys and their new bool values.

    Returns:
        bool: True if the person was found and updated, False otherwise.
    """
    person = find_person_by_name(data, name)
    if person is None:
        return False
    person["attributes"].update({k: bool(v) for k, v in new_attributes.items()})
    return True


def add_question(data: dict, attribute_key: str, question_text: str) -> None:
    """
    Add or update a question entry in the questions dict.

    Parameters:
        data (dict): Full database dict.
        attribute_key (str): The attribute key (e.g. 'wears_glasses').
        question_text (str): The human-readable yes/no question.
    """
    data["questions"][attribute_key] = question_text.strip()


def photo_exists(person: dict) -> bool:
    """
    Check whether the photo file referenced by a person actually exists on disk.

    Parameters:
        person (dict): A person dict with optional 'photo_path' key.

    Returns:
        bool: True if the file exists, False otherwise.
    """
    path = person.get("photo_path", "")
    if not path:
        return False
    abs_path = get_asset_path(path)
    return os.path.isfile(abs_path)
