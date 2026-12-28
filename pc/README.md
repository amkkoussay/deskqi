# DeskQi PC unit — the desk's brain

The desk surface is a numbered **OXY plane** in millimetres. A camera
above the desk sees the phone. A **weak PC (8 GB RAM is plenty)** does
all the processing and decision-making, like a small server for the
desk, and commands the ESP32 over serial. The ESP32 only drives the
motors and reads the Qi sensor: it slides the small coil under the
phone centre the PC computed, the Qi signal confirms a receiver is
really there, and a light fine-tune settles the last millimetres
(camera + sensor hybrid — the sensor confirmation stays).

```
camera ──frames──▶ PC (detector + brain) ──centre X Y CONF / scan / park──▶ ESP32
                        │                                                    │
                   local only,                                        motors + Qi
                   nothing stored                                     sensor confirm
```

Why a PC and not a smarter microcontroller: the PC is simply better at
seeing. It can run a real object detector, average several frames, and
ignore jitter — so the coordinates it sends are accurate, and the coil
drives straight to the right place instead of searching. Telling a
phone from a hand or a laptop is the detector's job: an assumption
carried in its JSON detections, not something this project
demonstrates. The tests here are published and runnable:
`python3 -m unittest discover -s tests` (16 tests). An old/weak PC is enough: detection at
a few frames per second is all this needs, because a phone lying on a
desk is not moving fast. Power, honestly: Qi delivers only about
5–15 W to the phone while a weak PC draws tens of watts, so the PC is
the big load — roughly 2–4× the energy reaching the phone — and an
always-watching PC draws it day and night. Sleep/wake behaviour still
has to be designed.

Privacy: frames are processed locally on the PC and never stored or
uploaded. Only centre coordinates cross to the ESP32. No cloud, no
account.

## What's here

| Path | What it is |
| --- | --- |
| `deskqi_pc/geometry.py` | Pixel → desk OXY (mm) affine calibration from marked points |
| `deskqi_pc/detector.py` | Which detection box is plausibly the phone (label, confidence, phone size in mm) |
| `deskqi_pc/brain.py` | Decisions: stability debounce, drive once, ignore jitter, re-drive on real move, park when lifted |
| `deskqi_pc/link.py` | ESP32 serial commands (`centre X Y CONF`, `scan`, `park`) — the firmware's existing CLI |
| `deskqi_pc/main.py` | Entry point: `--demo`, `--stdin` JSON detections, `--serial PORT` |
| `tests/test_pc.py` | Host tests, pure stdlib, no camera and no ESP32 needed |

DeskQi does not ship a detector model. The PC runs whatever
lightweight detector the builder chooses and pipes JSON detections in;
the decision logic here is detector-agnostic and fully tested without
one. That is an honest limit, stated plainly.

## Try it (no hardware)

```bash
cd pc
python3 -m deskqi_pc.main --demo
python3 -m unittest discover -s tests -v
echo '{"detections":[{"cx":340,"cy":240,"w":150,"h":300,"confidence":0.9,"label":"phone"}]}' \
  | python3 -m deskqi_pc.main --stdin --mm-per-px 0.5
```

## Honest status

Design + simulation only: not built, not tested on hardware, and no
hardware test is planned — there is no budget for it. The PC unit's
logic is host-tested; its camera accuracy is not measured, because
nothing here has been built.
