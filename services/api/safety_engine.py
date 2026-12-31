import json
import os
import re
from typing import Any

import httpx

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"

SHORTENER_DOMAINS = (
    "bit.ly/", "tinyurl.com/", "t.co/", "is.gd/", "cutt.ly/", "rb.gy/", "goo.gl/", "shorturl.at/",
)
URL_REGEX = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
APK_REGEX = re.compile(r"\b[\w\-.]+\.apk\b", re.IGNORECASE)
OTP_DIGIT_REGEX = re.compile(r"\b\d{4,8}\b")
LONG_ACCOUNT_REGEX = re.compile(r"\b\d{9,16}\b")
PHONE_REGEX = re.compile(r"(?:\+?91[\s\-]?)?[6-9]\d{9}\b")

RISK_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}

FOLLOW_UP_TEMPLATES: dict[str, list[dict[str, str]]] = {
    "suspicious_apk": [
        {"id": "apk_sender", "question": "Maa, do you know who sent this application?"},
        {"id": "apk_expected", "question": "Were you expecting this file?"},
        {"id": "apk_opened", "question": "Have you downloaded or opened it?"},
        {"id": "apk_install_ask", "question": "Did anyone ask you to install it?"},
    ],
    "phishing_url": [
        {"id": "url_expected", "question": "Maa, were you expecting this link?"},
        {"id": "url_opened", "question": "Did you open it already?"},
        {"id": "url_details", "question": "Did the message ask you to enter any details?"},
    ],
    "bank_kyc_scam": [
        {"id": "kyc_blocked", "question": "Maa, does this message say your account will be blocked?"},
        {"id": "kyc_contacted", "question": "Did you contact your bank about this yourself?"},
        {"id": "kyc_otp_ask", "question": "Is anyone asking you to share an OTP or PIN? (Please do not tell me any number.)"},
    ],
    "otp_social_engineering": [
        {"id": "otp_who", "question": "Maa, who is asking you for this OTP or PIN?"},
        {"id": "otp_shared", "question": "Have you shared it with anyone yet? (Please never tell me the actual code.)"},
    ],
    "lottery_scam": [
        {"id": "lot_entered", "question": "Maa, did you participate in this contest?"},
        {"id": "lot_fee", "question": "Are they asking you to pay money to receive the prize?"},
    ],
    "refund_scam": [
        {"id": "ref_expected", "question": "Maa, were you expecting a refund or payment?"},
        {"id": "ref_pin_ask", "question": "Did they ask you to enter your UPI PIN or approve a collect request?"},
    ],
    "impersonation": [
        {"id": "imp_known", "question": "Maa, did this message come from a number you already saved?"},
        {"id": "imp_money", "question": "Are they asking for money, a link click, or a code urgently?"},
    ],
}

DEFAULT_FOLLOW_UPS = [
    {"id": "gen_expected", "question": "Maa, were you expecting this message?"},
    {"id": "gen_action", "question": "Did you click anything or reply to it?"},
]


def redact_sensitive_text(text: str) -> str:
    """Mask OTP-like codes and long account/card numbers before persistence.

    Never stores real OTPs, UPI PINs, or account numbers.
    """
    cleaned = LONG_ACCOUNT_REGEX.sub("[REDACTED_NUMBER]", text or "")
    # Mask 4-8 digit codes (likely OTP/PIN/verification codes) while keeping short counts or years clear where obvious
    cleaned = OTP_DIGIT_REGEX.sub("[REDACTED_CODE]", cleaned)
    return cleaned.strip()[:1200]


def _bump_risk(current: str, candidate: str) -> str:
    return candidate if RISK_ORDER.get(candidate, 0) > RISK_ORDER.get(current, 0) else current


def _build_follow_ups(category: str) -> list[dict[str, Any]]:
    raw = FOLLOW_UP_TEMPLATES.get(category, DEFAULT_FOLLOW_UPS)
    return [{"id": q["id"], "question": q["question"], "asked": False, "answered": False} for q in raw]


def deterministic_scam_analysis(
    text: str,
    *,
    sender: str | None = None,
    source_app: str | None = None,
    attachment_name: str | None = None,
) -> dict[str, Any]:
    """Pure deterministic scam-risk detector.

    Always serves as the hard security floor independent of any LLM output.
    Never claims an APK binary was scanned when only notification text/filename is present.
    """
    combined = f"{text or ''} {attachment_name or ''}".strip()
    low = combined.lower()

    reasons: list[str] = []
    indicators: list[str] = []
    risk_level = "low"
    category = "benign"
    provenance = "filename_only" if attachment_name and not text else "notification_text"
    urgent_warning: str | None = None

    # 1. Suspicious APK / unknown app installation
    apk_matches = APK_REGEX.findall(combined)
    if apk_matches or "install this app" in low or "unknown sources" in low:
        risk_level = _bump_risk(risk_level, "critical")
        category = "suspicious_apk"
        if apk_matches:
            indicators.append(f"apk_filename:{apk_matches[0]}")
            reasons.append(
                "Message references an APK file attachment. Note: only the notification text/filename was seen; the APK file itself was not scanned."
            )
            provenance = "notification_text_and_filename"
        else:
            indicators.append("unknown_app_install_request")
            reasons.append("Message asks to install an app from outside the official app store.")
        urgent_warning = "Wait Maa, please do not download or open that application."

    # 2. OTP / UPI PIN / password sharing request
    otp_terms = ("share otp", "send otp", "tell me otp", "upi pin", "enter pin", "share your pin", "share password", "cvv", "one time password")
    if any(t in low for t in otp_terms) or ("otp" in low and any(w in low for w in ("share", "send", "tell", "give", "verify", "enter"))):
        risk_level = _bump_risk(risk_level, "critical")
        if category == "benign":
            category = "otp_social_engineering"
        indicators.append("credential_or_otp_request")
        reasons.append("Message asks to share or enter an OTP, UPI PIN, password, or card security code.")
        urgent_warning = urgent_warning or "Wait Maa, please never share any OTP, UPI PIN, or password with anyone."

    # 3. Bank KYC / account blocking threats
    kyc_terms = ("kyc expired", "kyc update", "pan update", "account will be blocked", "account blocked", "account suspended", "sim will be blocked", "electricity bill", "power will be cut", "disconnection tonight")
    if any(t in low for t in kyc_terms):
        risk_level = _bump_risk(risk_level, "high")
        if category == "benign":
            category = "bank_kyc_scam"
        indicators.append("kyc_or_account_threat")
        reasons.append("Message uses KYC expiry, account-blocking, or utility disconnection threats to create panic.")
        urgent_warning = urgent_warning or "Wait Maa, please do not panic or tap anything. Real banks do not threaten instant blocking by message."

    # 4. Suspicious shortened / lookalike URLs
    urls = URL_REGEX.findall(combined)
    if urls:
        for url in urls[:5]:
            ul = url.lower()
            if any(sd in ul for sd in SHORTENER_DOMAINS):
                risk_level = _bump_risk(risk_level, "high")
                indicators.append("shortened_url")
                reasons.append("Message contains a shortened link that hides the real website destination.")
            elif any(k in ul for k in ("kyc", "verify", "update", "reward", "lottery", "refund", "secure-login", "sbi-", "hdfc-", "icici-")):
                risk_level = _bump_risk(risk_level, "high")
                indicators.append("lookalike_phishing_url")
                reasons.append("Message contains a suspicious link mimicking a bank, KYC, refund, or reward page.")
            else:
                risk_level = _bump_risk(risk_level, "medium")
                indicators.append("external_url")
                reasons.append("Message contains an external web link. Do not open it unless you are sure who sent it.")
        if category == "benign":
            category = "phishing_url"
        urgent_warning = urgent_warning or "Wait Maa, please do not open that link."

    # 5. Lottery / prize scams
    lottery_terms = ("you won", "congratulations", "lottery", "lucky draw", "jackpot", "prize money", "claim your prize", "kbc")
    if any(t in low for t in lottery_terms):
        risk_level = _bump_risk(risk_level, "high")
        if category == "benign":
            category = "lottery_scam"
        indicators.append("lottery_or_prize_lure")
        reasons.append("Message promises an unexpected lottery, lucky draw, or prize.")

    # 6. Refund / UPI collect scams
    refund_terms = ("claim refund", "cashback", "approve request", "collect request", "receive money enter pin", "double your money")
    if any(t in low for t in refund_terms):
        risk_level = _bump_risk(risk_level, "high")
        if category == "benign":
            category = "refund_scam"
        indicators.append("refund_or_upi_lure")
        reasons.append("Message uses a refund or cashback lure. You never need a UPI PIN to receive money.")

    # 7. Fake customer care / impersonation / urgency coercion
    urgency_terms = ("immediately", "urgent", "within 2 hours", "within 24 hours", "today only", "last warning", "final notice", "call customer care", "helpline")
    if any(t in low for t in urgency_terms):
        indicators.append("urgency_or_coercion")
        if risk_level == "low":
            risk_level = "medium"
            reasons.append("Message uses urgent or threatening wording to rush a decision.")
        else:
            reasons.append("Message uses urgency and pressure tactics typical of scams.")

    if PHONE_REGEX.search(combined) and any(w in low for w in ("customer care", "helpline", "support", "manager", "bank officer")):
        risk_level = _bump_risk(risk_level, "high")
        if category == "benign":
            category = "impersonation"
        indicators.append("fake_customer_care_number")
        reasons.append("Message provides a mobile number claiming to be bank or customer-care support.")

    if sender and any(w in sender.lower() for w in ("sbi", "hdfc", "icici", "rbi", "income tax", "govt")) and ("apk" in low or "http" in low):
        indicators.append("sender_impersonation_signal")

    if risk_level == "low":
        safe_advice = "This message does not show obvious scam indicators, but still stay careful with unknown senders and never share OTPs or PINs."
        confidence = "medium"
    elif risk_level == "medium":
        safe_advice = "Be cautious, Maa. Do not open links or call numbers in this message until you check with your family."
        confidence = "medium"
    else:
        safe_advice = (
            "Please do not download any file, open any link, call any number, or share any OTP/PIN. "
            "Check with your family or call your bank's official number on the back of your card."
        )
        confidence = "high"

    return {
        "risk_level": risk_level,
        "risk_category": category,
        "reasons": reasons,
        "indicators": sorted(set(indicators)),
        "recommended_action": safe_advice,
        "urgent_warning": urgent_warning,
        "evidence_provenance": provenance,
        "detection_confidence": confidence,
        "redacted_snippet": redact_sensitive_text(combined),
        "follow_up_questions": _build_follow_ups(category) if risk_level != "low" else [],
        "source_app": source_app or "unknown",
    }


async def enrich_scam_analysis_with_groq(
    base_result: dict[str, Any],
    *,
    api_key: str | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """Optional Groq contextual enrichment on already-redacted snippets.

    Deterministic risk level is NEVER lowered by the LLM.
    """
    key = api_key if api_key is not None else os.environ.get("GROQ_API_KEY", "").strip()
    if not key or not base_result.get("redacted_snippet"):
        return base_result
    chosen_model = model or os.environ.get("GROQ_MODEL", DEFAULT_GROQ_MODEL)
    prompt = (
        "Analyze this REDACTED message snippet for scams targeting an elderly Indian parent. "
        "Respond ONLY with JSON: {\"extra_risk_level\": \"low|medium|high|critical\", "
        "\"extra_reason\": string or null, \"recommended_action\": string or null}. "
        "Never ask for OTP/PIN/passwords. Never say an APK file was scanned."
    )
    try:
        async with httpx.AsyncClient(timeout=6) as client:
            r = await client.post(
                GROQ_API_URL,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={
                    "model": chosen_model,
                    "temperature": 0.1,
                    "max_tokens": 220,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": prompt},
                        {"role": "user", "content": base_result["redacted_snippet"]},
                    ],
                },
            )
            if r.status_code != 200:
                return base_result
            parsed = json.loads(r.json()["choices"][0]["message"]["content"])
            if not isinstance(parsed, dict):
                return base_result
            llm_level = str(parsed.get("extra_risk_level", "low")).lower()
            if llm_level in RISK_ORDER:
                base_result["risk_level"] = _bump_risk(base_result["risk_level"], llm_level)
            extra_reason = parsed.get("extra_reason")
            if isinstance(extra_reason, str) and extra_reason.strip():
                base_result["reasons"].append(extra_reason.strip()[:280])
            rec = parsed.get("recommended_action")
            if isinstance(rec, str) and rec.strip():
                base_result["recommended_action"] = rec.strip()[:350]
    except Exception:
        return base_result
    return base_result
