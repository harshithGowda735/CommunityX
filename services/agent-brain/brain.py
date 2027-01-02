import os
import re
import uuid
from typing import Any

import httpx
from voqalize.sdk import Brain, SpeechChunk, SpeechEnd, SpeechStart, serve
from voqalize.sdk.wire import AckConfig, Config, IdleConfig, RedialConfig, SttConfig, TtsConfig

from intents import parse_everyday_intent
from llm_router import route_with_groq
from session_store import SessionStateStore

SENSITIVE_KEYWORDS = ("otp", "password", "pin", "cvv", "bank account", "upi", "aadhaar", "pan card")

_VALID_MEMORY_CATEGORIES = {
    "preference",
    "daily_routine",
    "family_relationship",
    "important_date",
    "personal_context",
    "frequent_topic",
}


def _normalize_memory_category(raw: str | None) -> str:
    val = (raw or "").strip().lower().replace(" ", "_")
    if val in _VALID_MEMORY_CATEGORIES:
        return val
    if "routine" in val or "daily" in val or "habit" in val:
        return "daily_routine"
    if "family" in val or "relation" in val or "son" in val or "daughter" in val:
        return "family_relationship"
    if "date" in val or "birthday" in val or "anniversary" in val:
        return "important_date"
    if "topic" in val:
        return "frequent_topic"
    if "context" in val or "personal" in val:
        return "personal_context"
    return "preference"


def extract_explicit_fare_inr(text: str) -> int | None:
    """Extract a single unambiguous positive INR integer spoken by Maa.

    Returns None when no number or multiple conflicting numbers appear, so Sakhie
    never guesses or reads back a wrong fare.
    """
    if not text:
        return None
    matches = re.findall(r"(?:₹\s*|rs\.?\s*|inr\s*)?(\d{1,5})\b", text.lower())
    nums = [int(m) for m in matches if 1 <= int(m) <= 50000]
    unique = set(nums)
    if len(unique) == 1:
        return next(iter(unique))
    return None


def travel_phrase(key: str, lang: str, **kwargs: Any) -> str:
    """Return a concise Uber travel response strictly in Maa's selected language."""
    dest = kwargs.get("dest") or "the temple"
    fare = kwargs.get("fare")
    phrases: dict[str, dict[str, str]] = {
        "ask_temple": {
            "kn-IN": "ಸರಿ ಅಮ್ಮ, ಯಾವ ದೇವಸ್ಥಾನಕ್ಕೆ ಹೋಗಬೇಕು?",
            "hi-IN": "ठीक है माँ, आप किस मंदिर जाना चाहती हैं?",
            "en-IN": "Okay Maa. Which temple would you like to visit?",
        },
        "opening_uber_check_fare": {
            "kn-IN": f"ಅಮ್ಮ, {dest} ಸಿಕ್ಕಿದೆ. Uber ತೆರೆಯುತ್ತಿದ್ದೇನೆ. ದಯವಿಟ್ಟು Uber ನಲ್ಲಿ ತೋರಿಸುವ ಆಟೋ ದರ ನೋಡಿ ನನಗೆ ಹೇಳಿ.",
            "hi-IN": f"माँ, {dest} मिल गया। मैं Uber खोल रही हूँ। कृपया Uber में दिखने वाला ऑटो किराया देखकर मुझे बताइए।",
            "en-IN": f"Maa, I found {dest}. Opening Uber with your current location as pickup. Please check the auto fare displayed in Uber and tell me when you can see it.",
        },
        "opening_uber_short": {
            "kn-IN": "ಅಮ್ಮ, Uber ನಲ್ಲಿ ತೋರಿಸುವ ಆಟೋ ದರ ನೋಡಿ ನನಗೆ ಹೇಳಿ.",
            "hi-IN": "माँ, कृपया Uber में दिखने वाला ऑटो किराया देखकर मुझे बताइए।",
            "en-IN": "Maa, please check the auto fare displayed in Uber. Tell me when you can see it.",
        },
        "ask_fare_again": {
            "kn-IN": "ಕ್ಷಮಿಸಿ ಅಮ್ಮ, ನಿಖರವಾದ ರೂಪಾಯಿ ದರ ಕೇಳಿಸಲಿಲ್ಲ. Uber ನಲ್ಲಿ ಎಷ್ಟು ರೂಪಾಯಿ ತೋರಿಸುತ್ತಿದೆ?",
            "hi-IN": "माफ़ कीजिए माँ, सही रुपये की रकम समझ नहीं आई। Uber में कितने रुपये दिखा रहा है?",
            "en-IN": "Sorry Maa, I could not catch the exact rupee amount. How many rupees is Uber showing?",
        },
        "confirm_fare": {
            "kn-IN": f"ಸರಿ ಅಮ್ಮ, ನೀವು ಹೇಳಿದ Uber ದರ ₹{fare}. ಮುಂದುವರಿಯೋಣವೇ?",
            "hi-IN": f"ठीक है माँ, आपने Uber में किराया ₹{fare} बताया है। क्या आगे बढ़ें?",
            "en-IN": f"Okay Maa, the fare you reported seeing in Uber is ₹{fare}. Would you like to continue?",
        },
        "cancelled": {
            "kn-IN": "ಸರಿ ಅಮ್ಮ, ದೇವಸ್ಥಾನದ ರೈಡ್ ವಿನಂತಿಯನ್ನು ರದ್ದುಗೊಳಿಸಿ Sakhie ಗೆ ಮರಳುತ್ತಿದ್ದೇನೆ. ಏನನ್ನೂ ಬುಕ್ ಮಾಡಿಲ್ಲ.",
            "hi-IN": "ठीक है माँ, मैंने मंदिर की राइड रद्द कर दी है और आपको Sakhie पर वापस ला रही हूँ। कुछ भी बुक नहीं हुआ है।",
            "en-IN": "Okay Maa, I have cancelled the temple ride request and brought you back to Sakhie. Nothing was booked.",
        },
        "reopen_uber": {
            "kn-IN": f"ಸರಿ ಅಮ್ಮ, {dest} ಗಾಗಿ Uber ಮತ್ತೆ ತೆರೆಯುತ್ತಿದ್ದೇನೆ. ದಯವಿಟ್ಟು ಪರಿಶೀಲಿಸಿ Uber ಒಳಗೆ ನೀವೇ ಬುಕ್ ಮಾಡಿ.",
            "hi-IN": f"ठीक है माँ, {dest} के लिए Uber फिर से खोल रही हूँ। कृपया देखकर Uber में खुद बुक करें।",
            "en-IN": f"Okay Maa, reopening Uber with {dest} prefilled. Please review the ride and complete the booking in Uber.",
        },
        "outcome_booked": {
            "kn-IN": "ಸರಿ ಅಮ್ಮ, ನೀವು Uber ನಲ್ಲಿ ಬುಕ್ ಮಾಡಿದ್ದೀರಿ ಎಂದು ದಾಖಲಿಸಿದ್ದೇನೆ. ಚಾಲಕರ ವಿವರಗಳಿಗಾಗಿ ದಯವಿಟ್ಟು Uber ಆಪ್ ನೋಡಿ.",
            "hi-IN": "ठीक है माँ, मैंने दर्ज कर लिया है कि आपने Uber में बुक कर लिया। ड्राइवर की जानकारी के लिए कृपया Uber ऐप देखें।",
            "en-IN": "Okay Maa, I have noted that you reported booking the ride in Uber. Please check the Uber app for driver details, as I cannot independently verify the booking.",
        },
        "outcome_cancelled": {
            "kn-IN": "ಸರಿ ಅಮ್ಮ, ನೀವು Uber ನಲ್ಲಿ ರೈಡ್ ರದ್ದುಗೊಳಿಸಿದ್ದೀರಿ ಎಂದು ದಾಖಲಿಸಿದ್ದೇನೆ.",
            "hi-IN": "ठीक है माँ, मैंने दर्ज कर लिया है कि आपने Uber में राइड रद्द कर दी।",
            "en-IN": "Okay Maa, I have noted that you cancelled the ride in Uber. Let me know whenever you want to plan another trip.",
        },
        "need_location": {
            "kn-IN": f"ಸರಿ ಅಮ್ಮ, {dest} ಸಿಕ್ಕಿದೆ. ದಯವಿಟ್ಟು ನಿಮ್ಮ ಫೋನಿನಲ್ಲಿ location ಅನುಮತಿ ನೀಡಿ.",
            "hi-IN": f"ठीक है माँ, {dest} मिल गया। कृपया अपने फ़ोन में location की अनुमति दें।",
            "en-IN": f"Okay Maa, I found {dest}. Please allow location on your phone so I can check your pickup point and open Uber.",
        },
        "fare_save_failed": {
            "kn-IN": "ಅಮ್ಮ, ಈಗ ಆ ದರವನ್ನು ಉಳಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸೋಣ.",
            "hi-IN": "माँ, अभी यह किराया सेव नहीं हो पाया। चलिए फिर से शुरू करते हैं।",
            "en-IN": "I could not save that fare right now, Maa. The request may have expired — let's start again if you'd like.",
        },
    }
    bucket = phrases.get(key) or {}
    return bucket.get(lang) or bucket.get("en-IN") or ""


def classify_reminder_response(text: str) -> str | None:
    """Map mother's spoken utterance to a structured reminder event type.

    Never returns reminder.acknowledged or reminder.medicine_taken automatically
    on delivery; only on explicit wording from the mother.
    """
    normalized = text.strip().lower()
    if any(p in normalized for p in ("repeat", "say that again", "say again", "pardon", "again please")):
        return "reminder.repeat_requested"
    if any(p in normalized for p in ("cannot", "can't", "unable", "not able", "couldn't")):
        return "reminder.unable_to_complete"
    if any(p in normalized for p in ("not yet", "haven't", "have not", "didn't", "did not", "not done", "not completed")):
        return "reminder.not_completed"
    if any(
        p in normalized
        for p in (
            "took my medicine",
            "took the medicine",
            "took the tablet",
            "took my tablet",
            "swallowed the tablet",
            "medicine taken",
            "ಮಾತ್ರೆ ತೆಗೆದುಕೊಂಡೆ",
            "ಔಷಧಿ ತೆಗೆದುಕೊಂಡೆ",
            "दवाई खा ली",
            "गोली खा ली",
            "dawai kha li",
        )
    ):
        return "reminder.medicine_taken"
    if any(p in normalized for p in ("done", "completed", "finished", "i took it", "i drank", "i ate", "yes i did", "acknowledged", "okay done")):
        return "reminder.acknowledged"
    return None


def detect_medication_safety_intent(text: str) -> str | None:
    """Detect medication mistake reports or dosage/tablet questions deterministically.

    Returns "mistake", "dosage_query", or None.
    """
    low = text.strip().lower()
    mistake_patterns = (
        "wrong medicine",
        "wrong tablet",
        "took two",
        "took double",
        "double dose",
        "overdose",
        "too many tablets",
        "took twice",
        "took extra",
        "mistake with my medicine",
        "mixed up my medicine",
        "ತಪ್ಪು ಮಾತ್ರೆ",
        "ಎರಡು ಮಾತ್ರೆ",
        "गलत दवाई",
        "गलत गोली",
        "दो बार खा ली",
        "ज्यादा गोली",
    )
    if any(p in low for p in mistake_patterns):
        return "mistake"

    dosage_patterns = (
        "how many tablet",
        "how many pill",
        "how much medicine",
        "how much dose",
        "what is the dosage",
        "what is my dosage",
        "which tablet",
        "should i double",
        "should i skip",
        "before or after food",
        "tablet for sugar",
        "tablet for bp",
        "ಎಷ್ಟು ಮಾತ್ರೆ",
        "ಮಾತ್ರೆ ಎಷ್ಟು",
        "ಊಟಕ್ಕೆ ಮೊದಲು",
        "कितनी गोली",
        "कितनी दवाई",
        "डोज़",
        "kitni goli",
    )
    if any(p in low for p in dosage_patterns):
        return "dosage_query"
    return None


def format_medication_mistake_response(lang: str = "en-IN", caregiver_name: str | None = None) -> str:
    who = caregiver_name or "your son"
    if lang == "kn-IN":
        return (
            "ಅಮ್ಮ, ದಯವಿಟ್ಟು ತಕ್ಷಣ ನಿಮ್ಮ ವೈದ್ಯರು, ಔಷಧಿಕಾರರು ಅಥವಾ ತುರ್ತು ವೈದ್ಯಕೀಯ ಸಹಾಯವನ್ನು ಸಂಪರ್ಕಿಸಿ. "
            f"ನೀವೇ ಇನ್ನೊಂದು ಮಾತ್ರೆ ತೆಗೆದುಕೊಳ್ಳಬೇಡಿ ಅಥವಾ ತಪ್ಪಿಸಬೇಡಿ. ನಾನು {who} ಅವರನ್ನು ಸಂಪರ್ಕಿಸಲು ಸಹಾಯ ಮಾಡಬಲ್ಲೆ."
        )
    if lang == "hi-IN":
        return (
            "माँ, कृपया तुरंत अपने डॉक्टर, फार्मासिस्ट या आपातकालीन चिकित्सा सहायता से संपर्क करें। "
            f"अपने आप कोई अतिरिक्त दवाई न लें और न ही छोड़ें। मैं {who} से संपर्क करने में आपकी मदद कर सकती हूँ।"
        )
    return (
        "Maa, please contact your doctor, pharmacist, or urgent medical support right away. "
        f"Do not take an extra dose or skip your next dose on your own. I can also help you contact {who}."
    )


def format_dosage_response(
    lookup: dict[str, Any] | None,
    lang: str = "en-IN",
    caregiver_name: str | None = None,
) -> str:
    """Speak only confirmed, unambiguous, non-conflicting medication instructions."""
    who = caregiver_name or "your son"
    if lookup and lookup.get("status") == "confirmed" and lookup.get("safe_to_repeat"):
        label = lookup.get("medicine_name") or lookup.get("title") or "your medicine"
        qty = (lookup.get("tablet_quantity") or "").strip()
        dosage = (lookup.get("prescribed_dosage") or "").strip()
        meal = lookup.get("meal_timing")
        extra = (lookup.get("prescription_instructions") or "").strip()
        if lang == "kn-IN":
            parts = [f"ಅಮ್ಮ, ನಿಮ್ಮ ದಾಖಲಾದ {label} ಸೂಚನೆಗಳು ಹೀಗಿವೆ:"]
            if qty:
                parts.append(qty)
            if dosage:
                parts.append(dosage)
            if meal == "before_food":
                parts.append("ಊಟಕ್ಕೆ ಮೊದಲು ತೆಗೆದುಕೊಳ್ಳಿ")
            elif meal == "after_food":
                parts.append("ಊಟದ ನಂತರ ತೆಗೆದುಕೊಳ್ಳಿ")
            elif meal == "with_food":
                parts.append("ಊಟದ ಜೊತೆ ತೆಗೆದುಕೊಳ್ಳಿ")
            if extra:
                parts.append(extra)
            parts.append("ಸಂದೇಹವಿದ್ದರೆ ದಯವಿಟ್ಟು ನಿಮ್ಮ ಪ್ರಿಸ್ಕ್ರಿಪ್ಷನ್ ಪರಿಶೀಲಿಸಿ.")
            return " ".join(parts)
        if lang == "hi-IN":
            parts = [f"माँ, आपकी {label} की दर्ज जानकारी इस प्रकार है:"]
            if qty:
                parts.append(qty)
            if dosage:
                parts.append(dosage)
            if meal == "before_food":
                parts.append("खाना खाने से पहले लें")
            elif meal == "after_food":
                parts.append("खाना खाने के बाद लें")
            elif meal == "with_food":
                parts.append("खाना खाने के साथ लें")
            if extra:
                parts.append(extra)
            parts.append("कोई संदेह हो तो कृपया अपना पर्चा देखें।")
            return " ".join(parts)
        parts = [f"Maa, your confirmed reminder for {label} says:"]
        if qty:
            parts.append(f"{qty}.")
        if dosage:
            parts.append(f"Dosage: {dosage}.")
        if meal == "before_food":
            parts.append("Take it before food.")
        elif meal == "after_food":
            parts.append("Take it after food.")
        elif meal == "with_food":
            parts.append("Take it with food.")
        if extra:
            parts.append(extra)
        parts.append("If anything feels unclear, please check your prescription or ask your doctor.")
        return " ".join(parts)

    if lang == "kn-IN":
        return (
            "ಅಮ್ಮ, ಇಲ್ಲಿ ನಿಮ್ಮ ದೃಢಪಡಿಸಿದ ಮಾತ್ರೆಯ ಸೂಚನೆಗಳು ಇಲ್ಲ. "
            f"ದಯವಿಟ್ಟು ನಿಮ್ಮ ಪ್ರಿಸ್ಕ್ರಿಪ್ಷನ್ ಪರಿಶೀಲಿಸಿ ಅಥವಾ ವೈದ್ಯರು ಅಥವಾ ಔಷಧಿಕಾರರನ್ನು ಕೇಳಿ. ನಾನು {who} ಅವರನ್ನು ಸಂಪರ್ಕಿಸಲು ಸಹಾಯ ಮಾಡಬಲ್ಲೆ."
        )
    if lang == "hi-IN":
        return (
            "माँ, मेरे पास आपकी पुष्टि की हुई गोली की जानकारी नहीं है। "
            f"कृपया अपना पर्चा देखें या अपने डॉक्टर या फार्मासिस्ट से पूछें। मैं {who} से संपर्क करने में आपकी मदद कर सकती हूँ।"
        )
    return (
        "Maa, I don't have your confirmed tablet instructions here. "
        f"Please check your prescription or ask your doctor or pharmacist. I can also help you contact {who}."
    )


def format_reminder_greeting(
    reminder: dict[str, Any],
    *,
    caller: str | None = None,
    lang: str = "en-IN",
) -> str:
    """Format a gentle reminder greeting without assuming meal timing or unconfirmed dosage."""
    title = (reminder.get("title") or "your reminder").strip()
    desc = (reminder.get("description") or "").strip()
    is_med = reminder.get("category") == "medication"
    meal_timing = reminder.get("meal_timing") if is_med else None
    confirmed_rx = bool(reminder.get("prescription_confirmed")) if is_med else False
    qty = (reminder.get("tablet_quantity") or "").strip() if confirmed_rx else ""
    dosage = (reminder.get("prescribed_dosage") or "").strip() if confirmed_rx else ""
    rx_notes = (reminder.get("prescription_instructions") or "").strip() if confirmed_rx else ""
    med_label = (reminder.get("medicine_name") or title).strip() if is_med else title

    if is_med:
        meal_en = {
            "before_food": " Your reminder says to take it before food.",
            "after_food": " Your reminder says to take it after food.",
            "with_food": " Your reminder says to take it with food.",
        }.get(meal_timing or "", "")
        meal_kn = {
            "before_food": " ನಿಮ್ಮ ಜ್ಞಾಪನೆಯ ಪ್ರಕಾರ ಊಟಕ್ಕೆ ಮೊದಲು ತೆಗೆದುಕೊಳ್ಳಬೇಕು.",
            "after_food": " ನಿಮ್ಮ ಜ್ಞಾಪನೆಯ ಪ್ರಕಾರ ಊಟದ ನಂತರ ತೆಗೆದುಕೊಳ್ಳಬೇಕು.",
            "with_food": " ನಿಮ್ಮ ಜ್ಞಾಪನೆಯ ಪ್ರಕಾರ ಊಟದ ಜೊತೆ ತೆಗೆದುಕೊಳ್ಳಬೇಕು.",
        }.get(meal_timing or "", "")
        meal_hi = {
            "before_food": " आपकी जानकारी के अनुसार इसे खाना खाने से पहले लेना है।",
            "after_food": " आपकी जानकारी के अनुसार इसे खाना खाने के बाद लेना है।",
            "with_food": " आपकी जानकारी के अनुसार इसे खाना खाने के साथ लेना है।",
        }.get(meal_timing or "", "")

        rx_bits = " ".join(x for x in (qty, dosage, rx_notes) if x)
        rx_tail = f" {rx_bits}." if rx_bits else ""
        if lang == "kn-IN":
            return f"ನಮಸ್ಕಾರ ಅಮ್ಮ... ನಿಮ್ಮ ಔಷಧಿಯ ಸಮಯವಾಗಿದೆ: {med_label}.{meal_kn}{rx_tail} ತೆಗೆದುಕೊಂಡರೆ ದಯವಿಟ್ಟು ತಿಳಿಸಿ."
        if lang == "hi-IN":
            return f"नमस्ते माँ... आपकी दवाई का समय हो गया है: {med_label}.{meal_hi}{rx_tail} ले लेने पर कृपया बता दीजिए।"
        return f"Maa, it's time for your medicine: {med_label}.{meal_en}{rx_tail} Please let me know once you have taken it or if you want me to repeat."

    detail = f" {desc}" if desc else ""
    if lang == "kn-IN":
        if caller:
            return f"ನಮಸ್ಕಾರ ಅಮ್ಮ... ಇದು {caller} ಪರವಾಗಿ ನೆನಪಿಸುವುದು: {title}.{detail} ನೀವು ಮಾಡಿದ್ದರೆ ದಯವಿಟ್ಟು ತಿಳಿಸಿ."
        return f"ನಮಸ್ಕಾರ ಅಮ್ಮ... ನಿಮಗೊಂದು ನೆನಪಿಸುವಿಕೆ ಇದೆ: {title}.{detail} ನೀವು ಮಾಡಿದ್ದರೆ ದಯವಿಟ್ಟು ತಿಳಿಸಿ."
    if lang == "hi-IN":
        if caller:
            return f"नमस्ते माँ... यह {caller} की तरफ से याद दिलाना है: {title}.{detail} हो जाए तो कृपया बता दीजिए।"
        return f"नमस्ते माँ... आपके लिए एक याद दिलाना है: {title}.{detail} हो जाए तो कृपया बता दीजिए।"
    if caller:
        return (
            f"Namaskara Amma... This is {caller} calling to remind you: {title}.{detail} "
            "Please let me know when you have completed it, or ask me to repeat it."
        )
    return (
        f"Namaskara Amma... I have a gentle reminder for you: {title}.{detail} "
        "Please let me know when you have completed it, or ask me to repeat it."
    )


def is_memory_query(text: str) -> bool:
    low = text.strip().lower()
    return any(
        p in low
        for p in (
            "what do i usually",
            "what do i like",
            "what do i prefer",
            "do you remember",
            "what did i tell you",
            "what do you remember",
        )
    )


def extract_memory_candidate(text: str) -> dict[str, str] | None:
    """Extract a conservative memory candidate from a mother's utterance.

    Returns None for general chat or sensitive details (OTP/PIN/bank).
    Always marks candidates as needing explicit confirmation before saving.
    """
    cleaned = text.strip()
    low = cleaned.lower()
    if len(cleaned) < 10 or any(s in low for s in SENSITIVE_KEYWORDS):
        return None
    if is_memory_query(cleaned):
        return None

    patterns: list[tuple[str, str]] = [
        (r"\bi usually\b", "daily_routine"),
        (r"\bevery morning\b|\bevery evening\b|\bevery sunday\b", "daily_routine"),
        (r"\bi prefer\b|\bi love drinking\b|\bi enjoy\b|\bmy favorite\b|\bmy favourite\b", "preference"),
        (r"\bi (have )?stopped\b|\bi no longer\b", "preference"),
        (r"\bmy birthday\b|\banniversary\b", "important_date"),
        (r"\bmy (son|daughter|husband|grandchild|sister|brother)\b", "family_relationship"),
    ]
    for pattern, category in patterns:
        if re.search(pattern, low):
            return {
                "category": category,
                "content": cleaned,
                "confidence": "needs_confirmation",
            }
    return None


def extract_reported_fare(text: str) -> tuple[int | None, bool]:
    """Extract an explicitly reported INR fare from mother's utterance.

    Returns (amount, needs_clarification).
    Never interprets unrelated numbers (time, phone, age, bus) as fares.
    Supports English, Kannada, Hindi, Kanglish, and Hinglish.
    """
    low = text.strip().lower()
    fare_words = (
        "rupee", "rupees", "rs", "inr", "₹", "rupayi", "rupaye", "rupai",
        "ರೂಪಾಯಿ", "रुपये", "रुपए", "fare", "price", "cost", "showing",
        "torstide", "torustide", "dikha raha", "bata raha",
    )
    if not any(w in low for w in fare_words):
        return (None, False)

    # Reject obvious non-INR currencies explicitly stated
    if any(c in low for c in ("dollar", "usd", "$", "euro", "eur", "pound", "gbp")):
        return (None, True)

    matches = re.findall(r"(?<!\d)(\d{2,5})(?!\d)", low)
    if len(matches) == 1:
        val = int(matches[0])
        if 10 <= val <= 10000:
            return (val, False)
        return (None, True)
    if len(matches) > 1:
        return (None, True)
    return (None, True)


def classify_travel_outcome(text: str) -> str | None:
    """Classify mother's self-reported outcome after returning from Uber."""
    low = text.strip().lower()
    if any(p in low for p in ("cancel", "didn't book", "did not book", "not booked", "beda", "nahi book")):
        return "cancelled"
    if any(p in low for p in ("i booked", "booked it", "booking done", "book maadide", "book kar diya", "book ho gaya", "confirmed in uber")):
        return "booked"
    return None


def classify_memory_confirmation(text: str) -> str | None:
    low = text.strip().lower()
    if any(p in low for p in ("don't remember", "do not remember", "no thanks", "no please", "forget that", "never mind")):
        return "reject"
    if any(p in low for p in ("yes", "please remember", "that's right", "thats right", "confirm", "okay remember", "sure")):
        return "confirm"
    return None


class ReminderBackendClient:
    """Optional client connecting the Cortex Brain to FastAPI Gate 2 & Gate 3 APIs."""

    def __init__(self, base_url: str | None = None, token: str | None = None) -> None:
        self.base_url = (base_url or os.environ.get("SAKHIE_API_BASE_URL") or "").rstrip("/")
        self.token = token or os.environ.get("SAKHIE_BRAIN_TOKEN") or ""

    @property
    def enabled(self) -> bool:
        return bool(self.base_url and self.token)

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}

    async def fetch_caregiver_name(self, mother_id: str) -> str | None:
        if not self.enabled or not mother_id:
            return None
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.get(
                    f"{self.base_url}/api/v1/mothers/{mother_id}/caregiver",
                    headers=self._headers(),
                )
                if r.status_code == 200:
                    cg = r.json().get("caregiver")
                    if cg and cg.get("display_name"):
                        return str(cg["display_name"])
        except Exception:
            return None
        return None

    async def fetch_due_reminders(self, mother_id: str) -> list[dict[str, Any]]:
        if not self.enabled or not mother_id:
            return []
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.get(
                    f"{self.base_url}/api/v1/reminders/due",
                    params={"mother_id": mother_id},
                    headers=self._headers(),
                )
                return r.json() if r.status_code == 200 else []
        except Exception:
            return []

    async def lookup_medication_instructions(self, mother_id: str, query: str) -> dict[str, Any] | None:
        if not self.enabled or not mother_id:
            return None
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.get(
                    f"{self.base_url}/api/v1/reminders/medication-instructions",
                    params={"mother_id": mother_id, "query": query},
                    headers=self._headers(),
                )
                return r.json() if r.status_code == 200 else None
        except Exception:
            return None

    async def emit_event(
        self,
        reminder_id: str,
        event_type: str,
        *,
        note: str | None = None,
        idempotency_key: str | None = None,
    ) -> bool:
        if not self.enabled or not reminder_id:
            return False
        payload: dict[str, Any] = {
            "event_type": event_type,
            "note": note,
            "idempotency_key": idempotency_key or f"{reminder_id}:{event_type}:{uuid.uuid4()}",
        }
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.post(
                    f"{self.base_url}/api/v1/reminders/{reminder_id}/events",
                    json=payload,
                    headers=self._headers(),
                )
                return r.status_code == 200
        except Exception:
            return False

    async def retrieve_memories(self, mother_id: str, query: str) -> list[dict[str, Any]]:
        if not self.enabled or not mother_id:
            return []
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.get(
                    f"{self.base_url}/api/v1/memories/retrieve",
                    params={"mother_id": mother_id, "query": query, "limit": 3},
                    headers=self._headers(),
                )
                return r.json().get("items", []) if r.status_code == 200 else []
        except Exception:
            return []

    async def create_memory_candidate(
        self,
        mother_id: str,
        category: str,
        content: str,
        source_note: str | None = None,
    ) -> dict[str, Any] | None:
        if not self.enabled or not mother_id:
            return None
        safe_category = _normalize_memory_category(category)
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                r = await client.post(
                    f"{self.base_url}/api/v1/memories/candidates",
                    json={
                        "mother_id": mother_id,
                        "category": safe_category,
                        "content": content,
                        "confidence": "needs_confirmation",
                        "source_note": source_note,
                    },
                    headers=self._headers(),
                )
                if r.status_code not in (200, 201):
                    print(f"[brain] create_memory_candidate HTTP {r.status_code}", flush=True)
                    return None
                return r.json()
        except Exception as exc:
            print(f"[brain] create_memory_candidate error: {type(exc).__name__}", flush=True)
            return None

    async def confirm_memory(self, memory_id: str, note: str | None = None) -> bool:
        if not self.enabled or not memory_id:
            return False
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.post(
                    f"{self.base_url}/api/v1/memories/{memory_id}/confirm",
                    json={"note": note or "Confirmed verbally by mother", "supersede_existing": True},
                    headers=self._headers(),
                )
                return r.status_code == 200
        except Exception:
            return False

    async def start_travel(
        self,
        mother_id: str,
        destination_query: str | None,
        pickup_lat: float | None = None,
        pickup_lng: float | None = None,
        pickup_label: str | None = None,
    ) -> dict[str, Any] | None:
        if not self.enabled or not mother_id:
            return None
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                r = await client.post(
                    f"{self.base_url}/api/v1/travel/start",
                    json={
                        "mother_id": mother_id,
                        "destination_query": destination_query,
                        "pickup_lat": pickup_lat,
                        "pickup_lng": pickup_lng,
                        "pickup_label": pickup_label,
                    },
                    headers=self._headers(),
                )
                return r.json() if r.status_code == 201 else None
        except Exception:
            return None

    async def confirm_travel(self, travel_id: str) -> dict[str, Any] | None:
        if not self.enabled or not travel_id:
            return None
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                r = await client.post(
                    f"{self.base_url}/api/v1/travel/{travel_id}/confirm",
                    json={"explicit_confirmation": True},
                    headers=self._headers(),
                )
                return r.json() if r.status_code == 200 else None
        except Exception:
            return None

    async def handoff_travel(self, travel_id: str) -> dict[str, Any] | None:
        if not self.enabled or not travel_id:
            return None
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                r = await client.post(
                    f"{self.base_url}/api/v1/travel/{travel_id}/handoff",
                    headers=self._headers(),
                )
                return r.json() if r.status_code == 200 else None
        except Exception:
            return None

    async def report_travel_fare(self, travel_id: str, amount: int, currency: str = "INR") -> dict[str, Any] | None:
        if not self.enabled or not travel_id or amount <= 0:
            return None
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                r = await client.post(
                    f"{self.base_url}/api/v1/travel/{travel_id}/report-fare",
                    json={"amount": amount, "currency": currency},
                    headers=self._headers(),
                )
                return r.json() if r.status_code == 200 else None
        except Exception:
            return None

    async def report_travel_outcome(self, travel_id: str, outcome: str) -> dict[str, Any] | None:
        if not self.enabled or not travel_id or outcome not in ("booked", "cancelled"):
            return None
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                r = await client.post(
                    f"{self.base_url}/api/v1/travel/{travel_id}/report-outcome",
                    json={"outcome": outcome},
                    headers=self._headers(),
                )
                return r.json() if r.status_code == 200 else None
        except Exception:
            return None

    async def fetch_active_travel(self, mother_id: str) -> dict[str, Any] | None:
        if not self.enabled or not mother_id:
            return None
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.get(
                    f"{self.base_url}/api/v1/travel/active",
                    params={"mother_id": mother_id},
                    headers=self._headers(),
                )
                if r.status_code == 200:
                    return r.json().get("active")
        except Exception:
            return None
        return None

    async def cancel_travel(self, travel_id: str) -> bool:
        if not self.enabled or not travel_id:
            return False
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                r = await client.post(
                    f"{self.base_url}/api/v1/travel/{travel_id}/cancel",
                    headers=self._headers(),
                )
                return r.status_code == 200
        except Exception:
            return False

    async def fetch_active_safety_incident(self, mother_id: str) -> dict[str, Any] | None:
        if not self.enabled or not mother_id:
            return None
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.get(
                    f"{self.base_url}/api/v1/safety/incidents/active",
                    params={"mother_id": mother_id},
                    headers=self._headers(),
                )
                if r.status_code == 200:
                    return r.json().get("active")
        except Exception:
            return None
        return None

    async def analyze_safety_message(self, mother_id: str, text: str, source_app: str = "manual_voice") -> dict[str, Any] | None:
        if not self.enabled or not mother_id:
            return None
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                r = await client.post(
                    f"{self.base_url}/api/v1/safety/analyze",
                    json={"mother_id": mother_id, "text": text, "source_app": source_app},
                    headers=self._headers(),
                )
                return r.json() if r.status_code == 200 else None
        except Exception:
            return None

    async def answer_safety_followup(self, incident_id: str, question_id: str, answer_text: str) -> dict[str, Any] | None:
        if not self.enabled or not incident_id:
            return None
        try:
            async with httpx.AsyncClient(timeout=6) as client:
                r = await client.post(
                    f"{self.base_url}/api/v1/safety/incidents/{incident_id}/answer",
                    json={"question_id": question_id, "answer_text": answer_text},
                    headers=self._headers(),
                )
                return r.json() if r.status_code == 200 else None
        except Exception:
            return None

    async def acknowledge_safety_warning(self, incident_id: str) -> bool:
        if not self.enabled or not incident_id:
            return False
        try:
            async with httpx.AsyncClient(timeout=6) as client:
                r = await client.post(
                    f"{self.base_url}/api/v1/safety/incidents/{incident_id}/acknowledge",
                    headers=self._headers(),
                )
                return r.status_code == 200
        except Exception:
            return False

    async def record_conversation_turn(
        self,
        speaker: str,
        text: str,
        *,
        voice_session_id: str | None = None,
        language: str = "en-IN",
    ) -> str | None:
        if not self.enabled or not text.strip():
            return voice_session_id
        payload: dict[str, Any] = {
            "speaker": speaker,
            "text": text.strip()[:2000],
            "language": language,
        }
        if voice_session_id:
            payload["voice_session_id"] = voice_session_id
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.post(
                    f"{self.base_url}/api/v1/conversations/turns",
                    json=payload,
                    headers=self._headers(),
                )
                if r.status_code == 201:
                    return str(r.json().get("voice_session_id") or voice_session_id or "") or None
        except Exception as exc:
            print(f"[brain] record_turn failed: {type(exc).__name__}", flush=True)
        return voice_session_id

    async def propose_action(
        self,
        mother_id: str,
        action_type: str,
        arguments: dict[str, Any],
    ) -> dict[str, Any] | None:
        if not self.enabled or not mother_id:
            return None
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.post(
                    f"{self.base_url}/api/v1/actions/propose",
                    json={
                        "mother_id": mother_id,
                        "action_type": action_type,
                        "arguments": arguments,
                        "idempotency_key": f"{mother_id}:{action_type}:{uuid.uuid4()}",
                    },
                    headers=self._headers(),
                )
                return r.json() if r.status_code == 201 else None
        except Exception:
            return None


class SakhieBrain(Brain):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.backend = ReminderBackendClient()
        self._active_reminder: dict[str, Any] | None = None
        self._caregiver_name: str | None = None
        self._mother_id: str | None = None
        self._pending_memory: dict[str, Any] | None = None
        self._foreground_app: str | None = None
        self._activation_source: str | None = None
        self._active_travel: dict[str, Any] | None = None
        self._active_incident: dict[str, Any] | None = None
        self._idle_prompt_sent: bool = False
        self._state_store = SessionStateStore()
        self._session_id: str | None = None
        self._session_ended: bool = False
        self._current_tts_lang: str = "en-IN"
        self._backend_voice_session_id: str | None = None

    @staticmethod
    def _detect_script_language(text: str) -> str:
        for ch in text:
            if "\u0c80" <= ch <= "\u0cff":
                return "kn-IN"
            if "\u0900" <= ch <= "\u097f":
                return "hi-IN"
        return "en-IN"

    def _export_state(self) -> dict[str, Any]:
        return {
            "mother_id": self._mother_id,
            "caregiver_name": self._caregiver_name,
            "foreground_app": self._foreground_app,
            "activation_source": self._activation_source,
            "active_reminder": self._active_reminder,
            "pending_memory": self._pending_memory,
            "active_travel": self._active_travel,
            "active_incident": self._active_incident,
            "idle_prompt_sent": self._idle_prompt_sent,
        }

    def _restore_state(self, state: dict[str, Any]) -> None:
        self._mother_id = state.get("mother_id") or self._mother_id
        self._caregiver_name = state.get("caregiver_name") or self._caregiver_name
        self._foreground_app = state.get("foreground_app") or self._foreground_app
        self._activation_source = state.get("activation_source") or self._activation_source
        self._active_reminder = state.get("active_reminder")
        self._pending_memory = state.get("pending_memory")
        self._active_travel = state.get("active_travel")
        self._active_incident = state.get("active_incident")
        self._idle_prompt_sent = bool(state.get("idle_prompt_sent", False))

    def _next_unanswered_question(self) -> dict[str, Any] | None:
        if not self._active_incident:
            return None
        for q in self._active_incident.get("follow_up_questions") or []:
            if not q.get("answered"):
                return q
        return None

    async def on_session_start(self, session):
        sid = str(getattr(session, "session_id", "") or getattr(session, "id", "") or "")
        self._session_id = sid or None
        self._session_ended = False

        # Enable redial ONLY when explicitly opted in AND backed by shared Redis storage
        redial_requested = os.environ.get("SAKHIE_ENABLE_REDIAL", "false").strip().lower() == "true"
        can_redial = bool(getattr(session, "can_redial", False))
        enable_redial = bool(redial_requested and can_redial and self._state_store.is_shared_persistent)

        init = getattr(session, "init", None) or {}
        if isinstance(init, dict):
            pref_lang = str(init.get("preferred_language") or "").strip()
            if pref_lang in ("en-IN", "kn-IN", "hi-IN"):
                self._current_tts_lang = pref_lang
            session_token = str(init.get("sakhie_token") or "").strip()
            if session_token:
                self.backend.token = session_token
        stt_langs = (
            ["kn", "en-IN"] if self._current_tts_lang == "kn-IN"
            else ["hi", "en-IN"] if self._current_tts_lang == "hi-IN"
            else ["en-IN", "kn", "hi"]
        )
        cfg = Config(
            stt=SttConfig(model="audira-multi", languages=stt_langs, patience=7),
            tts=TtsConfig(language=self._current_tts_lang, voice="aurivox-1/rohan"),
            ack=AckConfig(enabled=True),
            idle=IdleConfig(timeout_ms=45000),
            redial=RedialConfig(enabled=True) if enable_redial else None,
        )
        await session.configure(cfg)

        # Restore persisted state if resuming a redialed session
        if self._session_id:
            restored = await self._state_store.load(self._session_id)
            if restored:
                self._restore_state(restored)
                print(f"[brain] restored session_state session_id={self._session_id}", flush=True)
                return
        init = getattr(session, "init", None) or {}
        mother_id = init.get("mother_id") if isinstance(init, dict) else None
        if isinstance(init, dict):
            if init.get("caregiver_name"):
                self._caregiver_name = str(init["caregiver_name"])
            if init.get("foreground_app"):
                self._foreground_app = str(init["foreground_app"])
            if init.get("activation_source"):
                self._activation_source = str(init["activation_source"])
        if mother_id:
            self._mother_id = str(mother_id)
            if not self._caregiver_name:
                self._caregiver_name = await self.backend.fetch_caregiver_name(self._mother_id)
            due = await self.backend.fetch_due_reminders(self._mother_id)
            if due:
                self._active_reminder = due[0]
                await self.backend.emit_event(
                    str(due[0]["id"]),
                    "reminder.delivered",
                    note=f"Delivered at session greeting on behalf of {self._caregiver_name or 'family'}",
                    idempotency_key=f"delivered:{due[0]['id']}:{getattr(session, 'session_id', uuid.uuid4())}",
                )
            active_tr = await self.backend.fetch_active_travel(self._mother_id)
            if active_tr:
                self._active_travel = active_tr
            active_inc = await self.backend.fetch_active_safety_incident(self._mother_id)
            if active_inc:
                self._active_incident = active_inc
        if self._session_id:
            await self._state_store.save(self._session_id, self._export_state())

    async def on_user_idle(self, session, idle):
        # Gentle, single check-in only when a safety incident or travel prompt is pending
        if self._idle_prompt_sent:
            return
        if self._active_incident and self._next_unanswered_question():
            self._idle_prompt_sent = True
            yield SpeechStart()
            yield SpeechChunk("Take your time, Maa. You can tell me when you're ready, or I can explain that safety warning again.")
            yield SpeechEnd()
        elif self._active_travel and self._active_travel.get("state") == "AWAITING_CONFIRMATION":
            self._idle_prompt_sent = True
            yield SpeechStart()
            yield SpeechChunk("Whenever you're ready, Maa, just say yes to continue or no to cancel.")
            yield SpeechEnd()

    async def on_finalize(self, session, fin):
        print(f"[brain] session_finalized mother={self._mother_id}", flush=True)

    async def on_session_end(self, session):
        if self._session_ended:
            return
        self._session_ended = True
        print(f"[brain] session_ended session_id={self._session_id} mother={self._mother_id}", flush=True)
        self._idle_prompt_sent = False
        if self._session_id:
            await self._state_store.delete(self._session_id)

    async def on_error(self, session, error):
        print(f"[brain] session_error={error}", flush=True)

    async def greet(self, session):
        caller = self._caregiver_name
        if self._active_incident and self._active_incident.get("incident_status") in ("open", "awaiting_followup"):
            title = self._active_incident.get("title", "a suspicious message")
            next_q = self._next_unanswered_question()
            follow = f" {next_q['question']}" if next_q else ""
            return (
                f"Wait Maa, I noticed a safety warning about {title}. "
                f"Please do not open links, download files, or share any OTP or PIN.{follow}"
            )
        if self._active_reminder:
            return format_reminder_greeting(
                self._active_reminder,
                caller=caller,
                lang=self._current_tts_lang,
            )
        if caller:
            if self._current_tts_lang == "kn-IN":
                return f"ನಮಸ್ಕಾರ ಅಮ್ಮ... ನಾನು {caller} ಪರವಾಗಿ ಇಲ್ಲಿದ್ದೇನೆ. ಇಂದು ಹೇಗಿದ್ದೀರಾ?"
            if self._current_tts_lang == "hi-IN":
                return f"नमस्ते माँ... मैं {caller} की तरफ से यहाँ हूँ। आज आप कैसी हैं?"
            return f"Namaskara Amma... I am here with you for {caller}. How are you doing today?"
        if self._current_tts_lang == "kn-IN":
            return "ನಮಸ್ಕಾರ ಅಮ್ಮ... ಇಂದು ಹೇಗಿದ್ದೀರಾ?"
        if self._current_tts_lang == "hi-IN":
            return "नमस्ते माँ... आज आप कैसी हैं?"
        return "Namaskara Amma... How are you doing today?"

    async def on_user_message(self, session, message):
        yield SpeechStart()
        assistant_chunks: list[str] = []
        user_text = (message.text or "").strip()
        lang = self._detect_script_language(user_text)
        try:
            async for chunk in self._handle_user_turn(session, message):
                if isinstance(chunk, SpeechChunk):
                    assistant_chunks.append(chunk.text)
                yield chunk
        except Exception as exc:
            print(f"[brain] turn_error session_id={self._session_id}: {type(exc).__name__}: {exc}", flush=True)
            fallback = "Sorry Maa, I had a small trouble just now. Please tell me again."
            assistant_chunks.append(fallback)
            yield SpeechChunk(fallback)
        finally:
            if self._mother_id and self.backend.enabled and user_text:
                self._backend_voice_session_id = await self.backend.record_conversation_turn(
                    "mother",
                    user_text,
                    voice_session_id=self._backend_voice_session_id,
                    language=lang,
                )
                reply_text = " ".join(c for c in assistant_chunks if c).strip()
                if reply_text:
                    self._backend_voice_session_id = await self.backend.record_conversation_turn(
                        "sakhie",
                        reply_text,
                        voice_session_id=self._backend_voice_session_id,
                        language=self._current_tts_lang,
                    )
            if self._session_id:
                await self._state_store.save(self._session_id, self._export_state())
            yield SpeechEnd()

    async def _handle_user_turn(self, session, message):
        who = self._caregiver_name or "your family"

        # Keep TTS strictly in Maa's selected preferred language (en-IN / kn-IN / hi-IN)
        print(f"[brain] tts_lang={self._current_tts_lang}", flush=True)

        # Deterministic medical safety boundary (ALWAYS runs before LLM routing so an LLM can never invent dosage)
        med_intent = detect_medication_safety_intent(message.text)
        if med_intent == "mistake":
            self._idle_prompt_sent = False
            yield SpeechChunk(
                format_medication_mistake_response(
                    self._current_tts_lang,
                    caregiver_name=self._caregiver_name,
                )
            )
            return
        if med_intent == "dosage_query":
            self._idle_prompt_sent = False
            lookup = None
            if self._mother_id and self.backend.enabled:
                lookup = await self.backend.lookup_medication_instructions(
                    self._mother_id, message.text
                )
            yield SpeechChunk(
                format_dosage_response(
                    lookup,
                    self._current_tts_lang,
                    caregiver_name=self._caregiver_name,
                )
            )
            return

        # 0. Multilingual LLM Tool Router (Groq) when GROQ_API_KEY is configured
        self._idle_prompt_sent = False
        inc_summary = (
            f"{self._active_incident.get('risk_category')} ({self._active_incident.get('severity')})"
            if self._active_incident
            else None
        )
        print(f"[brain] user_text={message.text!r} travel_state={self._active_travel.get('state') if self._active_travel else 'IDLE'} incident={inc_summary}", flush=True)
        routed = await route_with_groq(
            message.text,
            caregiver_name=self._caregiver_name,
            active_reminder_title=self._active_reminder.get("title") if self._active_reminder else None,
            pending_memory_content=self._pending_memory.get("content") if self._pending_memory else None,
            foreground_app=self._foreground_app,
            activation_source=self._activation_source,
            pending_travel_state=self._active_travel.get("state") if self._active_travel else "IDLE",
            active_safety_incident=inc_summary,
            preferred_language=self._current_tts_lang,
        )
        print(f"[brain] groq_routed={routed}", flush=True)
        if routed is not None:
            action = routed.get("action")
            spoken = str(routed.get("spoken_reply") or "").strip()

            if action == "safety.check_message" and self._mother_id and self.backend.enabled:
                analyzed = await self.backend.analyze_safety_message(self._mother_id, message.text)
                if analyzed and analyzed.get("analysis"):
                    analysis = analyzed["analysis"]
                    incident = analyzed.get("incident")
                    if incident:
                        self._active_incident = incident
                    # Streaming chunks: deliver urgent warning FIRST before explanation & follow-up
                    if analysis.get("urgent_warning"):
                        yield SpeechChunk(analysis["urgent_warning"])
                    if analysis.get("reasons"):
                        yield SpeechChunk(analysis["reasons"][0])
                    yield SpeechChunk(analysis.get("recommended_action", "Please stay cautious, Maa."))
                    next_q = self._next_unanswered_question()
                    if next_q:
                        yield SpeechChunk(next_q["question"])
                        return

            if action == "safety.followup_answer" and self._active_incident:
                next_q = self._next_unanswered_question()
                if next_q:
                    updated = await self.backend.answer_safety_followup(
                        str(self._active_incident["id"]),
                        str(next_q["id"]),
                        message.text,
                    )
                    if updated:
                        self._active_incident = updated
                        nxt = self._next_unanswered_question()
                        if updated.get("severity") == "critical" and any(
                            w in message.text.lower() for w in ("downloaded", "installed", "opened", "shared", "clicked")
                        ):
                            yield SpeechChunk("Thank you for telling me honestly, Maa. Please do not open it further or enter any PIN or OTP.")
                        if nxt:
                            yield SpeechChunk(nxt["question"])
                        else:
                            yield SpeechChunk(updated.get("recommended_action") or "Please stay safe and check with your family before taking any action.")
                            return

            if action == "safety.acknowledge_warning" and self._active_incident:
                await self.backend.acknowledge_safety_warning(str(self._active_incident["id"]))
                self._active_incident = None
                yield SpeechChunk(spoken or "Thank you Maa. I am glad you stayed safe. I have updated the warning status.")
                return

            if action == "travel.cancel_booking":
                if self._active_travel:
                    await self.backend.cancel_travel(str(self._active_travel["id"]))
                    self._active_travel = None
                if self._mother_id and self.backend.enabled:
                    await self.backend.propose_action(self._mother_id, "app.return_to_sakhie", {})
                yield SpeechChunk(travel_phrase("cancelled", self._current_tts_lang))
                return

            if action == "travel.report_fare":
                if not self._active_travel or self._active_travel.get("state") not in ("UBER_HANDOFF_WAITING_FARE", "AWAITING_CONFIRMATION"):
                    yield SpeechChunk(travel_phrase("ask_temple", self._current_tts_lang))
                    return
                # Always prefer the exact unambiguous rupee integer spoken by Maa over LLM-guessed numbers.
                explicit_fare = extract_explicit_fare_inr(message.text)
                fare_amount = explicit_fare if explicit_fare is not None else routed.get("fare_amount")
                if explicit_fare is None and (routed.get("needs_clarification") or not isinstance(fare_amount, int) or fare_amount <= 0):
                    yield SpeechChunk(travel_phrase("ask_fare_again", self._current_tts_lang))
                    return
                if not isinstance(fare_amount, int) or fare_amount <= 0:
                    yield SpeechChunk(travel_phrase("ask_fare_again", self._current_tts_lang))
                    return
                updated = await self.backend.report_travel_fare(str(self._active_travel["id"]), fare_amount, "INR")
                if updated:
                    self._active_travel = updated
                    yield SpeechChunk(travel_phrase("confirm_fare", self._current_tts_lang, fare=fare_amount))
                else:
                    yield SpeechChunk(travel_phrase("fare_save_failed", self._current_tts_lang))
                return

            if action == "travel.report_outcome":
                if not self._active_travel or self._active_travel.get("state") not in ("UBER_HANDOFF_BOOKING", "BOOKING"):
                    yield SpeechChunk(spoken or travel_phrase("ask_temple", self._current_tts_lang))
                    return
                outcome = str(routed.get("travel_outcome") or "").strip().lower()
                if outcome not in ("booked", "cancelled"):
                    yield SpeechChunk(
                        "Did you complete the booking inside Uber, Maa, or did you cancel it?"
                        if self._current_tts_lang == "en-IN"
                        else travel_phrase("outcome_cancelled", self._current_tts_lang)
                    )
                    return
                updated = await self.backend.report_travel_outcome(str(self._active_travel["id"]), outcome)
                self._active_travel = None
                yield SpeechChunk(
                    travel_phrase("outcome_booked" if outcome == "booked" else "outcome_cancelled", self._current_tts_lang)
                )
                return

            if action == "travel.confirm_booking":
                if not self._active_travel or self._active_travel.get("state") != "AWAITING_CONFIRMATION":
                    yield SpeechChunk(travel_phrase("ask_temple", self._current_tts_lang))
                    return
                confirmed = await self.backend.confirm_travel(str(self._active_travel["id"]))
                if confirmed and confirmed.get("uber_deep_link") and self._mother_id:
                    await self.backend.propose_action(
                        self._mother_id,
                        "travel.open_uber",
                        {"uber_deep_link": confirmed["uber_deep_link"], "destination": confirmed.get("destination_name", ""), "travel_id": confirmed["id"]},
                    )
                    self._active_travel = confirmed
                    yield SpeechChunk(
                        travel_phrase("reopen_uber", self._current_tts_lang, dest=confirmed.get("destination_name", "the temple"))
                    )
                else:
                    yield SpeechChunk(travel_phrase("fare_save_failed", self._current_tts_lang))
                return

            if action == "travel.temple_request":
                dest_query = str(routed.get("query") or "").strip() or None
                if self._mother_id and self.backend.enabled:
                    tr = await self.backend.start_travel(self._mother_id, dest_query)
                    if tr:
                        self._active_travel = tr
                        st = tr.get("state")
                        if st == "DESTINATION_REQUIRED":
                            yield SpeechChunk(travel_phrase("ask_temple", self._current_tts_lang))
                            return
                        elif st == "LOCATION_RESOLUTION":
                            if tr.get("uber_deep_link"):
                                handed = await self.backend.handoff_travel(str(tr["id"]))
                                if handed:
                                    self._active_travel = handed
                                await self.backend.propose_action(
                                    self._mother_id,
                                    "travel.open_uber",
                                    {
                                        "uber_deep_link": tr["uber_deep_link"],
                                        "destination": tr.get("destination_name", ""),
                                        "travel_id": tr["id"],
                                    },
                                )
                                yield SpeechChunk(
                                    travel_phrase("opening_uber_check_fare", self._current_tts_lang, dest=tr.get("destination_name", "the temple"))
                                )
                                return
                            else:
                                yield SpeechChunk(
                                    travel_phrase("need_location", self._current_tts_lang, dest=tr.get("destination_name", "the temple"))
                                )
                                return
                        elif st == "AWAITING_CONFIRMATION":
                            fare = tr.get("fare_estimate_text")
                            if fare and tr.get("estimate_source") == "uber_api":
                                yield SpeechChunk(
                                    travel_phrase("confirm_fare", self._current_tts_lang, fare=fare)
                                )
                                return
                            elif tr.get("uber_deep_link"):
                                handed = await self.backend.handoff_travel(str(tr["id"]))
                                if handed:
                                    self._active_travel = handed
                                await self.backend.propose_action(
                                    self._mother_id,
                                    "travel.open_uber",
                                    {"uber_deep_link": tr["uber_deep_link"], "destination": tr.get("destination_name", ""), "travel_id": tr["id"]},
                                )
                                yield SpeechChunk(travel_phrase("opening_uber_short", self._current_tts_lang))
                                return
                            else:
                                yield SpeechChunk(travel_phrase("need_location", self._current_tts_lang, dest=tr.get("destination_name", "the temple")))
                                return
                yield SpeechChunk(spoken or travel_phrase("ask_temple", self._current_tts_lang))
                return

            if action == "app.open":
                app_name = str(routed.get("app") or routed.get("query") or "").strip().lower()
                if app_name and self._mother_id and self.backend.enabled:
                    proposed = await self.backend.propose_action(
                        self._mother_id, "app.open", {"package_name": app_name}
                    )
                    if proposed:
                        yield SpeechChunk(spoken or f"Okay Amma... Opening {app_name} on your phone.")
                    else:
                        yield SpeechChunk(f"I cannot open {app_name} right now, Amma.")
                else:
                    yield SpeechChunk("I am not sure which app you want to open, Amma.")
                return

            if action in ("media.play", "media.next", "media.previous"):
                if self._mother_id and self.backend.enabled:
                    await self.backend.propose_action(self._mother_id, action, {})
                yield SpeechChunk(spoken or "Okay Amma, updating playback.")
                return

            if action == "media.volume_set":
                args: dict[str, Any] = {}
                if isinstance(routed.get("level"), int):
                    args["level"] = max(0, min(100, routed["level"]))
                elif routed.get("direction") in ("up", "down"):
                    args["direction"] = routed["direction"]
                else:
                    args["direction"] = "up"
                if self._mother_id and self.backend.enabled:
                    await self.backend.propose_action(self._mother_id, "media.volume_set", args)
                yield SpeechChunk(spoken or "Okay Amma, adjusting the volume.")
                return

            if action == "app.return_to_sakhie":
                if self._mother_id and self.backend.enabled:
                    await self.backend.propose_action(self._mother_id, "app.return_to_sakhie", {})
                yield SpeechChunk(spoken or "Okay Maa, bringing you back to Sakhie.")
                return

            if action == "android.navigation_back":
                if self._mother_id and self.backend.enabled:
                    await self.backend.propose_action(self._mother_id, "app.return_to_sakhie", {})
                yield SpeechChunk(spoken or "Okay Maa, bringing you back to Sakhie.")
                return

            if action == "android.scroll":
                direction = routed.get("direction") if routed.get("direction") in ("up", "down") else "down"
                if self._mother_id and self.backend.enabled:
                    await self.backend.propose_action(self._mother_id, "android.scroll", {"direction": direction})
                yield SpeechChunk(spoken or f"Okay Amma, scrolling {direction}.")
                return

            if action == "accessibility.click":
                target_desc = str(routed.get("target_description") or "").strip()
                if target_desc and self._mother_id and self.backend.enabled:
                    await self.backend.propose_action(
                        self._mother_id, "accessibility.click", {"target_description": target_desc}
                    )
                    yield SpeechChunk(spoken or f"Okay Amma, trying to tap {target_desc}.")
                else:
                    yield SpeechChunk("Which button would you like me to tap, Amma?")
                return

            if action == "music.stop":
                if self._mother_id and self.backend.enabled:
                    await self.backend.propose_action(self._mother_id, "music.stop", {})
                yield SpeechChunk(spoken or "Okay Amma... Stopping the music now.")
                return

            if action == "music.pause":
                if self._mother_id and self.backend.enabled:
                    await self.backend.propose_action(self._mother_id, "music.pause", {})
                yield SpeechChunk(spoken or "Okay Amma... Pausing the music.")
                return

            if action == "music.play":
                if routed.get("needs_clarification"):
                    yield SpeechChunk(spoken or "What song or bhajan would you like to hear, Amma?")
                    return
                query = str(routed.get("query") or "Hanuman bhajan").strip()
                category = str(routed.get("category") or "devotional")
                if self._mother_id and self.backend.enabled:
                    proposed = await self.backend.propose_action(
                        self._mother_id, "music.play", {"query": query, "category": category}
                    )
                    if proposed:
                        yield SpeechChunk(spoken or f"Okay Amma... Asking your phone to play {query}.")
                    else:
                        yield SpeechChunk(f"I could not reach your phone right now to play {query}, Amma.")
                else:
                    yield SpeechChunk("I cannot start playback right now because the phone player is not connected, Amma.")
                return

            if action == "family.call_request":
                if self._mother_id and self.backend.enabled:
                    await self.backend.propose_action(self._mother_id, "family.call_request", {"target": who})
                yield SpeechChunk(spoken or f"Would you like me to prepare a call request to {who}? I will only do that after you confirm.")
                return

            if action in ("reminder.acknowledged", "reminder.medicine_taken", "reminder.not_completed", "reminder.repeat_requested", "reminder.unable_to_complete") and self._active_reminder:
                rem_id = str(self._active_reminder["id"])
                title = self._active_reminder.get("title", "your reminder")
                await self.backend.emit_event(rem_id, action, note=f"Mother said: {message.text}")
                if action in ("reminder.acknowledged", "reminder.medicine_taken", "reminder.unable_to_complete"):
                    self._active_reminder = None
                yield SpeechChunk(spoken or f"Okay Amma, I have updated {title} for {who}.")
                return

            if action == "medication.mistake_report":
                yield SpeechChunk(format_medication_mistake_response(self._current_tts_lang, caregiver_name=self._caregiver_name))
                return

            if action == "medication.dosage_query":
                lookup = None
                if self._mother_id and self.backend.enabled:
                    lookup = await self.backend.lookup_medication_instructions(self._mother_id, message.text)
                yield SpeechChunk(format_dosage_response(lookup, self._current_tts_lang, caregiver_name=self._caregiver_name))
                return

            if action == "memory.confirm" and self._pending_memory:
                mem_id = str(self._pending_memory["id"])
                saved = await self.backend.confirm_memory(mem_id, note=f"Mother said: {message.text}")
                content = self._pending_memory.get("content", "that")
                self._pending_memory = None
                yield SpeechChunk(spoken if saved else "I am sorry Amma, I could not save that right now.")
                return

            if action == "memory.reject" and self._pending_memory:
                self._pending_memory = None
                yield SpeechChunk(spoken or "Of course Amma, I will not remember that.")
                return

            if action == "memory.recall":
                if self._mother_id and self.backend.enabled:
                    q = str(routed.get("query") or message.text)
                    items = await self.backend.retrieve_memories(self._mother_id, q)
                    if items:
                        yield SpeechChunk(f"You told me earlier, Amma... {items[0]['content']}")
                    else:
                        yield SpeechChunk("I don't have a confirmed memory saved about that yet, Amma.")
                else:
                    yield SpeechChunk("I don't have a confirmed memory saved about that yet, Amma.")
                return

            if action == "memory.candidate":
                content = str(routed.get("content") or message.text).strip()
                cat = _normalize_memory_category(str(routed.get("category") or "preference"))
                if self._mother_id and self.backend.enabled:
                    res = await self.backend.create_memory_candidate(
                        self._mother_id, cat, content, source_note="Heard during voice conversation"
                    )
                    if res and res.get("memory"):
                        self._pending_memory = res["memory"]
                        if res.get("duplicate"):
                            yield SpeechChunk(
                                "I already remember that, Amma."
                                if self._current_tts_lang == "en-IN"
                                else "ಅಮ್ಮ, ಅದು ನನಗೆ ಈಗಾಗಲೇ ನೆನಪಿದೆ."
                                if self._current_tts_lang == "kn-IN"
                                else "माँ, यह मुझे पहले से याद है।"
                            )
                            return
                        yield SpeechChunk(spoken or f"Okay Amma... Would you like me to remember that: {content}?")
                        return
                    yield SpeechChunk(
                        "I could not save that memory right now, Amma. Please try again in a moment."
                        if self._current_tts_lang == "en-IN"
                        else "ಅಮ್ಮ, ಈಗ ಆ ನೆನಪನ್ನು ಉಳಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಸ್ವಲ್ಪ ಸಮಯದ ನಂತರ ಮತ್ತೆ ಹೇಳಿ."
                        if self._current_tts_lang == "kn-IN"
                        else "माँ, अभी मैं यह याद सेव नहीं कर पाई। कृपया थोड़ी देर में फिर से बताइए।"
                    )
                    return

            if spoken:
                yield SpeechChunk(spoken)
                return

        # 1. Pending memory confirmation takes priority if one was just asked
        if self._pending_memory:
            decision = classify_memory_confirmation(message.text)
            if decision == "confirm":
                mem_id = str(self._pending_memory["id"])
                saved = await self.backend.confirm_memory(mem_id, note=f"Mother said: {message.text}")
                content = self._pending_memory.get("content", "that")
                self._pending_memory = None
                if saved:
                    yield SpeechChunk(f"Okay Amma... I will remember: {content}")
                else:
                    yield SpeechChunk("I am sorry Amma, I could not save that memory right now.")
                return
            if decision == "reject":
                self._pending_memory = None
                yield SpeechChunk("Of course Amma... I will not save that.")
                return

        # 2. Active reminder verbal response
        if self._active_reminder:
            event_type = classify_reminder_response(message.text)
            if event_type:
                reminder_id = str(self._active_reminder["id"])
                title = self._active_reminder.get("title", "your reminder")
                await self.backend.emit_event(
                    reminder_id,
                    event_type,
                    note=f"Mother said: {message.text}",
                )
                if event_type == "reminder.repeat_requested":
                    yield SpeechChunk(
                        format_reminder_greeting(
                            self._active_reminder,
                            caller=self._caregiver_name,
                            lang=self._current_tts_lang,
                        )
                    )
                elif event_type == "reminder.medicine_taken":
                    self._active_reminder = None
                    yield SpeechChunk(f"Thank you Amma... I have noted that you confirmed taking {title} for {who}.")
                elif event_type == "reminder.acknowledged":
                    self._active_reminder = None
                    yield SpeechChunk(f"Thank you Amma... I will let {who} know that you acknowledged {title}.")
                elif event_type == "reminder.not_completed":
                    yield SpeechChunk(f"That is completely okay Amma... I will gently let {who} know you have not completed {title} yet.")
                elif event_type == "reminder.unable_to_complete":
                    self._active_reminder = None
                    yield SpeechChunk(f"I understand Amma... I will let {who} know that you cannot complete {title}.")
                return

        # 3. Grounded memory retrieval query
        if is_memory_query(message.text):
            if self._mother_id and self.backend.enabled:
                items = await self.backend.retrieve_memories(self._mother_id, message.text)
                if items:
                    yield SpeechChunk(f"You told me earlier, Amma... {items[0]['content']}")
                else:
                    yield SpeechChunk("I don't have a confirmed memory saved about that yet, Amma. You can tell me and I will ask before remembering it.")
            else:
                yield SpeechChunk("I don't have a confirmed memory saved about that yet, Amma.")
                return

        # 4. Everyday assistance & music intents (Gate 4 — structured, never faked!)
        intent = parse_everyday_intent(message.text, caregiver_name=self._caregiver_name)
        if intent is not None:
            if intent.needs_clarification and intent.clarification_prompt:
                yield SpeechChunk(intent.clarification_prompt)
                return
            if intent.action_type == "music.play":
                query = str(intent.arguments.get("query", "music"))
                if self._mother_id and self.backend.enabled:
                    action = await self.backend.propose_action(self._mother_id, "music.play", intent.arguments)
                    if action:
                        yield SpeechChunk(
                            f"Okay Amma... I am asking your phone to open {query} now. I will wait for your phone to start playing."
                        )
                    else:
                        yield SpeechChunk(f"I could not reach your phone player right now for {query}, Amma.")
                else:
                    yield SpeechChunk(f"I cannot start playback right now because the phone player is not connected, Amma.")
                return
            if intent.action_type in ("music.stop", "music.pause"):
                if self._mother_id and self.backend.enabled:
                    await self.backend.propose_action(self._mother_id, intent.action_type, {})
                verb = "stop" if intent.action_type == "music.stop" else "pause"
                yield SpeechChunk(f"Okay Amma... Asking your phone to {verb} the music.")
                return
            if intent.action_type == "family.call_request":
                if self._mother_id and self.backend.enabled:
                    await self.backend.propose_action(self._mother_id, "family.call_request", intent.arguments)
                yield SpeechChunk(
                    f"Would you like me to prepare a call request to {who}? I will only do that after you confirm on your phone."
                )
                return
            if intent.action_type == "assistant.help":
                yield SpeechChunk(
                    f"I am right here with you, Amma. You can ask me to play a Hanuman bhajan, stop the music, check reminders from {who}, or remember something important for you."
                )
                return

        # 5. Controlled memory candidate extraction (always asks confirmation!)
        candidate = extract_memory_candidate(message.text)
        if candidate and self._mother_id and self.backend.enabled:
            res = await self.backend.create_memory_candidate(
                self._mother_id,
                candidate["category"],
                candidate["content"],
                source_note="Heard during voice conversation",
            )
            if res and not res.get("duplicate") and res.get("memory"):
                self._pending_memory = res["memory"]
                if res.get("contradiction_of_id"):
                    yield SpeechChunk(
                        f"I remember something different earlier, Amma. Would you like me to update that and remember: {candidate['content']}?"
                    )
                else:
                    yield SpeechChunk(
                        f"Okay Amma... Would you like me to remember that: {candidate['content']}?"
                    )
                return

        yield SpeechChunk("I heard you say... " + message.text)


async def main():
    await serve(
        SakhieBrain,
        version="0.8.0",
        cortex_url=os.environ["VOQALIZE_CORTEX_URL"],
        api_key=os.environ["VOQALIZE_AGENT_SECRET"],
    )
