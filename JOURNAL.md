# December 28, 2026: Published the full design and software

![DeskQi full assembly render](https://deskqi.vercel.app/assets/hero.webp)

Published the complete design package: mechanical design docs, ESP32
firmware, the PC unit (camera calibration, detector interface, decision
brain, serial link), and the simulator. 21 tests passing (16 PC + 5
simulator). Simulation: 500 paired trials, camera + light-sensor
alignment succeeded 500/500, mean 13.2 s, mean align error 6.4 mm.
Assumptions are stated in the README.

Honest status: about 80% as design + software + simulation. The
physical build is not done and nothing is hardware-tested yet — no
parts budget. Next step is building it for real with Fabricate parts.

Repo: https://github.com/amkkoussay/deskqi
Showcase: https://deskqi.vercel.app
