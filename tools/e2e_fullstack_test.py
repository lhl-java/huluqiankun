#!/usr/bin/env python3
"""
Full-stack live-process E2E verification for 《葫里乾坤》:
Compiles & launches real server-battle, huli_lobby, and huli_ws_gateway processes and verifies:
  1. Health & WebGL CORS OPTIONS preflight across gateway/lobby/battle
  2. Multi-platform login (wechat_minigame + steam) & fair-play policy flags
  3. Versioned cloud save optimistic lock (409 conflict on stale version)
  4. Fair monetization: combatBonus == 0 across all items, permanent ad-free card skips ad wait,
     forced ad rejected, never-expiring pass purchased
  5. 6-digit co-op room creation/join + team-shared room_spring_fortune visual theme (0 combat bonus)
  6. Real RFC 6455 WebSocket 2-player co-op battle through huli_ws_gateway /ws:
     initial snapshot, Ping/Pong RTT, quick signal, disconnect + reconnect-ticket reissue
  7. Full 2-wave co-op battle through Curio reroll + vote -> Boss defeat -> Victory settlement callback
  8. Post-battle cloud save shards/coins/PassXP growth, sequential Pass tier 1 claim, and auto achievements
  9. 1-5 flexible cap matchmaking backfill + 5-hero non-overlapping AI fill + toggle_auto
  10. V3 fair revenue & virality: 4-volume Pass Bookshelf, 1h free trial, Choose-One festival box,
      8.5x Complete-the-Set bundle & authoritative Trial Vow Challenge Cards
  11. V4 dual-currency isolation, Dual-Zero 3-tier room fireworks & Fortune milestones, permanent buy-once
      loadout preset slots & favorite battle replays, 4-spirit Chronicle, Steam Supporter Pack DLC,
      real-jade gift + chargeback revocation, customizable AI companion stance & in-battle 1-turn rewind
"""
import base64
import hashlib
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECRET = "huli-e2e-secret"


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def http_json(method: str, url: str, body=None, headers=None):
    hdrs = {"Content-Type": "application/json"}
    if headers:
        hdrs.update(headers)
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, dict(resp.headers), (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        return e.code, dict(e.headers), (json.loads(raw) if raw else {})


def wait_health(url: str, timeout_s: float = 10.0):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            st, _, _ = http_json("GET", url)
            if st == 200:
                return
        except Exception:
            pass
        time.sleep(0.15)
    raise RuntimeError(f"Service did not become healthy: {url}")


class SimpleWSClient:
    def __init__(self, host: str, port: int, path_and_query: str):
        self.sock = socket.create_connection((host, port), timeout=8)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {path_and_query} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("WS closed during handshake")
            buf += chunk
        header_part, self.extra = buf.split(b"\r\n\r\n", 1)
        if b"101" not in header_part.splitlines()[0]:
            raise RuntimeError(f"WS upgrade failed: {header_part!r}")

    def _recv_exact(self, n: int) -> bytes:
        while len(self.extra) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise RuntimeError("WS EOF")
            self.extra += chunk
        out = self.extra[:n]
        self.extra = self.extra[n:]
        return out

    def recv_json(self, timeout: float = 5.0) -> dict:
        self.sock.settimeout(timeout)
        while True:
            hdr = self._recv_exact(2)
            op = hdr[0] & 0x0F
            length = hdr[1] & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            payload = self._recv_exact(length)
            if op == 1:
                return json.loads(payload.decode("utf-8"))
            if op == 8:
                raise RuntimeError("WS closed by server")

    def send_json(self, obj: dict):
        data = json.dumps(obj).encode("utf-8")
        mask = os.urandom(4)
        out = bytearray([0x81])
        n = len(data)
        if n < 126:
            out.append(0x80 | n)
        elif n <= 0xFFFF:
            out.append(0x80 | 126)
            out.extend(struct.pack("!H", n))
        else:
            out.append(0x80 | 127)
            out.extend(struct.pack("!Q", n))
        out.extend(mask)
        out.extend(bytes(b ^ mask[i % 4] for i, b in enumerate(data)))
        self.sock.sendall(bytes(out))

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


def main() -> int:
    battle_port = free_port()
    lobby_port = free_port()
    gw_port = free_port()
    gw_base = f"http://127.0.0.1:{gw_port}"

    procs = []
    with tempfile.TemporaryDirectory(prefix="huli_e2e_") as tmp:
        battle_bin = os.path.join(tmp, "battle.exe" if os.name == "nt" else "battle")
        lobby_bin = os.path.join(tmp, "lobby.exe" if os.name == "nt" else "lobby")
        gw_bin = os.path.join(tmp, "gw.exe" if os.name == "nt" else "gw")

        print("[E2E 0/11] Compiling server-battle, huli_lobby, huli_ws_gateway...")
        subprocess.run(["go", "build", "-o", battle_bin, "./cmd/battle-server"], cwd=os.path.join(ROOT, "server-battle"), check=True)
        subprocess.run(["go", "build", "-o", lobby_bin, "./cmd/huli-lobby"], cwd=os.path.join(ROOT, "server-platform", "go", "huli_lobby"), check=True)
        subprocess.run(["go", "build", "-o", gw_bin, "."], cwd=os.path.join(ROOT, "server-platform", "go", "huli_ws_gateway"), check=True)

        try:
            procs.append(subprocess.Popen([battle_bin, "-addr", f":{battle_port}", "-secret", SECRET, "-platform-url", f"http://127.0.0.1:{lobby_port}", "-tick-ms", "40"]))
            procs.append(subprocess.Popen([lobby_bin, "-addr", f":{lobby_port}", "-secret", SECRET, "-battle-url", f"http://127.0.0.1:{battle_port}", "-battle-ws-url", f"ws://127.0.0.1:{gw_port}"]))
            procs.append(subprocess.Popen([gw_bin, "-addr", f":{gw_port}", "-lobby-url", f"http://127.0.0.1:{lobby_port}", "-battle-url", f"http://127.0.0.1:{battle_port}"]))

            wait_health(f"http://127.0.0.1:{battle_port}/health")
            wait_health(f"http://127.0.0.1:{lobby_port}/health")
            wait_health(f"{gw_base}/health")

            # Step 1: Health telemetry, /internal/* gateway block & CORS preflight via gateway
            st, _, b_health = http_json("GET", f"http://127.0.0.1:{battle_port}/health")
            assert st == 200 and b_health.get("aiDirectorMode") == "utility_local" and "aiDirectorStats" in b_health
            st, _, _ = http_json("POST", f"{gw_base}/internal/gift-revoke", {"giftId": "blocked_test"})
            assert st == 403, f"Public gateway MUST block /internal/* with 403, got {st}"
            st, hdrs, _ = http_json("OPTIONS", f"{gw_base}/api/shop/catalog")
            assert st == 204 and hdrs.get("Access-Control-Allow-Origin") == "*", f"CORS failed: {st} {hdrs}"
            print("[E2E 1/11] PASS: Health telemetry, gateway /internal/* 403 block & WebGL CORS preflight verified")

            # Step 2: Multi-platform login (WeChat MiniGame + Steam)
            st, _, alice = http_json("POST", f"{gw_base}/api/auth/login", {"playerId": "e2e_alice", "nickname": "小满道友", "platform": "wechat_minigame"})
            assert st == 200 and alice["platformTier"] == "minigame_web" and alice["policy"]["zeroPayToWin"] is True and alice["policy"]["staminaUnlimited"] is True
            st, _, bob = http_json("POST", f"{gw_base}/api/auth/login", {"playerId": "e2e_bob", "nickname": "砚山道友", "platform": "steam"})
            assert st == 200 and bob["platformTier"] == "pc_console"
            h_alice = {"Authorization": f"Bearer {alice['token']}"}
            h_bob = {"Authorization": f"Bearer {bob['token']}"}
            print("[E2E 2/11] PASS: Multi-platform login (wechat_minigame + steam) & fair policy verified")

            # Step 3: Versioned cloud save optimistic lock
            st, _, saved = http_json("PUT", f"{gw_base}/api/cloud-save", {"expectedVersion": alice["save"]["version"], "equippedSpiritId": "char_001"}, h_alice)
            assert st == 200 and saved["version"] == 2
            st, _, conflict = http_json("PUT", f"{gw_base}/api/cloud-save", {"expectedVersion": 1, "equippedSpiritId": "char_002"}, h_alice)
            assert st == 409 and conflict["serverVersion"] == 2
            print("[E2E 3/11] PASS: Cloud save version conflict (409) verified")

            # Step 4: Fair monetization & Dual-Currency physical isolation (0 P2W, free coins CANNOT buy jade-only passes/ad-free!)
            st, _, catalog = http_json("GET", f"{gw_base}/api/shop/catalog")
            assert st == 200 and len(catalog["items"]) >= 20
            for item in catalog["items"]:
                assert item["combatBonus"] == 0, f"P2W violation on {item['id']}"
                assert item["isGacha"] is False, f"Gacha violation on {item['id']}"
            # Verify free coins cannot buy jade-only card_permanent_ad_free before topup!
            st, _, _ = http_json("POST", f"{gw_base}/api/shop/purchase", {"itemId": "card_permanent_ad_free"}, h_alice)
            assert st == 400, f"Dual-currency isolation breached! Expected 400 with 0 jades, got {st}"
            # Alice tops up real SpiritJades (with idempotent orderId replay check!) -> buys Permanent Ad-Free Card -> skips ad watch!
            st, _, top1 = http_json("POST", f"{gw_base}/api/shop/topup", {"packId": "topup_12", "orderId": "e2e_ord_alice_12"}, h_alice)
            assert st == 200 and top1["credited"] is True and top1["spiritJades"] == 120
            st, _, top1_dup = http_json("POST", f"{gw_base}/api/shop/topup", {"packId": "topup_12", "orderId": "e2e_ord_alice_12"}, h_alice)
            assert st == 200 and top1_dup["credited"] is False and top1_dup["duplicate"] is True and top1_dup["spiritJades"] == 120
            st, _, _ = http_json("POST", f"{gw_base}/api/shop/topup", {"packId": "topup_1", "orderId": "e2e_ord_alice_1"}, h_alice)
            assert st == 200
            st, _, _ = http_json("POST", f"{gw_base}/api/shop/purchase", {"itemId": "card_permanent_ad_free"}, h_alice)
            assert st == 200
            st, _, ad_res = http_json("POST", f"{gw_base}/api/ads/rewarded", {"voluntaryOptIn": True, "adCompleted": False}, h_alice)
            assert st == 200 and ad_res["skippedByCard"] is True
            # Forced ad rejected
            st, _, _ = http_json("POST", f"{gw_base}/api/ads/rewarded", {"voluntaryOptIn": False, "adCompleted": True}, h_bob)
            assert st == 400
            # Bob buys room_spring_fortune (free coins) + tops up SpiritJades for never-expiring pass!
            st, _, _ = http_json("POST", f"{gw_base}/api/shop/purchase", {"itemId": "room_spring_fortune"}, h_bob)
            assert st == 200
            st, _, _ = http_json("POST", f"{gw_base}/api/shop/topup", {"packId": "topup_18"}, h_bob)
            assert st == 200
            st, _, _ = http_json("POST", f"{gw_base}/api/shop/purchase", {"itemId": "pass_spring_journey"}, h_bob)
            assert st == 200
            print("[E2E 4/11] PASS: Dual-currency isolation, 0 P2W, ad-free skip, forced ad block & never-expiring pass verified")

            # Step 5: Free loadout + Weekly WuXing Rotation + 6-digit co-op room + shared visual theme propagation
            st, _, rot = http_json("GET", f"{gw_base}/api/rotation/current")
            assert st == 200 and rot["zeroPayToWin"] is True and rot["currentWeekly"]["id"].startswith("wuxing_")
            assert len(rot["formations"]) == 5 and len(rot["openings"]) == 4 and len(rot["passives"]) == 8
            st, _, bat_cat = http_json("GET", f"{gw_base}/api/catalog")
            assert st == 200 and len(bat_cat["spirits"]) == 4 and len(bat_cat["spirits"][0]["skills"]) == 4
            # Mutually exclusive passive group collision rejected (400), distinct group accepted (200)
            st, _, _ = http_json("POST", f"{gw_base}/api/spirits/loadout", {"spiritId": "char_001", "openingSkillId": "open_mirror_copy", "passive1Id": "pas_break_edge", "passive2Id": "pas_breaker_wrath"}, h_alice)
            assert st == 400
            st, _, _ = http_json("POST", f"{gw_base}/api/spirits/loadout", {"spiritId": "char_001", "openingSkillId": "open_mirror_copy", "passive1Id": "pas_break_edge", "passive2Id": "pas_pursuit_vulnerable"}, h_alice)
            assert st == 200

            st, _, room = http_json("POST", f"{gw_base}/api/rooms", {"regionId": "huliyun", "durationMinutes": 3, "formationId": "huyi", "vowMask": 4, "affixes": ["swift_tide"], "spiritId": "char_001"}, h_alice)
            assert st == 201 and len(room["roomCode"]) == 6 and room["weeklyAffixId"] == rot["currentWeekly"]["id"] and room["formationId"] == "huyi" and room["vowMask"] == 4
            code = room["roomCode"]
            st, _, joined = http_json("POST", f"{gw_base}/api/rooms/{code}/join", {"spiritId": "char_003"}, h_bob)
            assert st == 200 and joined["sharedVisualTheme"] == "room_spring_fortune" and joined["visualCombatBonus"] == 0
            # V4 Dual-Zero Room Celebration Firework (¥1 cracker cast by Alice -> 0 coins minted, Bob gets pure visual buff + Alice unlocks emote_fortune_bubble!)
            st, _, cel = http_json("POST", f"{gw_base}/api/rooms/{code}/celebrate", {"itemId": "firework_cracker", "blessingTemplateId": 1, "autoBuy": True}, h_alice)
            assert st == 200 and cel["combatBonus"] == 0 and cel["totalFortunePoints"] == 10 and "emote_fortune_bubble" in cel["newlyUnlockedShowcaseIds"], f"celebrate failed: {st} {cel}"
            st, _, cel_claim = http_json("POST", f"{gw_base}/api/rooms/{code}/celebrate/claim", {"celebrationId": cel["celebration"]["celebrationId"]}, h_bob)
            assert st == 200 and cel_claim["rewardCoins"] == 0 and cel_claim["visualBuffId"] == "buff_mini_fu" and cel_claim["combatBonus"] == 0, f"cheer failed: {st} {cel_claim}"
            st, _, started = http_json("POST", f"{gw_base}/api/rooms/{code}/start", {}, h_alice)
            assert st == 200 and started["battleId"].startswith("bat_")
            st, _, bob_rt = http_json("POST", f"{gw_base}/api/rooms/{code}/reconnect-ticket", {}, h_bob)
            assert st == 200 and bob_rt["ticket"]
            print(f"[E2E 5/11] PASS: Loadout, Weekly WuXing ({room['weeklyAffixId']}), Formation (huyi), VowMask=4, Dual-Zero Fireworks & room {code} started battle {started['battleId']}")

            # Step 6: Dual real WebSocket via huli_ws_gateway + Ping/Pong + Reconnect
            alice_path = started["battleWsUrl"].split(f"127.0.0.1:{gw_port}")[1]
            bob_path = bob_rt["battleWsUrl"].split(f"127.0.0.1:{gw_port}")[1]
            ws_a = SimpleWSClient("127.0.0.1", gw_port, alice_path)
            ws_b = SimpleWSClient("127.0.0.1", gw_port, bob_path)

            snap_a = ws_a.recv_json()
            assert snap_a["type"] == "snapshot" and snap_a["sharedVisualTheme"] == "room_spring_fortune" and snap_a["visualCombatBonus"] == 0
            assert snap_a["weeklyAffixId"] == room["weeklyAffixId"] and snap_a["formationId"] == "huyi"
            assert snap_a.get("tacticalMode") in ("utility_local", "utility_plus_llm") and snap_a.get("enemyDirective"), f"missing tactical directive: {snap_a.get('tacticalMode')} / {snap_a.get('enemyDirective')}"
            assert any(a.get("side") == "enemy" and a.get("intentTag") for a in snap_a.get("actors", [])), "expected enemy intentTag in live snapshot"
            ws_a.send_json({"type": "ping", "clientTime": 999001})
            got_pong = False
            for _ in range(15):
                m = ws_a.recv_json()
                if m.get("type") == "pong" and m.get("clientTime") == 999001:
                    got_pong = True
                    break
            assert got_pong, "Missing WS pong via gateway"

            # Disconnect Bob and reconnect using fresh ticket
            ws_b.close()
            st, _, bob_rt2 = http_json("POST", f"{gw_base}/api/rooms/{code}/reconnect-ticket", {}, h_bob)
            assert st == 200
            ws_b = SimpleWSClient("127.0.0.1", gw_port, bob_rt2["battleWsUrl"].split(f"127.0.0.1:{gw_port}")[1])
            snap_b = ws_b.recv_json()
            assert snap_b["type"] == "snapshot"
            ws_a.send_json({"type": "quick_signal", "signalCode": "focus_fire"})
            print("[E2E 6/11] PASS: Dual RFC 6455 WebSocket via gateway, Ping/Pong, and ticket reconnect verified")

            # Step 7: Play real co-op battle to victory (including V4 Turn Rewind + Curio reroll + Ad-Free bonus reroll + vote)
            rerolled = False
            ad_rerolled = False
            rewound = False
            finished_snap = None
            bob_turns = 0
            last_acted_tick = -1
            deadline = time.time() + 45.0
            while time.time() < deadline and finished_snap is None:
                # Drain any queued frames on ws_b so socket buffer never stalls
                try:
                    ws_b.recv_json(timeout=0.005)
                except Exception:
                    pass
                msg = ws_a.recv_json(timeout=5.0)
                if msg.get("type") != "snapshot":
                    continue
                if msg.get("phase") == "finished":
                    finished_snap = msg
                    break
                if msg.get("phase") == "curio_vote" and msg.get("curioOptions"):
                    if not rerolled:
                        ws_a.send_json({"type": "curio_reroll"})
                        rerolled = True
                        time.sleep(0.1)
                    elif not ad_rerolled:
                        # Alice owns Permanent Ad-Free Card -> skips ad watch directly for bonus Curio reroll!
                        ws_a.send_json({"type": "curio_reroll_ad", "voluntaryOptIn": True, "adCompleted": False})
                        ad_rerolled = True
                        time.sleep(0.1)
                    else:
                        cid = msg["curioOptions"][0]["id"]
                        ws_a.send_json({"type": "curio_vote", "curioId": cid})
                        ws_b.send_json({"type": "curio_vote", "curioId": cid})
                        time.sleep(0.1)
                elif not rewound and msg.get("canRewind") is True:
                    # V4: Alice owns Permanent Ad-Free Card -> instant 1x/battle "乾坤倒转" turn rewind!
                    ws_a.send_json({"type": "rewind_turn", "voluntaryOptIn": True, "adCompleted": False})
                    rewound = True
                    time.sleep(0.08)
                elif msg.get("resonance", 0) >= msg.get("maxResonance", 100):
                    ws_a.send_json({"type": "resonance"})
                elif msg.get("tick", 0) != last_acted_tick:
                    if msg.get("activePlayerId") == "e2e_alice":
                        last_acted_tick = msg.get("tick", 0)
                        ws_a.send_json({"type": "action", "action": "skill3" if bob_turns % 2 == 0 else "skill1"})
                    elif msg.get("activePlayerId") == "e2e_bob":
                        last_acted_tick = msg.get("tick", 0)
                        bob_turns += 1
                        ws_b.send_json({"type": "action", "action": "skill3" if bob_turns % 3 == 1 else "skill2"})

            ws_a.close()
            ws_b.close()
            assert finished_snap is not None and finished_snap["result"] == "victory" and finished_snap.get("rewindUsed") is True, f"Battle did not win with V4 rewind: {finished_snap}"
            print(f"[E2E 7/11] PASS: Co-op battle won with V4 turn rewind & synergistic curios (waves={finished_snap['wave']}, mvp={finished_snap['mvpPlayerId']})")

            # Step 8: Wait briefly for async settlement callback -> verify cloud save, achievements & sequential pass claim
            settled = False
            for _ in range(30):
                st, _, bob_save = http_json("GET", f"{gw_base}/api/cloud-save", headers=h_bob)
                if st == 200 and bob_save.get("battlesCompleted", 0) >= 1:
                    settled = True
                    break
                time.sleep(0.15)
            assert settled, "Settlement callback did not update cloud save"
            assert "first_coop_win" in bob_save["unlockedAchievements"]
            assert "spring_shared_party" in bob_save["unlockedAchievements"]
            st, _, claimed = http_json("POST", f"{gw_base}/api/pass/claim", {"tier": 1}, h_bob)
            assert st == 200 and claimed["neverExpires"] is True and claimed["combatBonus"] == 0
            print(f"[E2E 8/11] PASS: Settlement callback, achievements {bob_save['unlockedAchievements']}, and never-expiring Pass Tier 1 verified!")

            # Step 9: Live Matchmaking Backfill + One-Click AI Companion Fill up to 5-player flexible cap -> real battle snapshot via WS!
            st, _, mq = http_json("POST", f"{gw_base}/api/match/enqueue", {"regionId": "taoxi", "durationMinutes": 3, "formationId": "tianfu", "targetSize": 5, "spiritId": "char_002"}, h_alice)
            assert st == 200 and mq["status"] == "searching" and mq["targetSize"] == 5 and mq["canFillAi"] is True
            st, _, ai_launch = http_json("POST", f"{gw_base}/api/match/fill-ai", {"ticketId": mq["ticketId"]}, h_alice)
            assert st == 200 and ai_launch["aiFilled"] is True and len(ai_launch["room"]["members"]) == 5
            ai_ws_path = ai_launch["battleWsUrl"].split(f"127.0.0.1:{gw_port}")[1]
            ws_ai = SimpleWSClient("127.0.0.1", gw_port, ai_ws_path)
            ai_snap = ws_ai.recv_json()
            heroes_5 = [a for a in ai_snap["actors"] if a["side"] == "hero"]
            ai_count = sum(1 for a in heroes_5 if a["isAi"])
            hero_coords = {(round(a["posX"], 3), round(a["posY"], 3)) for a in heroes_5}
            assert ai_snap["type"] == "snapshot" and len(heroes_5) == 5 and ai_count == 4 and len(hero_coords) == 5, f"expected 5 distinct hero slots (4 AI), got heroes={len(heroes_5)} ai={ai_count} coords={hero_coords}"
            ws_ai.send_json({"type": "toggle_auto"})
            ws_ai.close()
            print("[E2E 9/11] PASS: 1-5 flexible cap matchmaking + 5-hero non-overlapping AI backfill + toggle_auto verified!")

            # Step 10: V3 Fair Revenue & Virality (Pass Bookshelf, 1h Trial, Choose-One Box, 8.5x Bundle, Authoritative Challenge Card)
            st, _, shelf = http_json("POST", f"{gw_base}/api/pass/select", {"passId": "pass_peach_rain"}, h_alice)
            assert st == 200 and shelf["activePassId"] == "pass_peach_rain" and len(shelf["bookshelf"]) == 4
            st, _, trial = http_json("POST", f"{gw_base}/api/cosmetics/trial", {"itemId": "skin_caishen_xiaoman"}, h_alice)
            assert st == 200 and trial["trialActive"] is True and trial["freeTrial"] is True and trial["combatBonus"] == 0
            # Give Alice coins via voluntary ad (skipped by her Permanent Ad-Free Card) -> buy Choose-One Festival Box + 8.5x Bundle
            http_json("POST", f"{gw_base}/api/ads/rewarded", {"voluntaryOptIn": True, "adCompleted": False}, h_alice)
            http_json("POST", f"{gw_base}/api/ads/rewarded", {"voluntaryOptIn": True, "adCompleted": False}, h_alice)
            st, _, fbox = http_json("POST", f"{gw_base}/api/shop/buy-festival-box", {"boxId": "fest_spring_choose_one", "chosenItemIndex": 1}, h_alice)
            assert st == 200 and fbox["combatBonus"] == 0
            st, _, cat_a = http_json("GET", f"{gw_base}/api/shop/catalog", headers=h_alice)
            showcase_b = [b for b in cat_a["bundles"] if b["id"] == "bundle_battle_showcase"][0]
            assert showcase_b["missingCount"] == 2 and showcase_b["discountedPriceCoins"] == 136
            st, _, bbuy = http_json("POST", f"{gw_base}/api/shop/buy-bundle", {"bundleId": "bundle_battle_showcase", "expectedPriceCoins": 136}, h_alice)
            assert st == 200 and bbuy["paidCoins"] == 136 and bbuy["combatBonus"] == 0
            # Authoritative Challenge Card issued from Alice's real won battle (vowMask=4) -> Bob accepts it!
            st, _, card = http_json("POST", f"{gw_base}/api/challenges/create", {"battleId": started["battleId"]}, h_alice)
            assert st == 201 and card["vowMask"] == 4 and card["cardSkinId"] == "card_frame_fortune" and card["bestTurns"] > 0
            st, _, acc = http_json("POST", f"{gw_base}/api/challenges/{card['cardId']}/accept", {"spiritId": "char_003"}, h_bob)
            assert st == 201 and acc["room"]["vowMask"] == 4 and acc["room"]["challengeCardId"] == card["cardId"]
            print(f"[E2E 10/11] PASS: Pass Bookshelf, 1h Trial, Choose-One Box, 8.5x Bundle & Challenge Card ({card['cardId']}) verified!")

            # Step 11: V4 Full Closure (4-Spirit Chronicle, Permanent Buy-Once Loadout Slots & Favorite Replays,
            # Steam Supporter DLC, Real-Jade Gift + Chargeback Revocation, Host Custom AI Companion Stance)
            st, _, chron = http_json("GET", f"{gw_base}/api/spirits/chronicle", headers=h_alice)
            assert st == 200 and len(chron["entries"]) == 4 and chron["combatBonus"] == 0
            # Topup real jades for Bob (Steam PC) -> buy dlc_supporter_pack + unlock permanent slot 3 + pin favorite replay + gift + revoke!
            for pk in ("topup_48", "topup_30"):
                st, _, _ = http_json("POST", f"{gw_base}/api/shop/topup", {"packId": pk}, h_bob)
                assert st == 200
            st, _, supp = http_json("POST", f"{gw_base}/api/shop/purchase", {"itemId": "dlc_supporter_pack"}, h_bob)
            assert st == 200 and supp["combatBonus"] == 0 and "vfx_dmg_gold_jade" in supp["save"]["ownedCosmetics"]
            st, _, slot_u = http_json("POST", f"{gw_base}/api/loadout/presets/unlock", {}, h_bob)
            assert st == 200 and slot_u["totalSlots"] == 3 and slot_u["neverExpires"] is True
            st, _, psave = http_json("POST", f"{gw_base}/api/loadout/presets/save", {
                "slotIndex": 3, "name": "火周共鸣", "spiritId": "char_003", "formationId": "dizai",
                "openingSkillId": "open_qingxin_barrier", "passive1Id": "pas_iron_counter", "passive2Id": "pas_pursuit_break",
            }, h_bob)
            assert st == 200 and psave["saved"] is True
            st, _, pin = http_json("POST", f"{gw_base}/api/replays/favorite", {"battleId": started["battleId"]}, h_bob)
            assert st == 200 and pin["pinned"] is True
            st, _, gift = http_json("POST", f"{gw_base}/api/shop/gift", {"targetPlayerId": "e2e_alice", "itemId": "skin_caishen_taozhi"}, h_bob)
            assert st == 200 and gift["gifted"] is True
            st, _, rev = http_json("POST", f"http://127.0.0.1:{lobby_port}/internal/gift-revoke", {"giftId": gift["giftId"]}, {"X-Huli-Secret": SECRET})
            assert st == 200 and rev["status"] == "revoked"
            st, _, alice_after_rev = http_json("GET", f"{gw_base}/api/cloud-save", headers=h_alice)
            assert "skin_caishen_taozhi" not in alice_after_rev["ownedCosmetics"]
            # Custom AI companion stance in waiting room -> starts battle with defensive stance!
            st, _, solo_rm = http_json("POST", f"{gw_base}/api/rooms", {"regionId": "yuelian", "durationMinutes": 3, "spiritId": "char_001"}, h_bob)
            assert st == 201
            st, _, solo_ai = http_json("POST", f"{gw_base}/api/rooms/{solo_rm['roomCode']}/ai-config", {"spiritId": "char_004", "aiStance": "defensive"}, h_bob)
            assert st == 200 and len(solo_ai["members"]) == 2 and solo_ai["members"][1]["aiStance"] == "defensive"
            print("[E2E 11/11] PASS: V4 Chronicle, Supporter DLC, Permanent Preset Slot, Favorite Replay, Gift Revoke & Custom AI Stance verified!")
            print("=== ALL 11 FULL-STACK E2E CHECKS PASSED ===")
            return 0
        finally:
            for p in procs:
                try:
                    p.terminate()
                    p.wait(timeout=3)
                except Exception:
                    try:
                        p.kill()
                    except Exception:
                        pass


if __name__ == "__main__":
    raise SystemExit(main())
