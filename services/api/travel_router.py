import os
import urllib.parse
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from db import get_db
from events import hub
from models import TravelRequest, User
from security import emit_activity, get_current_user, record_audit, require_mother_or_authorized_son

router = APIRouter(prefix="/api/v1/travel", tags=["travel"])

ESTIMATE_TTL_MINUTES = 5
MANUAL_HANDOFF_TTL_MINUTES = 15

ACTIVE_TRAVEL_STATES = (
    "DESTINATION_REQUIRED",
    "LOCATION_RESOLUTION",
    "UBER_HANDOFF_WAITING_FARE",
    "AWAITING_CONFIRMATION",
    "UBER_HANDOFF_BOOKING",
    "BOOKING",
)

# Verified well-known Bengaluru temple coordinates (only used when user explicitly names the temple)
KNOWN_TEMPLES: dict[str, dict[str, Any]] = {
    "iskcon": {
        "name": "ISKCON Temple, Rajajinagar",
        "address": "Hare Krishna Hill, Chord Rd, Rajajinagar, Bengaluru, Karnataka 560010",
        "lat": 13.0098,
        "lng": 77.5511,
    },
    "iskcon temple": {
        "name": "ISKCON Temple, Rajajinagar",
        "address": "Hare Krishna Hill, Chord Rd, Rajajinagar, Bengaluru, Karnataka 560010",
        "lat": 13.0098,
        "lng": 77.5511,
    },
    "iskan": {
        "name": "ISKCON Temple, Rajajinagar",
        "address": "Hare Krishna Hill, Chord Rd, Rajajinagar, Bengaluru, Karnataka 560010",
        "lat": 13.0098,
        "lng": 77.5511,
    },
    "iskon": {
        "name": "ISKCON Temple, Rajajinagar",
        "address": "Hare Krishna Hill, Chord Rd, Rajajinagar, Bengaluru, Karnataka 560010",
        "lat": 13.0098,
        "lng": 77.5511,
    },
    "iscon": {
        "name": "ISKCON Temple, Rajajinagar",
        "address": "Hare Krishna Hill, Chord Rd, Rajajinagar, Bengaluru, Karnataka 560010",
        "lat": 13.0098,
        "lng": 77.5511,
    },
    "ಇಸ್ಕಾನ್": {
        "name": "ISKCON Temple, Rajajinagar",
        "address": "Hare Krishna Hill, Chord Rd, Rajajinagar, Bengaluru, Karnataka 560010",
        "lat": 13.0098,
        "lng": 77.5511,
    },
    "इस्कॉन": {
        "name": "ISKCON Temple, Rajajinagar",
        "address": "Hare Krishna Hill, Chord Rd, Rajajinagar, Bengaluru, Karnataka 560010",
        "lat": 13.0098,
        "lng": 77.5511,
    },
    "इस्कन": {
        "name": "ISKCON Temple, Rajajinagar",
        "address": "Hare Krishna Hill, Chord Rd, Rajajinagar, Bengaluru, Karnataka 560010",
        "lat": 13.0098,
        "lng": 77.5511,
    },
    "bull temple": {
        "name": "Dodda Ganapathi & Bull Temple, Basavanagudi",
        "address": "Bull Temple Rd, Basavanagudi, Bengaluru, Karnataka 560004",
        "lat": 12.9419,
        "lng": 77.5681,
    },
    "gavi gangadhareshwara": {
        "name": "Gavi Gangadhareshwara Temple",
        "address": "Gavipura, Kempegowda Nagar, Bengaluru, Karnataka 560019",
        "lat": 12.9465,
        "lng": 77.5635,
    },
    "banashankari": {
        "name": "Banashankari Amma Temple",
        "address": "Kanakapura Rd, Banashankari, Bengaluru, Karnataka 560070",
        "lat": 12.9177,
        "lng": 77.5738,
    },
}


def _utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def build_uber_deep_link(
    pickup_lat: float | None,
    pickup_lng: float | None,
    pickup_label: str | None,
    dest_lat: float,
    dest_lng: float,
    dest_name: str,
    dest_address: str | None = None,
) -> str:
    params: dict[str, str] = {
        "action": "setPickup",
        "dropoff[latitude]": str(dest_lat),
        "dropoff[longitude]": str(dest_lng),
        "dropoff[nickname]": dest_name,
    }
    if dest_address:
        params["dropoff[formatted_address]"] = dest_address
    if pickup_lat is not None and pickup_lng is not None:
        params["pickup[latitude]"] = str(pickup_lat)
        params["pickup[longitude]"] = str(pickup_lng)
        if pickup_label:
            params["pickup[nickname]"] = pickup_label
    else:
        params["pickup"] = "my_location"
    return "https://m.uber.com/ul/?" + urllib.parse.urlencode(params)


def resolve_temple_destination(query: str) -> dict[str, Any] | None:
    cleaned = query.strip().lower()
    if not cleaned or cleaned in ("temple", "the temple", "mandir", "devasthana", "ದೇವಸ್ಥಾನ"):
        return None
    for key, info in KNOWN_TEMPLES.items():
        if key in cleaned:
            return dict(info)
    return None


def fetch_uber_auto_estimate(
    pickup_lat: float,
    pickup_lng: float,
    dest_lat: float,
    dest_lng: float,
) -> dict[str, Any]:
    """Use official Uber Price Estimates API only when UBER_SERVER_TOKEN is configured.

    Never fabricates or guesses a fare.
    """
    server_token = os.environ.get("UBER_SERVER_TOKEN", "").strip()
    if not server_token:
        return {
            "available": False,
            "source": "deep_link_only",
            "reason": "Official Uber API server token is not configured on the backend.",
        }
    try:
        r = httpx.get(
            "https://api.uber.com/v1.2/estimates/price",
            headers={"Authorization": f"Token {server_token}"},
            params={
                "start_latitude": pickup_lat,
                "start_longitude": pickup_lng,
                "end_latitude": dest_lat,
                "end_longitude": dest_lng,
            },
            timeout=8,
        )
        if r.status_code != 200:
            return {
                "available": False,
                "source": "unavailable",
                "reason": f"Uber API returned HTTP {r.status_code}.",
            }
        prices = r.json().get("prices", [])
        auto = next(
            (p for p in prices if "auto" in str(p.get("display_name", "")).lower()),
            prices[0] if prices else None,
        )
        if not auto:
            return {
                "available": False,
                "source": "unavailable",
                "reason": "No Uber Auto estimate returned for this route.",
            }
        return {
            "available": True,
            "source": "uber_api",
            "vehicle_category": auto.get("display_name", "Uber Auto"),
            "estimate": auto.get("estimate"),
            "currency": auto.get("currency_code", "INR"),
            "availability_status": "estimate_available_only",
        }
    except Exception as exc:
        return {
            "available": False,
            "source": "unavailable",
            "reason": str(exc),
        }


def _travel_out(t: TravelRequest) -> dict[str, Any]:
    return {
        "id": str(t.id),
        "mother_id": str(t.mother_id),
        "state": t.state,
        "destination_name": t.destination_name,
        "destination_address": t.destination_address,
        "pickup_label": t.pickup_label,
        "vehicle_category": t.vehicle_category,
        "currency": t.currency,
        "fare_estimate_text": t.fare_estimate_text,
        "reported_fare_amount": t.reported_fare_amount,
        "fare_reported_at": _utc(t.fare_reported_at).isoformat() if t.fare_reported_at else None,
        "estimate_source": t.estimate_source,
        "provider": t.provider or "uber",
        "handoff_count": t.handoff_count or 0,
        "estimate_retrieved_at": _utc(t.estimate_retrieved_at).isoformat() if t.estimate_retrieved_at else None,
        "estimate_expires_at": _utc(t.estimate_expires_at).isoformat() if t.estimate_expires_at else None,
        "uber_deep_link": t.uber_deep_link,
        "confirmed_at": _utc(t.confirmed_at).isoformat() if t.confirmed_at else None,
        "user_reported_outcome": t.user_reported_outcome,
        "outcome_reported_at": _utc(t.outcome_reported_at).isoformat() if t.outcome_reported_at else None,
        "booking_verified_by_provider": bool(t.booking_verified_by_provider),
        "booking_reference": t.booking_reference,
        "failure_reason": t.failure_reason,
        "created_at": (_utc(t.created_at) or datetime.now(UTC)).isoformat(),
        "updated_at": (_utc(t.updated_at) or datetime.now(UTC)).isoformat(),
    }


class TravelStartRequest(BaseModel):
    mother_id: uuid.UUID
    destination_query: str | None = Field(default=None, max_length=200)
    pickup_lat: float | None = None
    pickup_lng: float | None = None
    pickup_label: str | None = Field(default=None, max_length=200)
    idempotency_key: str | None = Field(default=None, max_length=128)


class TravelConfirmRequest(BaseModel):
    explicit_confirmation: bool = False


class TravelReportFareRequest(BaseModel):
    amount: int = Field(..., gt=0, le=50000)
    currency: str = Field(default="INR", max_length=8)


class TravelOutcomeReportRequest(BaseModel):
    outcome: str  # booked | cancelled


class TravelBookingResultRequest(BaseModel):
    status: str  # handoff_opened | booked | failed
    booking_reference: str | None = Field(default=None, max_length=128)
    failure_reason: str | None = Field(default=None, max_length=400)


@router.post("/start", status_code=201)
def start_travel_flow(
    payload: TravelStartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role != "mother" or user.id != payload.mother_id:
        raise HTTPException(status_code=403, detail="Only the mother may initiate her temple travel request.")

    if payload.idempotency_key:
        existing = db.query(TravelRequest).filter(TravelRequest.idempotency_key == payload.idempotency_key).first()
        if existing is not None:
            return _travel_out(existing)

    now = datetime.now(UTC)
    resolved = resolve_temple_destination(payload.destination_query or "")

    # Missing or ambiguous destination -> DESTINATION_REQUIRED (never guess nearest temple!)
    if resolved is None:
        tr = TravelRequest(
            mother_id=payload.mother_id,
            state="DESTINATION_REQUIRED",
            destination_name=payload.destination_query,
            estimate_source="unavailable",
            idempotency_key=payload.idempotency_key,
            created_at=now,
            updated_at=now,
        )
        db.add(tr)
        record_audit(db, actor_id=user.id, action="travel.destination_required", resource_type="travel_request", resource_id=str(payload.mother_id))
        db.commit()
        db.refresh(tr)
        return _travel_out(tr)

    # Missing pickup coordinates -> LOCATION_RESOLUTION
    if payload.pickup_lat is None or payload.pickup_lng is None:
        deep_link = build_uber_deep_link(
            None, None, payload.pickup_label,
            resolved["lat"], resolved["lng"], resolved["name"], resolved["address"],
        )
        tr = TravelRequest(
            mother_id=payload.mother_id,
            state="LOCATION_RESOLUTION",
            destination_name=resolved["name"],
            destination_address=resolved["address"],
            destination_lat=str(resolved["lat"]),
            destination_lng=str(resolved["lng"]),
            pickup_label=payload.pickup_label,
            uber_deep_link=deep_link,
            estimate_source="deep_link_only",
            idempotency_key=payload.idempotency_key,
            created_at=now,
            updated_at=now,
        )
        db.add(tr)
        db.commit()
        db.refresh(tr)
        return _travel_out(tr)

    # We have verified pickup + destination -> request official estimate (never fabricate!)
    est = fetch_uber_auto_estimate(payload.pickup_lat, payload.pickup_lng, resolved["lat"], resolved["lng"])
    deep_link = build_uber_deep_link(
        payload.pickup_lat, payload.pickup_lng, payload.pickup_label or "Current location",
        resolved["lat"], resolved["lng"], resolved["name"], resolved["address"],
    )
    tr = TravelRequest(
        mother_id=payload.mother_id,
        state="AWAITING_CONFIRMATION",
        destination_name=resolved["name"],
        destination_address=resolved["address"],
        destination_lat=str(resolved["lat"]),
        destination_lng=str(resolved["lng"]),
        pickup_label=payload.pickup_label or "Current location",
        pickup_lat=str(payload.pickup_lat),
        pickup_lng=str(payload.pickup_lng),
        vehicle_category=est.get("vehicle_category", "Uber Auto"),
        currency=est.get("currency", "INR"),
        fare_estimate_text=est.get("estimate") if est.get("available") else None,
        estimate_source=est.get("source", "deep_link_only"),
        estimate_retrieved_at=now if est.get("available") else None,
        estimate_expires_at=(now + timedelta(minutes=ESTIMATE_TTL_MINUTES)) if est.get("available") else None,
        uber_deep_link=deep_link,
        failure_reason=None if est.get("available") else est.get("reason"),
        idempotency_key=payload.idempotency_key,
        created_at=now,
        updated_at=now,
    )
    db.add(tr)
    record_audit(
        db,
        actor_id=user.id,
        action="travel.estimate_requested",
        resource_type="travel_request",
        resource_id=str(tr.id),
        details={"source": tr.estimate_source, "fare_available": bool(est.get("available"))},
    )
    emit_activity(
        db,
        mother_id=payload.mother_id,
        voice_session_id=tr.voice_session_id,
        event_type="travel.requested",
        summary=f"Requested ride to {tr.destination_name or 'temple'}",
        consent_key="activity_sharing",
        details={"travel_id": str(tr.id), "state": tr.state},
    )
    db.commit()
    db.refresh(tr)
    hub.publish(str(payload.mother_id), "travel.awaiting_confirmation", {"travel_id": str(tr.id)})
    return _travel_out(tr)


@router.get("/active")
def get_active_travel_request(
    mother_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_mother_or_authorized_son(db, user, mother_id)
    tr = (
        db.query(TravelRequest)
        .filter(
            TravelRequest.mother_id == mother_id,
            TravelRequest.state.in_(ACTIVE_TRAVEL_STATES),
        )
        .order_by(TravelRequest.updated_at.desc())
        .first()
    )
    return {"active": _travel_out(tr) if tr else None}


@router.post("/{travel_id}/handoff")
def initiate_uber_fare_handoff(
    travel_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tr = db.get(TravelRequest, travel_id)
    if tr is None:
        raise HTTPException(status_code=404, detail="Travel request not found.")
    if user.role != "mother" or user.id != tr.mother_id:
        raise HTTPException(status_code=403, detail="Only the mother may open Uber for her travel request.")
    if tr.state not in ("AWAITING_CONFIRMATION", "UBER_HANDOFF_WAITING_FARE", "LOCATION_RESOLUTION"):
        raise HTTPException(status_code=409, detail=f"Cannot start Uber handoff from state '{tr.state}'.")
    if not tr.uber_deep_link:
        raise HTTPException(status_code=409, detail="Verified Uber deep link is not available yet.")

    now = datetime.now(UTC)
    if tr.estimate_expires_at is not None and (_utc(tr.estimate_expires_at) or now) <= now:
        tr.state = "FAILED"
        tr.failure_reason = "Travel request expired. Please start a fresh temple travel request."
        tr.updated_at = now
        db.commit()
        raise HTTPException(status_code=409, detail=tr.failure_reason)

    tr.state = "UBER_HANDOFF_WAITING_FARE"
    tr.provider = "uber"
    tr.handoff_count = (tr.handoff_count or 0) + 1
    tr.estimate_expires_at = now + timedelta(minutes=MANUAL_HANDOFF_TTL_MINUTES)
    tr.booking_verified_by_provider = False
    tr.updated_at = now
    record_audit(
        db,
        actor_id=user.id,
        action="travel.uber_handoff_initiated",
        resource_type="travel_request",
        resource_id=str(tr.id),
        details={"handoff_count": tr.handoff_count, "provider": "uber"},
    )
    db.commit()
    db.refresh(tr)
    hub.publish(str(tr.mother_id), "travel.uber_handoff_waiting_fare", {"travel_id": str(tr.id)})
    return _travel_out(tr)


@router.post("/{travel_id}/report-fare")
def report_manual_uber_fare(
    travel_id: uuid.UUID,
    payload: TravelReportFareRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Persist a user-reported Uber fare with explicit provenance.

    Never stores a manually reported fare as an official Uber API estimate,
    and never treats a fare report as booking confirmation.
    """
    tr = db.get(TravelRequest, travel_id)
    if tr is None:
        raise HTTPException(status_code=404, detail="Travel request not found.")
    if user.role != "mother" or user.id != tr.mother_id:
        raise HTTPException(status_code=403, detail="Only the mother may report the fare she saw in Uber.")
    if tr.state not in ("UBER_HANDOFF_WAITING_FARE", "AWAITING_CONFIRMATION"):
        raise HTTPException(status_code=409, detail=f"Cannot report fare in state '{tr.state}'.")

    now = datetime.now(UTC)
    if tr.estimate_expires_at is not None and (_utc(tr.estimate_expires_at) or now) <= now:
        tr.state = "FAILED"
        tr.failure_reason = "Travel request expired before fare was reported. Please start again."
        tr.updated_at = now
        db.commit()
        raise HTTPException(status_code=409, detail=tr.failure_reason)

    currency = payload.currency.strip().upper()
    if currency != "INR":
        raise HTTPException(status_code=400, detail="Only INR fares are supported for Uber Auto in India.")

    tr.reported_fare_amount = payload.amount
    tr.fare_estimate_text = f"₹{payload.amount}"
    tr.currency = "INR"
    tr.estimate_source = "user_reported"
    tr.provider = "uber"
    tr.fare_reported_at = now
    tr.estimate_retrieved_at = now
    tr.estimate_expires_at = now + timedelta(minutes=MANUAL_HANDOFF_TTL_MINUTES)
    tr.confirmed_at = None
    tr.booking_verified_by_provider = False
    tr.state = "AWAITING_CONFIRMATION"
    tr.failure_reason = None
    tr.updated_at = now
    record_audit(
        db,
        actor_id=user.id,
        action="travel.fare_reported",
        resource_type="travel_request",
        resource_id=str(tr.id),
        details={
            "amount": payload.amount,
            "currency": "INR",
            "source": "user_reported",
            "provider": "uber",
        },
    )
    emit_activity(
        db,
        mother_id=tr.mother_id,
        voice_session_id=tr.voice_session_id,
        event_type="travel.fare_reported",
        summary=f"Reported Uber fare: ₹{payload.amount} ({tr.destination_name or 'temple'})",
        consent_key="activity_sharing",
        details={"travel_id": str(tr.id), "amount": payload.amount, "source": "user_reported"},
    )
    db.commit()
    db.refresh(tr)
    hub.publish(str(tr.mother_id), "travel.fare_reported", {"travel_id": str(tr.id), "amount": payload.amount})
    return _travel_out(tr)


@router.post("/{travel_id}/confirm")
def confirm_booking(
    travel_id: uuid.UUID,
    payload: TravelConfirmRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tr = db.get(TravelRequest, travel_id)
    if tr is None:
        raise HTTPException(status_code=404, detail="Travel request not found.")
    if user.role != "mother" or user.id != tr.mother_id:
        raise HTTPException(status_code=403, detail="Only the mother may confirm her booking.")
    if tr.state != "AWAITING_CONFIRMATION":
        raise HTTPException(status_code=409, detail=f"Cannot confirm booking in state '{tr.state}'.")
    if not payload.explicit_confirmation:
        raise HTTPException(status_code=400, detail="Explicit confirmation is required before booking.")
    if tr.estimate_expires_at is not None and (_utc(tr.estimate_expires_at) or datetime.now(UTC)) <= datetime.now(UTC):
        tr.state = "FARE_ESTIMATE"
        tr.failure_reason = "Fare estimate expired. Please request a fresh estimate before booking."
        tr.updated_at = datetime.now(UTC)
        db.commit()
        raise HTTPException(status_code=409, detail=tr.failure_reason)

    now = datetime.now(UTC)
    tr.confirmed_at = now
    tr.booking_verified_by_provider = False
    if tr.estimate_source == "user_reported":
        tr.state = "UBER_HANDOFF_BOOKING"
        tr.handoff_count = (tr.handoff_count or 0) + 1
        audit_action = "travel.booking_confirmed_manual_handoff"
    else:
        tr.state = "BOOKING"
        audit_action = "travel.booking_confirmed"
    tr.updated_at = now
    record_audit(db, actor_id=user.id, action=audit_action, resource_type="travel_request", resource_id=str(tr.id))
    emit_activity(
        db,
        mother_id=tr.mother_id,
        voice_session_id=tr.voice_session_id,
        event_type="travel.confirmed",
        summary=f"Confirmed opening Uber for {tr.destination_name or 'temple'}",
        consent_key="activity_sharing",
        details={"travel_id": str(tr.id), "state": tr.state},
    )
    db.commit()
    db.refresh(tr)
    hub.publish(str(tr.mother_id), f"travel.{tr.state.lower()}", {"travel_id": str(tr.id)})
    return _travel_out(tr)


@router.post("/{travel_id}/report-outcome")
def report_user_booking_outcome(
    travel_id: uuid.UUID,
    payload: TravelOutcomeReportRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Record mother's self-reported outcome after returning from Uber.

    Never transitions to provider-verified BOOKED state or sets
    booking_verified_by_provider=True.
    """
    tr = db.get(TravelRequest, travel_id)
    if tr is None:
        raise HTTPException(status_code=404, detail="Travel request not found.")
    if user.role != "mother" or user.id != tr.mother_id:
        raise HTTPException(status_code=403, detail="Only the mother may report her booking outcome.")
    if tr.state not in ("UBER_HANDOFF_BOOKING", "BOOKING"):
        raise HTTPException(status_code=409, detail=f"Cannot report booking outcome from state '{tr.state}'.")

    choice = payload.outcome.strip().lower()
    if choice not in ("booked", "cancelled"):
        raise HTTPException(status_code=400, detail="Outcome must be 'booked' or 'cancelled'.")

    now = datetime.now(UTC)
    if choice == "booked":
        tr.state = "USER_REPORTED_BOOKED"
        tr.user_reported_outcome = "user_reported_booked"
    else:
        tr.state = "USER_REPORTED_CANCELLED"
        tr.user_reported_outcome = "user_reported_cancelled"
    tr.outcome_reported_at = now
    tr.booking_verified_by_provider = False
    tr.updated_at = now
    record_audit(
        db,
        actor_id=user.id,
        action=f"travel.outcome.{tr.user_reported_outcome}",
        resource_type="travel_request",
        resource_id=str(tr.id),
        details={"provider_verified": False},
    )
    emit_activity(
        db,
        mother_id=tr.mother_id,
        voice_session_id=tr.voice_session_id,
        event_type=f"travel.{tr.user_reported_outcome}",
        summary=(
            f"Reported booking Uber ride to {tr.destination_name or 'temple'} (not provider-verified)"
            if choice == "booked"
            else f"Reported cancelling Uber ride to {tr.destination_name or 'temple'}"
        ),
        consent_key="activity_sharing",
        details={"travel_id": str(tr.id), "provider_verified": False},
    )
    db.commit()
    db.refresh(tr)
    hub.publish(str(tr.mother_id), f"travel.{tr.user_reported_outcome}", {"travel_id": str(tr.id)})
    return _travel_out(tr)


@router.post("/{travel_id}/cancel")
def cancel_travel_flow(
    travel_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tr = db.get(TravelRequest, travel_id)
    if tr is None:
        raise HTTPException(status_code=404, detail="Travel request not found.")
    if user.role != "mother" or user.id != tr.mother_id:
        raise HTTPException(status_code=403, detail="Only the mother may cancel her travel request.")
    tr.state = "CANCELLED"
    tr.confirmed_at = None
    tr.updated_at = datetime.now(UTC)
    record_audit(db, actor_id=user.id, action="travel.cancelled", resource_type="travel_request", resource_id=str(tr.id))
    emit_activity(
        db,
        mother_id=tr.mother_id,
        voice_session_id=tr.voice_session_id,
        event_type="travel.cancelled",
        summary=f"Cancelled temple ride request ({tr.destination_name or 'temple'})",
        consent_key="activity_sharing",
        details={"travel_id": str(tr.id)},
    )
    db.commit()
    db.refresh(tr)
    hub.publish(str(tr.mother_id), "travel.cancelled", {"travel_id": str(tr.id)})
    return _travel_out(tr)


@router.post("/{travel_id}/result")
def record_booking_result(
    travel_id: uuid.UUID,
    payload: TravelBookingResultRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tr = db.get(TravelRequest, travel_id)
    if tr is None:
        raise HTTPException(status_code=404, detail="Travel request not found.")
    if user.role != "mother" or user.id != tr.mother_id:
        raise HTTPException(status_code=403, detail="Unauthorized.")
    if tr.state != "BOOKING":
        raise HTTPException(status_code=409, detail=f"Booking result cannot be recorded from state '{tr.state}'.")
    now = datetime.now(UTC)
    if payload.status == "booked":
        tr.state = "BOOKED"
        tr.booking_reference = payload.booking_reference
    elif payload.status == "handoff_opened":
        tr.state = "BOOKING"
        tr.failure_reason = "Handed off to Uber app confirmation screen."
    else:
        tr.state = "FAILED"
        tr.failure_reason = payload.failure_reason or "Booking could not be completed."
    tr.updated_at = now
    record_audit(db, actor_id=user.id, action=f"travel.result.{tr.state.lower()}", resource_type="travel_request", resource_id=str(tr.id))
    db.commit()
    db.refresh(tr)
    return _travel_out(tr)


@router.get("/{travel_id}")
def get_travel_status(
    travel_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tr = db.get(TravelRequest, travel_id)
    if tr is None:
        raise HTTPException(status_code=404, detail="Travel request not found.")
    require_mother_or_authorized_son(db, user, tr.mother_id)
    return _travel_out(tr)
