"""Where things live.

KIT  = this folder: the shared WoW Adventure Journal kit (scripts, add-on, docs, page). Same for everyone.
ROOT = your own journal (default: <kit>/journal): characters, companions, entries, screenshots, settings.
       Personal, never shared; it has its own git history. Override with the WOWJ_DATA environment variable.
"""
import os

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.abspath(os.environ.get("WOWJ_DATA") or os.path.join(KIT, "journal"))
ADDON = "AdventureChronicle"          # the add-on's folder name and saved file name
ADDON_DB = "AdventureChronicleDB"     # its saved variable
OLD_ADDON, OLD_ADDON_DB = "KyuzoChronicle", "KyuzoChronicleDB"  # before the rename (2026-11-29)


def kit(*p):
    return os.path.join(KIT, *p)


def journal(*p):
    return os.path.join(ROOT, *p)
