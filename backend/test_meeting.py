"""
Test script for the meeting feature via WebSocket.
Tests the full meeting flow: start meeting -> agenda -> discussion -> summary -> stop.
"""
import asyncio
import json
import websockets

GROUP_ID = "test-wsl-001"
HOST_AGENT = "default"
TOPIC = "如何提高团队协作效率"

async def test_meeting():
    uri = "ws://localhost:19000/ws"
    
    async with websockets.connect(uri) as ws:
        # 1. Subscribe to the group
        await ws.send(json.dumps({
            "type": "subscribe",
            "group_id": GROUP_ID
        }))
        
        msg = await ws.recv()
        data = json.loads(msg)
        print(f"[subscribed] {data}")
        assert data["type"] == "subscribed"
        
        # 2. Start meeting
        print(f"\n{'='*60}")
        print(f"Starting meeting: topic='{TOPIC}', host='{HOST_AGENT}'")
        print(f"{'='*60}\n")
        
        await ws.send(json.dumps({
            "type": "start_meeting",
            "group_id": GROUP_ID,
            "topic": TOPIC,
            "host_agent": HOST_AGENT,
            "meeting_type": "tech_solution",
            "duration_minutes": 45,
            "pre_materials": "- PRD: <link>\n- 技术方案草案: <link>\n- Bug 列表: <link>"
        }))
        
        # 3. Listen for events
        meeting_ended = False
        events_received = set()
        speaker_chunks = {}  # profile -> content accumulated
        current_speaker = None
        
        try:
            while not meeting_ended:
                msg = await asyncio.wait_for(ws.recv(), timeout=120)
                data = json.loads(msg)
                event_type = data.get("type", "")
                events_received.add(event_type)
                
                if event_type == "meeting_started":
                    print(f"[MEETING STARTED] topic={data.get('topic')}, host={data.get('host_agent')}")
                    
                elif event_type == "message_new":
                    message = data.get("message", {})
                    print(f"[SYSTEM MSG] {message.get('content', '')}")
                    
                elif event_type == "meeting_phase":
                    print(f"\n[PHASE] {data.get('phase')} - {data.get('description')}")
                    
                elif event_type == "meeting_agenda":
                    agenda = data.get("agenda", [])
                    print(f"\n[AGENDA] {len(agenda)} items:")
                    for i, item in enumerate(agenda):
                        print(f"  {i+1}. {item.get('title')} (speakers: {', '.join(item.get('speakers', []))})")
                    
                elif event_type == "meeting_agenda_item":
                    item_data = data.get("data", {})
                    print(f"\n[AGENDA ITEM] #{item_data.get('index', 0)+1}: {item_data.get('title')}")
                    
                elif event_type == "meeting_grant_speak":
                    print(f"[GRANT SPEAK] -> {data.get('speaker')}")
                    
                elif event_type == "message_start":
                    current_speaker = data.get("profile_name")
                    speaker_chunks[current_speaker] = ""
                    print(f"\n[{current_speaker} starts speaking]")
                    
                elif event_type == "message_chunk":
                    profile = data.get("profile_name", "")
                    content = data.get("content", "")
                    if profile not in speaker_chunks:
                        speaker_chunks[profile] = ""
                    speaker_chunks[profile] += content
                    print(content, end="", flush=True)
                    
                elif event_type == "message_complete":
                    profile = data.get("profile_name", "")
                    print(f"\n[{profile} finished speaking, total {len(speaker_chunks.get(profile, ''))} chars]")
                    
                elif event_type == "meeting_minutes":
                    print(f"\n{'='*60}")
                    print("[MEETING MINUTES RECEIVED]")
                    print(f"{'='*60}")
                    minutes = data.get("minutes", "")
                    print(minutes[:200] + "..." if len(minutes) > 200 else minutes)
                    
                elif event_type == "meeting_stopped":
                    print(f"\n[MEETING STOPPED]")
                    meeting_ended = True
                    
                elif event_type == "agent_status":
                    pass  # Don't print status changes to reduce noise
                    
                elif event_type == "agent_error":
                    print(f"[ERROR] {data.get('profile_name')}: {data.get('error')}")
                    meeting_ended = True
                    
                else:
                    print(f"[{event_type}] {json.dumps(data, ensure_ascii=False)[:100]}")
                    
        except asyncio.TimeoutError:
            print("\n[TIMEOUT] No message received for 120 seconds")
        
        # 4. Report results
        print(f"\n{'='*60}")
        print("TEST RESULTS")
        print(f"{'='*60}")
        print(f"Events received: {sorted(events_received)}")
        print(f"Speakers who spoke: {list(speaker_chunks.keys())}")
        
        # Verify key events
        required_events = {"meeting_started", "meeting_stopped", "message_chunk"}
        missing = required_events - events_received
        if missing:
            print(f"FAIL: Missing required events: {missing}")
        else:
            print("PASS: All required events received!")
        
        if len(speaker_chunks) >= 2:
            print(f"PASS: Multiple agents spoke ({len(speaker_chunks)} agents)")
        else:
            print(f"WARN: Only {len(speaker_chunks)} agent(s) spoke")


if __name__ == "__main__":
    asyncio.run(test_meeting())
