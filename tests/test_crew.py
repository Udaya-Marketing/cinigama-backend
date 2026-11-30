import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_full_crew_teams_locations_availability_and_payments_workflow(
    client: AsyncClient,
    test_event,
    organiser_headers: dict,
):
    # 1. Create modifiable Team Types
    tt_photo_res = await client.post(
        "/api/v1/team-types",
        json={"name": "Candid Photography", "description": "Candid event coverage"},
        headers=organiser_headers,
    )
    assert tt_photo_res.status_code == 201
    tt_photo_id = tt_photo_res.json()["data"]["id"]

    tt_catering_res = await client.post(
        "/api/v1/team-types",
        json={"name": "Catering", "description": "Food & beverage service"},
        headers=organiser_headers,
    )
    assert tt_catering_res.status_code == 201
    tt_catering_id = tt_catering_res.json()["data"]["id"]

    tt_dance_res = await client.post(
        "/api/v1/team-types",
        json={"name": "Dance-2", "description": "Secondary dance troupe"},
        headers=organiser_headers,
    )
    assert tt_dance_res.status_code == 201
    tt_dance_id = tt_dance_res.json()["data"]["id"]

    # Modify Team Type name
    tt_upd = await client.patch(
        f"/api/v1/team-types/{tt_dance_id}",
        json={"name": "Dance Troupe B"},
        headers=organiser_headers,
    )
    assert tt_upd.status_code == 200
    assert tt_upd.json()["data"]["name"] == "Dance Troupe B"

    # 2. Create Workers (individuals with mobile, email, address)
    w1_res = await client.post(
        "/api/v1/workers",
        json={
            "full_name": "Arun Kumar",
            "mobile": "+919876543210",
            "email": "arun@example.com",
            "address": "12 Gandhi Road, Namakkal",
        },
        headers=organiser_headers,
    )
    assert w1_res.status_code == 201
    w1_id = w1_res.json()["data"]["id"]

    w2_res = await client.post(
        "/api/v1/workers",
        json={
            "full_name": "Karthik Raja",
            "mobile": "+919876543211",
            "email": "karthik@example.com",
            "address": "45 Anna Salai, Salem",
        },
        headers=organiser_headers,
    )
    assert w2_res.status_code == 201
    w2_id = w2_res.json()["data"]["id"]

    # 3. Add multiple Event Locations (Engagement, Reception)
    loc1_res = await client.post(
        f"/api/v1/events/{test_event.id}/locations",
        json={
            "event_type": "Engagement",
            "event_time": "9 AM to 1 PM",
            "assemble_time": "8:30 AM",
            "venue_name": "Kurinji Mahal",
            "location": "Kurinji Mahal, Namakkal",
        },
        headers=organiser_headers,
    )
    assert loc1_res.status_code == 201
    loc1_id = loc1_res.json()["data"]["id"]
    assert loc1_res.json()["data"]["assemble_time"] == "8:30 AM"

    loc2_res = await client.post(
        f"/api/v1/events/{test_event.id}/locations",
        json={
            "event_type": "Reception",
            "event_time": "6 PM to 10 PM",
            "assemble_time": "5:15 PM",
            "venue_name": "Kurinji Mahal",
            "location": "Kurinji Mahal, Namakkal",
        },
        headers=organiser_headers,
    )
    assert loc2_res.status_code == 201

    # 4. Assign Event Manager & Event Coordinator
    mgr_res = await client.post(
        f"/api/v1/events/{test_event.id}/management-staff",
        json={"worker_id": w2_id, "role": "event_manager"},
        headers=organiser_headers,
    )
    assert mgr_res.status_code == 201
    assert mgr_res.json()["data"]["role"] == "event_manager"

    # 5. Create Event Teams with Team Coordinator
    team1_res = await client.post(
        f"/api/v1/events/{test_event.id}/teams",
        json={
            "team_type_id": tt_photo_id,
            "location_id": loc1_id,
            "coordinator_id": w2_id,
        },
        headers=organiser_headers,
    )
    assert team1_res.status_code == 201
    team1_id = team1_res.json()["data"]["id"]
    assert team1_res.json()["data"]["coordinator"]["id"] == w2_id

    # 6. Assign Worker 1 to Candid Photography in Event 1
    assign1_res = await client.post(
        f"/api/v1/events/{test_event.id}/crew",
        json={
            "team_id": team1_id,
            "worker_id": w1_id,
            "location_id": loc1_id,
            "role_in_team": "Lead Candid Photographer",
        },
        headers=organiser_headers,
    )
    assert assign1_res.status_code == 201
    assign1_data = assign1_res.json()["data"]
    conf_token = assign1_data["confirmation_token"]
    assert assign1_data["availability_status"] == "pending"
    assert assign1_data["terms_accepted"] is False

    # 7. Confirm availability (must reject if terms_accepted=False)
    bad_confirm = await client.post(
        f"/api/v1/crew/confirm/{conf_token}",
        json={"availability_status": "confirmed", "terms_accepted": False},
    )
    assert bad_confirm.status_code == 400

    # Confirm with terms_accepted=True -> stores timestamp
    good_confirm = await client.post(
        f"/api/v1/crew/confirm/{conf_token}",
        json={"availability_status": "confirmed", "terms_accepted": True, "notes": "Will arrive at 8:30 AM"},
    )
    assert good_confirm.status_code == 200
    conf_data = good_confirm.json()["data"]
    assert conf_data["availability_status"] == "confirmed"
    assert conf_data["terms_accepted"] is True
    assert conf_data["terms_accepted_at"] is not None

    # 8. Create second event and assign SAME worker to Catering team!
    ev2_res = await client.post(
        "/api/v1/events",
        json={"name": "Corporate Dinner 2026"},
        headers=organiser_headers,
    )
    assert ev2_res.status_code == 201
    ev2_id = ev2_res.json()["data"]["id"]

    team2_res = await client.post(
        f"/api/v1/events/{ev2_id}/teams",
        json={"team_type_id": tt_catering_id},
        headers=organiser_headers,
    )
    assert team2_res.status_code == 201
    team2_id = team2_res.json()["data"]["id"]

    assign2_res = await client.post(
        f"/api/v1/events/{ev2_id}/crew",
        json={
            "team_id": team2_id,
            "worker_id": w1_id,
            "role_in_team": "Catering Supervisor",
        },
        headers=organiser_headers,
    )
    assert assign2_res.status_code == 201

    # Verify cross-event history shows Worker 1 worked in BOTH Candid Photography & Catering
    hist_res = await client.get(f"/api/v1/workers/{w1_id}/history", headers=organiser_headers)
    assert hist_res.status_code == 200
    history = hist_res.json()["data"]
    assert len(history) == 2
    team_types_worked = {h["team_type_name"] for h in history}
    assert "Candid Photography" in team_types_worked
    assert "Catering" in team_types_worked

    # 9. Payments: Individual & Team (advance, remaining, balance transaction, refund)
    pay_ind_res = await client.post(
        f"/api/v1/events/{test_event.id}/payments",
        json={
            "payment_scope": "individual",
            "worker_id": w1_id,
            "total_amount": 10000.0,
            "advance_paid": 3000.0,
            "notes": "Candid photography fee",
        },
        headers=organiser_headers,
    )
    assert pay_ind_res.status_code == 201
    pay_ind = pay_ind_res.json()["data"]
    assert pay_ind["remaining_amount"] == 7000.0
    assert pay_ind["payment_status"] == "partial"
    assert len(pay_ind["transactions"]) == 1
    pay_ind_id = pay_ind["id"]

    # Record balance payment transaction
    tx_bal_res = await client.post(
        f"/api/v1/events/{test_event.id}/payments/{pay_ind_id}/transactions",
        json={
            "transaction_type": "balance",
            "amount": 7000.0,
            "payment_method": "upi",
            "reference_no": "UPI123456",
        },
        headers=organiser_headers,
    )
    assert tx_bal_res.status_code == 201
    pay_paid = tx_bal_res.json()["data"]
    assert pay_paid["advance_paid"] == 10000.0
    assert pay_paid["remaining_amount"] == 0.0
    assert pay_paid["payment_status"] == "paid"
    assert len(pay_paid["transactions"]) == 2

    # Team payment + refund
    pay_team_res = await client.post(
        f"/api/v1/events/{test_event.id}/payments",
        json={
            "payment_scope": "team",
            "team_id": team1_id,
            "total_amount": 50000.0,
            "advance_paid": 20000.0,
        },
        headers=organiser_headers,
    )
    assert pay_team_res.status_code == 201
    pay_team_id = pay_team_res.json()["data"]["id"]

    tx_ref_res = await client.post(
        f"/api/v1/events/{test_event.id}/payments/{pay_team_id}/transactions",
        json={
            "transaction_type": "refund",
            "amount": 5000.0,
            "payment_method": "bank_transfer",
            "notes": "Reduced team size",
        },
        headers=organiser_headers,
    )
    assert tx_ref_res.status_code == 201
    pay_ref = tx_ref_res.json()["data"]
    assert pay_ref["refund_amount"] == 5000.0
    assert pay_ref["refund_status"] == "processed"
    assert pay_ref["payment_status"] == "refunded"
