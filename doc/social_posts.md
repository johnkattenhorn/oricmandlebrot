# Social Media Posts

## X (Twitter) — Thread Option

### Post 1 (Main post — attach the final Mandelbrot screenshot)

In the 1980s, bedroom coders had a secret weapon: write your program in BASIC, but replace the inner loop with hand-crafted assembly.

I recreated this technique on an Oric Atmos — rendering the Mandelbrot set with 269 bytes of 6502 machine code.

5-6 hours in pure BASIC. ~35 minutes hybrid. A 10x speedup.

[LINK TO ARTICLE]

### Post 2 (Reply/thread)

The 6502 has no multiply instruction and no floating-point hardware. So the assembly routine implements signed 8.8 fixed-point arithmetic with a 16x16 shift-and-add multiply — all using zero-page addresses and the carry flag doing double duty during 32-bit rotations.

### Post 3 (Reply/thread)

The BASIC program handles coordinates, screen setup, and pixel plotting. The assembly handles the tight z=z^2+c iteration loop. They communicate through 6 bytes of shared memory.

Same pattern as modern perf engineering: profile, find the hot path, optimise that. The tools change, the insight doesn't.

---

## X (Twitter) — Single Post Options

### Option A (Technical angle — attach screenshot)

Rendered the Mandelbrot set on a 1983 Oric Atmos: 1MHz 6502, no FPU, no multiply instruction.

269 bytes of assembly for the inner loop. Signed 8.8 fixed-point. Shift-and-add multiply. BASIC handles the rest.

Pure BASIC: ~6 hours. Hybrid: ~35 mins.

Wrote up the technique and how 1980s coders used it daily.

[LINK]

### Option B (Historical/narrative angle — attach screenshot)

Every 1980s bedroom coder knew this trick: BASIC for the easy parts, assembly for the hot loop, DATA statements to bridge them.

I recreated it — a Mandelbrot renderer on the Oric Atmos. 269 bytes of 6502 machine code turned a 6-hour render into 35 minutes.

The same technique that taught a generation to think about performance.

[LINK]

---

## LinkedIn

### Option A (Professional/educational tone)

**The 1980s Performance Hack That Still Matters**

In the 1980s, home computer programmers developed an elegant approach to performance: write the application in BASIC, but replace the computational bottleneck with a small assembly language routine.

I recently recreated this technique on an Oric Atmos (a 1983 home computer with a 1MHz 6502 CPU), building a Mandelbrot set renderer that combines 18 lines of BASIC with 269 bytes of hand-crafted 6502 assembly.

The results tell a clear story:
- Pure BASIC: approximately 5-6 hours to render
- Hybrid BASIC + assembly: approximately 35-40 minutes
- A 10x speedup from optimising just the inner loop

The assembly routine implements signed 8.8 fixed-point arithmetic on a CPU with no multiply instruction and no floating-point hardware — using a shift-and-add algorithm where the hardware carry flag elegantly handles overflow across 32-bit rotations.

But the real lesson isn't about 6502 assembly. It's that the same principle — profile your code, find the hot path, optimise that specific part — is exactly how we approach performance engineering today. Whether it's SIMD intrinsics in C, GPU compute shaders, or native extensions in Python, the pattern is the same one that bedroom programmers discovered on their Spectrums and Commodore 64s forty years ago.

I wrote up the full technical deep-dive, covering the fixed-point arithmetic, the shift-and-add multiply, the BASIC-assembly communication interface, and the platform gotchas that made 1980s development both maddening and educational.

[LINK TO ARTICLE]

#RetroComputing #Programming #PerformanceEngineering #6502 #Assembly

### Option B (Shorter, more conversational)

Spent the weekend doing something unusual — rendering the Mandelbrot set on a 1983 Oric Atmos.

The catch: 1MHz CPU, no floating-point hardware, no multiply instruction.

The solution: the classic 1980s hybrid technique. BASIC handles the easy parts (coordinates, screen, pixels). 269 bytes of 6502 assembly handles the inner mathematical loop.

Result: a 10x speedup over pure BASIC, and a genuine appreciation for how clever 1980s programmers were with severely constrained hardware.

Wrote up the full technique with code and analysis.

[LINK TO ARTICLE]

#RetroComputing #Programming #Assembly
