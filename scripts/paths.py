"""Where things live.

KIT  = this folder: the shared WoW Adventure Journal kit (scripts, add-on, docs, page). Same for everyone.
ROOT = your own journal (default: <kit>/journal): characters, companions, entries, screenshots, settings.
       Personal, never shared; it has its own git history. Override with the WOWJ_DATA environment variable.
"""
import os

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.abspath(os.environ.get("WOWJ_DATA") or os.path.join(KIT, "journal"))
ADDON = "AdventureJournalChronicle"        # the add-on's folder name and saved file name
ADDON_DB = "AdventureJournalChronicleDB"   # its saved variable
OLD_ADDONS = [("AdventureChronicle", "AdventureChronicleDB"),  # earlier names, newest first (2026-11-29)
              ("KyuzoChronicle", "KyuzoChronicleDB")]


def kit(*p):
    return os.path.join(KIT, *p)


def journal(*p):
    return os.path.join(ROOT, *p)
