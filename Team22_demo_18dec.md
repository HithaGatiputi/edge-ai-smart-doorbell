# Team 22 | 19 December 2026 | Demo and submission

## Live demo
Keep the USB data cable connected. Close Serial Monitor. Plugging in again can change COM10.
Use PowerShell in the final project folder. Check the services first.

```powershell
Set-Location "$HOME\OneDrive\Desktop\edge-ai-smart-doorbell"
Invoke-RestMethod http://127.0.0.1:8001/health
Invoke-RestMethod http://127.0.0.1:8000/health
python -m serial.tools.list_ports -v
```

Expect Team 22, 385 parameters, MAE 5.55 and hub a1 http://127.0.0.1:8001.
Only if a service is down, use its own PowerShell window and leave it open.

```powershell
Set-Location "$HOME\OneDrive\Desktop\edge-ai1\edge_ai_assignment1"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

```powershell
Set-Location "$HOME\OneDrive\Desktop\edge-ai-smart-doorbell"
$env:A1_URL="http://127.0.0.1:8001"
$env:A1_MOCK="0"
$env:A1_DIR=""
$env:HUB_LM="none"
python -m uvicorn hub.app:app --host 127.0.0.1 --port 8000
```

On receipt of a new day number, run in the project folder. Reuse existing scene files for retries. The generator overwrites existing files if called directly.

```powershell
$day = [int](Read-Host "Instructor day number")
$port = "COM10"
$base = if ($day -eq 1) {"scene_22"} else {"scene_22_day$day"}
if (!(Test-Path "$base.npz") -and !(Test-Path "${base}_truth.json")) {
    python door_scene.py --team 22 --day $day
    if ($LASTEXITCODE -ne 0) { throw "Generation failed" }
}
if (!(Test-Path "$base.npz") -or !(Test-Path "${base}_truth.json")) { throw "Incomplete scene pair" }
python -B -u team22_live_18dec.py $port $day
```

The launcher sets both SRAM/SIMD placements and all nine frozen settings from run_22_sram_simd.json, verifies readback and runs the original player with --pace-usb on the same connection. Separate serial commands lost the setup during preflight. Confirm real A1 at startup. Look for a valid run, no hub errors and one reply per action. The brief allows up to two retries after invalid runs. Preserve all attempts.

Explain the 20 ms input ticks, local MFCC, two consecutive detections, wake gate and separate tilt cooldown. Show how the hub counts visitors as rings_per_day, holds rings/messages, allows urgent alerts and uses template replies. A1 does not measure CPU energy.

## Evidence
The Day 1 run is run_22_hub_day1_final_a797fa909f.json. Its matching transcript, hub log, prior log and audit use the hub_day1_final_a797fa909f prefix. The preflight_reset files record a serial reset before playback. The original simulation is hub_simulated_api_test_reviewed.json. New launches use hub_dayN_live plus a unique suffix.

The audit hashes cover the renamed evidence and updated launcher. Compare file bytes on Windows before line-ending conversion. The original unredacted evidence remains in a private external backup. The Day 1 audit script requires the A1 server and refuses to overwrite an existing audit. Use a separate copy for reproduction.

Copilot assisted with hub reply logic and simulated checks. Codex assisted with the physical run, launcher, analysis and documentation. Reopening the USB port reverted settings in preflight, so the launcher verifies and streams on one connection.
