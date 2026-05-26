#!/usr/bin/env python3
"""
Meeting feature integration test for Hermes Group Chat.
Tests the full meeting lifecycle via WebSocket.
"""

import asyncio
import json
import sys
import time
import httpx

BACKEND_URL = "http://localhost:19000"
WS_URL = "ws://localhost:19000/ws"

# We'll use real agents for the test
TEST_GROUP_NAME = "Meeting Test Group"
TEST_TOPIC = "如何提高团队协作效率"
TEST_HOST = "houxing"  # Use a real profile as host

events_received = []
speaker_chunks = {}  # profile -> accumulated content
current_speaker = None
meeting_complete = False
errors = []


async def test_meeting():
    import websockets

    # Step 1: Create a test group with real agents via REST API
    print("=" * 60)
    print("STEP 1: Creating test group via REST API")
    print("=" * 60)

    async with httpx.AsyncClient(timeout=30) as client:
        # First check available profiles
        resp = await client.get(f"{BACKEND_URL}/api/profiles/")
        profiles = resp.json()
        profile_names = [p["name"] for p in profiles if p.get("is_running")]
        print(f"  Available running profiles: {profile_names}")

        if len(profile_names) < 2:
            print("  ERROR: Need at least 2 running profiles for meeting test")
            return False

        # Use first 3 running profiles
        test_members = profile_names[:3]
        host_agent = test_members[0]
        print(f"  Using members: {test_members}")
        print(f"  Host agent: {host_agent}")

        # Create a new test group
        group_data = {
            "name": TEST_GROUP_NAME,
            "description": "Integration test for meeting feature",
            "members": test_members
        }
        resp = await client.post(f"{BACKEND_URL}/api/groups/", json=group_data)
        if resp.status_code != 200:
            print(f"  ERROR creating group: {resp.status_code} {resp.text}")
            return False

        group = resp.json()
        group_id = group["id"]
        print(f"  Created group: id={group_id}, name={group['name']}")
        print(f"  Members: {group.get('members', [])}")

    # Step 2: Connect via WebSocket and test meeting
    print("\n" + "=" * 60)
    print("STEP 2: Testing meeting via WebSocket")
    print("=" * 60)

    start_time = time.time()

    async with websockets.connect(WS_URL) as ws:
        # Subscribe to the group
        await ws.send(json.dumps({
            "type": "subscribe",
            "group_id": group_id
        }))
        msg = await asyncio.wait_for(ws.recv(), timeout=5)
        sub_resp = json.loads(msg)
        print(f"  Subscribed: {sub_resp.get('type')}")
        assert sub_resp.get("type") == "subscribed", f"Expected subscribed, got {sub_resp}"

        # Start the meeting
        print(f"\n  Starting meeting: topic='{TEST_TOPIC}', host='{host_agent}'")
        await ws.send(json.dumps({
            "type": "start_meeting",
            "group_id": group_id,
            "topic": TEST_TOPIC,
            "host_agent": host_agent
        }))

        # Collect events with timeout
        timeout = 180  # 3 minutes max for a full meeting
        required_events = {"meeting_started", "meeting_stopped"}
        seen_events = set()

        while True:
            try:
                msg = await asyncio.wait_for(ws.recv(), timeout=timeout)
                data = json.loads(msg)
                event_type = data.get("type", "")
                events_received.append(data)
                seen_events.add(event_type)

                if event_type == "meeting_started":
                    print(f"\n  [EVENT] meeting_started: topic={data.get('topic')}, host={data.get('host_agent')}")
                    assert data.get("topic") == TEST_TOPIC, f"Topic mismatch: {data.get('topic')}"
                    assert data.get("host_agent") == host_agent, f"Host mismatch: {data.get('host_agent')}"

                elif event_type == "meeting_phase":
                    phase = data.get("phase", "")
                    print(f"  [EVENT] meeting_phase: {phase} - {data.get('description', '')}")

                elif event_type == "meeting_agenda":
                    agenda = data.get("agenda", [])
                    print(f"  [EVENT] meeting_agenda: {len(agenda)} items")
                    for i, item in enumerate(agenda):
                        print(f"    Item {i+1}: {item.get('title', '?')} (speakers: {item.get('speakers', [])})")

                elif event_type == "meeting_agenda_item":
                    item_data = data.get("data", {})
                    print(f"  [EVENT] meeting_agenda_item: #{item_data.get('index', '?')} {item_data.get('title', '?')}")

                elif event_type == "meeting_grant_speak":
                    speaker = data.get("speaker", "")
                    print(f"  [EVENT] meeting_grant_speak: {speaker}")

                elif event_type == "message_start":
                    profile = data.get("profile_name", "")
                    print(f"\n  [STREAM START] {profile}")

                elif event_type == "message_chunk":
                    profile = data.get("profile_name", "")
                    content = data.get("content", "")
                    if profile not in speaker_chunks:
                        speaker_chunks[profile] = ""
                    speaker_chunks[profile] += content
                    # Print progress dot
                    sys.stdout.write(".")
                    sys.stdout.flush()

                elif event_type == "message_complete":
                    profile = data.get("profile_name", "")
                    chunk = speaker_chunks.get(profile, "")
                    print(f"\n  [STREAM END] {profile}: {chunk[:80]}{'...' if len(chunk) > 80 else ''}")

                elif event_type == "meeting_minutes":
                    minutes = data.get("minutes", "")
                    print(f"\n  [EVENT] meeting_minutes: {minutes[:200]}{'...' if len(minutes) > 200 else ''}")

                elif event_type == "meeting_stopped":
                    print(f"\n  [EVENT] meeting_stopped")
                    break

                elif event_type == "agent_error":
                    error = data.get("error", "")
                    errors.append(error)
                    print(f"\n  [ERROR] agent_error: {error}")

                elif event_type == "message_new":
                    msg_data = data.get("message", {})
                    print(f"  [EVENT] message_new: {msg_data.get('sender', '')}: {msg_data.get('content', '')[:60]}")

                elif event_type == "agent_status":
                    pass  # skip verbose status updates

                else:
                    print(f"  [EVENT] {event_type}: {json.dumps(data)[:100]}")

            except asyncio.TimeoutError:
                print(f"\n  TIMEOUT after {timeout}s waiting for events")
                break

    elapsed = time.time() - start_time

    # Step 3: Verify results
    print("\n" + "=" * 60)
    print("STEP 3: Verifying meeting results")
    print("=" * 60)

    passed = True
    warnings = []

    # Check required events
    for evt in required_events:
        if evt in seen_events:
            print(f"  [PASS] Required event '{evt}' received")
        else:
            print(f"  [FAIL] Required event '{evt}' NOT received")
            passed = False

    # Check that agents actually spoke
    speakers_with_content = {k: v for k, v in speaker_chunks.items() if v.strip()}
    print(f"\n  Speakers with content: {list(speakers_with_content.keys())}")
    if len(speakers_with_content) >= 2:
        print(f"  [PASS] Multiple agents spoke ({len(speakers_with_content)} speakers)")
    else:
        print(f"  [WARN] Only {len(speakers_with_content)} agent(s) spoke")
        warnings.append("Few speakers")

    # Check for {topic} placeholder bug in mock responses
    for speaker, content in speaker_chunks.items():
        if "{topic}" in content:
            print(f"  [FAIL] Speaker '{speaker}' has unexpanded {{topic}} placeholder in response")
            passed = False
        else:
            print(f"  [PASS] Speaker '{speaker}' response has no {{topic}} placeholder")

    # Check agenda was received
    if "meeting_agenda" in seen_events:
        print(f"  [PASS] Agenda was generated")
    else:
        print(f"  [WARN] No agenda was generated (may have used fallback)")
        warnings.append("No agenda")

    # Check meeting phases
    if "meeting_phase" in seen_events:
        print(f"  [PASS] Meeting phases were broadcast")
    else:
        print(f"  [WARN] No meeting phases broadcast")
        warnings.append("No phases")

    # Check minutes
    if "meeting_minutes" in seen_events:
        print(f"  [PASS] Meeting minutes were generated")
    else:
        print(f"  [WARN] No meeting minutes generated")
        warnings.append("No minutes")

    # Check for errors
    if errors:
        print(f"  [WARN] {len(errors)} error(s) occurred during meeting")
        for err in errors:
            print(f"    - {err[:100]}")
    else:
        print(f"  [PASS] No errors during meeting")

    # Check group mode was reset
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(f"{BACKEND_URL}/api/groups/{group_id}")
        group = resp.json()
        if group.get("mode") == "discussion":
            print(f"  [PASS] Group mode reset to 'discussion' after meeting")
        else:
            print(f"  [FAIL] Group mode is '{group.get('mode')}', expected 'discussion'")
            passed = False

    # Cleanup: delete test group
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.delete(f"{BACKEND_URL}/api/groups/{group_id}")
        if resp.status_code == 200:
            print(f"\n  Cleaned up test group {group_id}")

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"  Duration: {elapsed:.1f}s")
    print(f"  Events received: {len(events_received)}")
    print(f"  Unique event types: {sorted(seen_events)}")
    print(f"  Speakers: {list(speakers_with_content.keys())}")
    print(f"  Errors: {len(errors)}")
    print(f"  Warnings: {len(warnings)}")
    if warnings:
        for w in warnings:
            print(f"    - {w}")

    if passed:
        print("\n  RESULT: PASS")
    else:
        print("\n  RESULT: FAIL")

    return passed


if __name__ == "__main__":
    result = asyncio.run(test_meeting())
    sys.exit(0 if result else 1)
